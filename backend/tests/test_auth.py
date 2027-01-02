"""Ownership tests use injected identities; opt-in tests use the real Auth Emulator."""
import base64
import json
import os
import time
from uuid import uuid4
from unittest.mock import patch
import pytest
import requests
from fastapi.testclient import TestClient
from pydantic import ValidationError
from app.core.auth import Principal, FirebaseVerifier, workspace_id
from app.core.config import Settings
from app.main import create_app
from fake_razorpay import FakeRazorpay


def settings(**overrides):
    return Settings(_env_file=None, **{"environment": "test", "auth_mode": "emulator", "storage_mode": "memory", **overrides})


def verify(token):
    if token in {"alice", "bob", "admin"}:
        return Principal(token, token == "admin")
    raise ValueError("synthetic invalid/expired token")


@pytest.fixture
def client():
    with TestClient(create_app(settings(), token_verifier=verify)) as client:
        yield client


def headers(user="alice"):
    return {"Authorization": "Bearer " + user}


def body(**changes):
    return {"operation_id": str(uuid4()), "reference": "AUTH-" + uuid4().hex[:12], "merchant": "Fictional shop", "amount_paise": 100000, "method": "UPI Merchant", "scenario": "successful_payment", "date": "2026-12-20", **changes}


@pytest.mark.parametrize("token", [None, "invalid", "expired", "", "Bearer invalid"])
def test_missing_invalid_and_expired_credentials(client, token):
    response = client.get("/api/v1/workspace", headers={} if token is None else headers(token))
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert "synthetic" not in response.text


def test_private_workspace_and_receipt_isolation(client):
    payload = body()
    alice = client.post("/api/v1/transactions", json=payload, headers=headers()).json()
    # Reusing another user's operation ID must not replay that user's receipt.
    bob = client.post("/api/v1/transactions", json={**payload, "merchant": "Bob shop"}, headers=headers("bob"))
    assert bob.status_code == 201
    assert bob.json()["merchant"] == "Bob shop"
    assert alice["id"] != bob.json()["id"]
    paths = [f'/transactions/{alice["id"]}', f'/transactions/{alice["id"]}/events', f'/regulatory/transactions/{alice["id"]}/evaluation']
    for path in paths:
        assert client.get("/api/v1" + path, headers=headers("bob")).status_code == 404
    for path, data in [(f'/transactions/{alice["id"]}/refunds', {"operation_id": str(uuid4()), "amount_paise": 100}), (f'/transactions/{alice["id"]}/disputes', {"operation_id": str(uuid4()), "reason": "Payment issue"}), (f'/regulatory/transactions/{alice["id"]}/complaint-draft', {})]:
        assert client.post("/api/v1" + path, json=data, headers=headers("bob")).status_code == 404
    csv = client.get("/api/v1/transactions/export.csv", headers=headers("bob")).text
    assert "Fictional shop" not in csv
    assert client.get("/api/v1/account", headers=headers()).json()["uid"] == "alice"
    # Identity-looking extra fields are rejected rather than used as authority.
    assert client.post("/api/v1/transactions", json=body(owner_uid="bob"), headers=headers()).status_code == 422


def test_refund_dispute_and_assistant_isolation(client):
    tx = client.post("/api/v1/transactions", json=body(), headers=headers()).json()
    refund = client.post(f'/api/v1/transactions/{tx["id"]}/refunds', json={"operation_id": str(uuid4()), "amount_paise": 100}, headers=headers())
    assert refund.status_code == 201
    rid = refund.json()["id"]
    assert client.get(f'/api/v1/refunds/{rid}', headers=headers("bob")).status_code == 404
    assert client.post(f'/api/v1/refunds/{rid}/transitions', json={"operation_id": str(uuid4()), "status": "processing"}, headers=headers("bob")).status_code == 404
    dispute = client.post(f'/api/v1/transactions/{tx["id"]}/disputes', json={"operation_id": str(uuid4()), "reason": "Payment issue"}, headers=headers())
    assert dispute.status_code == 201
    did = dispute.json()["id"]
    assert client.get(f'/api/v1/disputes/{did}', headers=headers("bob")).status_code == 404
    assert client.post(f'/api/v1/disputes/{did}/transitions', json={"operation_id": str(uuid4()), "status": "under_review"}, headers=headers("bob")).status_code == 404
    assert client.post('/api/v1/assistant/ask', json={"question": "Explain this UPI payment", "transaction_id": tx["id"]}, headers=headers("bob")).status_code == 404


def test_admin_operations_are_explicit(client):
    assert client.post('/api/v1/demo/reset', json={"operation_id": str(uuid4())}, headers=headers()).status_code == 403
    assert client.post('/api/v1/sandbox/webhooks/replay', content=b'{}', headers=headers()).status_code == 403
    assert client.post('/api/v1/demo/reset', json={"operation_id": str(uuid4())}, headers=headers("admin")).status_code == 200
    assert client.get('/api/v1/transactions', headers=headers()).json()["total"] == 0


def test_cors_headers_on_auth_failure_and_preflight(client):
    response = client.get('/api/v1/workspace', headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 401
    assert response.headers['access-control-allow-origin'] == 'http://localhost:5173'
    preflight = client.options('/api/v1/workspace', headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "Authorization"})
    assert preflight.status_code == 200
    assert client.post('/api/v1/transactions', json=body(), headers={**headers(), "Origin": "https://evil.example"}).status_code == 403


def test_rate_limit_and_public_analytics():
    app = create_app(settings(request_limit_per_minute=2), token_verifier=verify)
    with TestClient(app) as c:
        assert c.get('/api/v1/account', headers=headers()).status_code == 200
        assert c.get('/api/v1/account', headers=headers()).status_code == 200
        r = c.get('/api/v1/account', headers=headers())
        assert r.status_code == 429 and r.headers['retry-after'] == '60'
        assert c.get('/api/v1/analytics/periods').status_code == 200


def test_hosted_mode_fail_closed(monkeypatch):
    monkeypatch.delenv('FIREBASE_AUTH_EMULATOR_HOST', raising=False)
    monkeypatch.delenv('FIRESTORE_EMULATOR_HOST', raising=False)
    cloud = dict(auth_mode='firebase', storage_mode='cloud', auth_project='refundradar-test-project', firestore_project='refundradar-test-project', cors_origins=['https://portfolio.example'], allowed_hosts=['api.example'])
    for change in [{"storage_mode": "memory"}, {"auth_project": "demo-refundradar"}, {"allowed_hosts": ["*"]}, {"cors_origins": ["http://portfolio.example"]}, {"firestore_emulator_host": "127.0.0.1:8080"}]:
        with pytest.raises(ValidationError):
            settings(**{**cloud, **change})
    # Missing credentials are rejected before an ADC/Firestore request.
    app = create_app(settings(**cloud), token_verifier=verify)
    with TestClient(app, base_url='https://api.example') as c:
        assert c.get('/api/v1/workspace').status_code == 401
        assert c.get('/api/v1/workspace', headers=headers('expired')).status_code == 401
        assert c.get('/api/v1/health', headers={'Host': 'evil.example'}).status_code == 400
    monkeypatch.setenv('FIREBASE_AUTH_EMULATOR_HOST', '127.0.0.1:9099')
    with pytest.raises(ValidationError):
        settings(**cloud)


def test_hosted_verifier_uses_admin_validation(monkeypatch):
    monkeypatch.delenv('FIREBASE_AUTH_EMULATOR_HOST', raising=False)
    s = settings().model_copy(update={'auth_mode': 'firebase'})
    verifier = FirebaseVerifier(s)
    with patch('firebase_admin.auth.verify_id_token', return_value={'uid': 'verified-uid', 'iat': int(time.time())-10, 'exp': int(time.time())+100}) as verify_token:
        assert verifier('synthetic-token') == Principal('verified-uid')
        assert verify_token.call_args.kwargs['check_revoked'] is True
        assert verify_token.call_args.kwargs['clock_skew_seconds'] == 0
    with patch('firebase_admin.auth.verify_id_token', side_effect=ValueError('expired')):
        with pytest.raises(ValueError): verifier('synthetic-expired')


def test_cloud_adapter_uses_adc_without_emulator_or_anonymous_credentials(monkeypatch):
    from app.db.firestore import FirestoreLedgerRepository
    monkeypatch.delenv('FIREBASE_AUTH_EMULATOR_HOST', raising=False)
    monkeypatch.delenv('FIRESTORE_EMULATOR_HOST', raising=False)
    config = settings(auth_mode='firebase', storage_mode='cloud', auth_project='refundradar-test-project', firestore_project='refundradar-test-project', cors_origins=['https://portfolio.example'], allowed_hosts=['api.example'])
    with patch('app.db.firestore.firestore.Client') as factory:
        repo = FirestoreLedgerRepository(config, owner_uid='verified-uid')
        assert factory.call_args.kwargs == {'project':'refundradar-test-project'}
        assert repo.rpc_timeout == 10
        assert 'FIRESTORE_EMULATOR_HOST' not in os.environ
    with pytest.raises(ValueError): FirestoreLedgerRepository(config)


def test_concurrent_identities_do_not_cross_request_context(client):
    from concurrent.futures import ThreadPoolExecutor
    def create(index):
        user = 'alice' if index % 2 else 'bob'
        response = client.post('/api/v1/transactions',json=body(merchant=user+' shop'),headers=headers(user))
        assert response.status_code == 201
        return user, response.json()['id']
    with ThreadPoolExecutor(max_workers=4) as pool:
        created = list(pool.map(create, range(12)))
    for user in ['alice','bob']:
        response = client.get('/api/v1/transactions',headers=headers(user)).json()
        assert response['total'] == 6
        assert all(tx['merchant'] == user+' shop' for tx in response['items'])


def test_sandbox_owner_routing_and_duplicate_webhooks():
    import hmac, hashlib
    provider = FakeRazorpay()
    config = settings(razorpay_enabled=True, razorpay_test_key_id='rzp_test_Dummy00001', razorpay_test_key_secret='synthetic-api-secret', razorpay_webhook_secret='synthetic-webhook-secret-123456')
    app = create_app(config, payment_provider=provider, token_verifier=verify)
    with TestClient(app) as c:
        payload = {'operation_id': str(uuid4()), 'amount_paise': 100000}
        a = c.post('/api/v1/sandbox/orders', json=payload, headers=headers()).json()
        b = c.post('/api/v1/sandbox/orders', json=payload, headers=headers('bob')).json()
        assert a['receipt'] != b['receipt']
        assert c.get('/api/v1/sandbox/orders/'+a['id'], headers=headers('bob')).json()['receipt'] == b['receipt']
        unique = c.post('/api/v1/sandbox/orders', json={'operation_id': str(uuid4()), 'amount_paise':10000}, headers=headers()).json()
        for suffix in ['', '/checkout']:
            assert c.get('/api/v1/sandbox/orders/'+unique['id']+suffix, headers=headers('bob')).status_code == 404
        for suffix, data in [('/sync', {}), ('/refunds', {'operation_id':str(uuid4()), 'payment_id':'pay_Unknown', 'amount_paise':100}), ('/verify', {'razorpay_order_id':a['provider_order_id'], 'razorpay_payment_id':'pay_Unknown', 'razorpay_signature':'0'*64})]:
            # Local order IDs are operation UUIDs; deliberately same UUID exists for B.
            # Use a separately created A order for ID-based denial.
            own = c.post('/api/v1/sandbox/orders', json={'operation_id': str(uuid4()), 'amount_paise':10000}, headers=headers()).json()
            assert c.post('/api/v1/sandbox/orders/'+own['id']+suffix, json=data, headers=headers('bob')).status_code == 404
        payment = provider.pay(a['provider_order_id'])
        raw = json.dumps({'event':'payment.captured','payload':{'payment':{'entity':payment}}}).encode()
        signature = hmac.new(config.razorpay_webhook_secret.get_secret_value().encode(),raw,hashlib.sha256).hexdigest()
        for _ in range(2):
            response = c.post('/api/v1/sandbox/webhooks/razorpay',content=raw,headers={'X-Razorpay-Signature':signature,'X-Razorpay-Event-Id':'synthetic-event'})
            assert response.status_code == 200, response.text
        assert c.get('/api/v1/sandbox/orders/'+b['id'], headers=headers('bob')).json()['payments'] == {}
        assert c.post('/api/v1/sandbox/webhooks/razorpay',content=raw,headers={'X-Razorpay-Signature':'0'*64}).status_code == 400


@pytest.mark.skipif(not os.getenv('REFUNDRADAR_TEST_AUTH_EMULATOR'), reason='Explicit Auth emulator opt-in required')
def test_real_auth_emulator_and_firestore(monkeypatch):
    host = os.environ['REFUNDRADAR_TEST_AUTH_EMULATOR']
    database = os.environ.get('REFUNDRADAR_TEST_EMULATOR')
    if not database: pytest.skip('Explicit Firestore emulator opt-in required')
    config = settings(storage_mode='firestore', firestore_emulator_host=database, auth_emulator_host=host)
    app = create_app(config)
    tokens, uids = [], []
    for _ in range(2):
        email = 'phase12-'+uuid4().hex+'@example.test'
        response = requests.post(f'http://{host}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=demo-key', json={'email':email,'password':'Synthetic-password-12','returnSecureToken':True},timeout=10)
        assert response.status_code == 200
        tokens.append(response.json()['idToken']); uids.append(response.json()['localId'])
        login = requests.post(f'http://{host}/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-key', json={'email':email,'password':'Synthetic-password-12','returnSecureToken':True},timeout=10)
        assert login.status_code == 200
    try:
        with TestClient(app) as c:
            a = c.post('/api/v1/transactions',json=body(),headers=headers(tokens[0]))
            assert a.status_code == 201, a.text
            assert c.get('/api/v1/transactions/'+a.json()['id'],headers=headers(tokens[1])).status_code == 404
            assert c.get('/api/v1/workspace',headers=headers(tokens[1])).json()['transactions'] == []
            # Real emulator token validation rejects expired and wrong-audience tokens.
            parts = tokens[0].split('.')
            payload = json.loads(base64.urlsafe_b64decode(parts[1]+'=='))
            for changes in [{'exp':int(time.time())-100}, {'aud':'wrong-project'}, {'iss':'https://securetoken.google.com/wrong-project'}]:
                parts[1] = base64.urlsafe_b64encode(json.dumps({**payload,**changes}).encode()).decode().rstrip('=')
                assert c.get('/api/v1/workspace',headers=headers('.'.join(parts))).status_code == 401
            repo = app.state.ledger.repository.for_uid(uids[0])
            assert repo.root.get().to_dict()['owner_uid'] == uids[0]
            repo.root.update({'owner_uid':'synthetic-other-owner'})
            assert c.get('/api/v1/workspace',headers=headers(tokens[0])).status_code == 403
            repo.root.update({'owner_uid':uids[0]})
            # A fresh app instance reads the same user's committed records.
            with TestClient(create_app(config)) as restarted:
                assert restarted.get('/api/v1/transactions/'+a.json()['id'],headers=headers(tokens[0])).status_code == 200
            # Quota receipts are shared by independent service/repository instances.
            from app.core.auth import principal
            from app.services.errors import DomainError
            import hashlib
            quota_key = 'test-quota-'+uuid4().hex
            context = principal.set(Principal(uids[0]))
            try:
                first = app.state.ledger.repository
                second = create_app(config).state.ledger.repository
                first.quota(quota_key,2)
                second.quota(quota_key,2)
                with pytest.raises(DomainError) as error: first.quota(quota_key,2)
                assert error.value.status_code == 429
                first.client.collection('request_quotas').document(hashlib.sha256(quota_key.encode()).hexdigest()).delete()
                # Two users share the global admission counter. Both atomic
                # reservations must complete, rather than mutually timing out.
                from concurrent.futures import ThreadPoolExecutor
                concurrent_key = 'test-quota-concurrent-' + uuid4().hex
                def reserve_for(uid):
                    identity = principal.set(Principal(uid))
                    try:
                        first.quota(concurrent_key, 2)
                    finally:
                        principal.reset(identity)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    list(pool.map(reserve_for, uids))
                with pytest.raises(DomainError) as error:
                    first.quota(concurrent_key, 2)
                assert error.value.status_code == 429
                first.client.collection('request_quotas').document(hashlib.sha256(concurrent_key.encode()).hexdigest()).delete()
            finally:
                principal.reset(context)
            from firebase_admin import auth
            verifier = FirebaseVerifier(config)
            auth.update_user(uids[1],disabled=True,app=verifier.app)
            assert c.get('/api/v1/workspace',headers=headers(tokens[1])).status_code == 401
    finally:
        for uid in uids:
            repo = app.state.ledger.repository.for_uid(uid)
            assert repo.root.id.startswith('test-')
            repo.client.recursive_delete(repo.root)
