import { useEffect, useState } from "react";
import { storageService, type StorageStatus } from "../services/storage";
import { useWorkspace } from "../hooks/useWorkspace";
import { transactionService } from "../services/transactions";
import { dateLabel } from "../utils/finance";
import { Dialog, ErrorBox } from "../components/UI";
import { AccountPanel } from "../components/Authentication";
import { useSession } from "../hooks/useSession";
export function Settings() {
  const { admin, user } = useSession();
  const { snapshot, reset, notify } = useWorkspace();
  const [resetId, setResetId] = useState(() => crypto.randomUUID());
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);
  const [storage, setStorage] = useState<StorageStatus | null>(null);
  const [storageError, setStorageError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [checking, setChecking] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    storageService.status(controller.signal).then((next) => {
      if (!controller.signal.aborted) { setStorage(next); setStorageError(""); setChecking(false); }
    }).catch(() => {
      if (!controller.signal.aborted) { setStorageError("Storage status unavailable. Reconnect the backend and check again."); setChecking(false); }
    });
    return () => controller.abort();
  }, [attempt]);
  async function restore() {
    setBusy(true);
    setError("");
    try {
      await reset(resetId);
      setConfirm(false);
    } catch (error) {
      setError(error instanceof Error ? error.message : "Reset failed.");
    } finally {
      setBusy(false);
    }
  }
  async function download() {
    setExporting(true);
    setError("");
    try {
      await transactionService.exportCsv();
      notify("Demo workspace exported.");
    } catch (error) {
      setError(error instanceof Error ? error.message : "Export failed.");
    } finally {
      setExporting(false);
    }
  }
  return (
    <>
      <AccountPanel />
      <section className="panel settings-panel">
        <div className="section-head">
          <div>
            <h2>{user ? "Your workspace" : "Demo workspace"}</h2>
            <p>{user ? "Private storage and synthetic records" : "Local storage and synthetic sample data"}</p>
          </div>
        </div>
        {error && !confirm && <ErrorBox message={error} />}
        <dl className="settings-list">
          <div>
            <dt>Currency</dt>
            <dd>Indian rupee (INR). Amounts stored as integer paise.</dd>
          </div>
          <div>
            <dt>Demo clock</dt>
            <dd>
              {snapshot && dateLabel(snapshot.dashboard.demo_date)} / fixed for
              reproducible deadlines
            </dd>
          </div>
          <div>
            <dt>Storage mode</dt>
            <dd>
              {storage ? storage.mode === "cloud" ? "Cloud Firestore" : storage.mode === "firestore" ? "Firestore Emulator" : "In-memory test storage" : "Not confirmed"}
            </dd>
          </div>
          <div>
            <dt>Database</dt>
            <dd>
              <p role="status">{checking ? "Checking connection..." : storageError || (storage?.available ? "Connected" : "Unavailable")}</p>
              {storage && <p>{storage.message}</p>}
              {storage?.mode === "firestore" && <p className="reference">{storage.project} / {storage.workspace} / {storage.endpoint}</p>}
              <button className="text-button" disabled={checking} onClick={() => { setChecking(true); setAttempt((n) => n + 1); }}>Check database connection</button>
            </dd>
          </div>
          <div>
            <dt>Persistence</dt>
            <dd>{storage?.mode === "cloud" ? "Records are stored in your private cloud workspace. Backup and retention require a separately reviewed plan." : storage?.mode === "firestore" ? "Backend restarts keep records. Export the emulator before stopping it; import that backup on restart. Unexpected shutdowns can lose unexported changes." : storage?.mode === "memory" ? "Temporary test storage. Backend restarts clear changes." : "Confirm storage status before relying on saved records."}</dd>
          </div>
          <div>
            <dt>Backend integration</dt>
            <dd>
              Transactions, refunds, disputes, events, exports and dashboard
              values come from FastAPI.
            </dd>
          </div>
        </dl>
        <div className="settings-action">
          <div>
            <h3>Export workspace</h3>
            <p>Download all current synthetic transactions from the backend.</p>
          </div>
          <button
            onClick={() => {
              void download();
            }}
            disabled={exporting || !snapshot || !storage?.available}
          >
            {exporting ? "Exporting..." : "Export CSV"}
          </button>
        </div>
        <div className="settings-action">
          <div>
            <h3>Restore sample data</h3>
            <p>
              Restore internal simulation samples for all connected tabs. Razorpay sandbox records and provider-operation receipts are retained.
              {!admin && " Sample restoration requires administrator permission."}
            </p>
          </div>
          <button
            className="danger-button"
            disabled={!snapshot || !storage?.available || !admin}
            onClick={() => {
              setError("");
              setResetId(crypto.randomUUID());
              setConfirm(true);
            }}
          >
            Reset demo
          </button>
        </div>
      </section>
      {confirm && (
        <Dialog
          title="Reset demo workspace?"
          closeDisabled={busy}
          close={() => {
            if (!busy) setConfirm(false);
          }}
        >
          <p>
            Internal simulation changes will be replaced with the original samples.
            Sandbox records and operation receipts are retained. Export a database backup first to keep a full copy.
          </p>
          {error && <ErrorBox message={error} />}
          <div className="dialog-actions">
            <button onClick={() => setConfirm(false)} disabled={busy}>
              Keep workspace
            </button>
            <button
              className="danger-button"
              disabled={busy}
              onClick={() => {
                void restore();
              }}
            >
              {busy ? "Resetting..." : "Reset demo"}
            </button>
          </div>
        </Dialog>
      )}
    </>
  );
}
