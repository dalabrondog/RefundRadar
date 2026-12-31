import { useEffect, useState, type ReactNode, type FormEvent } from "react";
import { createUserWithEmailAndPassword, onIdTokenChanged, signInWithEmailAndPassword, signOut, sendPasswordResetEmail, type User } from "firebase/auth";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Radar } from "lucide-react";
import { firebaseAuth, persistenceReady, authMode, authConfigurationError } from "../lib/auth";
import { Session } from "../hooks/sessionContext";
import { useSession } from "../hooks/useSession";

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(!firebaseAuth);
  const [error, setError] = useState("");
  const [admin, setAdmin] = useState(!firebaseAuth);
  useEffect(() => {
    if (!firebaseAuth) return;
    let generation = 0;
    const stop = onIdTokenChanged(firebaseAuth, next => {
      const id = ++generation;
      setUser(next); setReady(true); setAdmin(false); if (next) setError("");
      if (next) void next.getIdTokenResult().then(result => { if (id === generation) setAdmin(result.claims.refundradar_admin === true); }).catch(() => {});
    }, () => { setUser(null); setReady(true); setError("We could not restore your session. Sign in again."); });
    const expired = () => { setError("Your session expired. Sign in again to continue."); void signOut(firebaseAuth!).catch(() => { setUser(null); setReady(true); }); };
    window.addEventListener("refundradar-session-expired", expired);
    return () => { generation++; stop(); window.removeEventListener("refundradar-session-expired", expired); };
  }, []);
  return <Session.Provider value={{ user, ready, error, admin }}>{children}</Session.Provider>;
}
function authError(error: unknown) {
  const code = (error as { code?: string })?.code;
  if (code === "auth/network-request-failed") return "Cannot reach the sign-in service. Check your connection and try again.";
  if (code === "auth/too-many-requests") return "Too many attempts. Wait a moment before trying again.";
  if (code === "auth/weak-password") return "Use a password with at least eight characters.";
  if (code === "auth/email-already-in-use") return "Unable to create an account. Try signing in or reset your password.";
  return "Unable to sign in. Check your email and password, then try again.";
}
export function AuthScreen() {
  const { pathname } = useLocation();
  const register = pathname === "/register";
  const navigate = useNavigate();
  const session = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  async function resetPassword() {
    setError(""); setNotice("");
    if (!email.trim().includes("@")) { setError("Enter your email above to request a password reset."); return; }
    setBusy(true);
    try { await sendPasswordResetEmail(firebaseAuth!, email.trim()); setNotice("If an account exists, password reset instructions are available in your email or the local Auth Emulator terminal."); }
    catch { setError("Cannot request a password reset. Check your connection and try again."); }
    finally { setBusy(false); }
  }
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      await persistenceReady;
      if (register) await createUserWithEmailAndPassword(firebaseAuth!, email.trim(), password);
      else await signInWithEmailAndPassword(firebaseAuth!, email.trim(), password);
      navigate("/", { replace: true });
    } catch (next) { setError(authError(next)); }
    finally { setBusy(false); }
  }
  return <main className="auth-layout"><section className="auth-intro"><Link to="/login" className="auth-wordmark"><Radar aria-hidden="true" />RefundRadar</Link><p>A private workspace for simulated payments, refund tracking and sourced financial guidance.</p><p className="note">Synthetic records and Razorpay Test Mode only. No bank account is connected.</p></section><section className="auth-form" aria-labelledby="auth-title"><h1 id="auth-title">{register ? "Create your account" : "Sign in"}</h1><p>{register ? "Your workspace is separate from every other account." : "Continue to your RefundRadar workspace."}</p>{authMode === "emulator" && <p className="note">Local Auth Emulator. Use a fictional email and a test password.</p>}<form onSubmit={submit}><label>Email<input type="email" autoComplete="email" required maxLength={254} value={email} disabled={busy} onChange={e => setEmail(e.target.value)} /></label><label>Password<input type="password" autoComplete={register ? "new-password" : "current-password"} required minLength={register ? 8 : 1} maxLength={128} value={password} disabled={busy} onChange={e => setPassword(e.target.value)} /></label>{(error || session.error) && <p className="field-error" role="alert">{error || session.error}</p>}<button className="primary" disabled={busy}>{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button>{!register && <button type="button" className="text-button" disabled={busy} onClick={() => void resetPassword()}>Forgot password?</button>}{notice && <p role="status">{notice}</p>}</form><p>{register ? "Already have an account? " : "New to RefundRadar? "}<Link to={register ? "/login" : "/register"}>{register ? "Sign in" : "Create an account"}</Link></p></section></main>;
}
export function RequireSession({ children }: { children: ReactNode }) {
  const { user, ready } = useSession();
  const { pathname } = useLocation();
  if (authConfigurationError) return <main className="auth-loading"><h1>Sign-in unavailable</h1><p role="alert">{authConfigurationError}</p></main>;
  if (!firebaseAuth) return <>{children}</>;
  if (!ready) return <main className="auth-loading" role="status">Checking your session…</main>;
  if (!user) return pathname === "/login" || pathname === "/register" ? <AuthScreen key={pathname} /> : <Navigate to="/login" replace />;
  if (pathname === "/login" || pathname === "/register") return <Navigate to="/" replace />;
  return <div key={user.uid}>{children}</div>;
}
export function AccountPanel() {
  const { user } = useSession();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  if (!firebaseAuth || !user) return null;
  async function action(reset: boolean) {
    setBusy(true); setMessage("");
    try {
      if (reset) { await sendPasswordResetEmail(firebaseAuth!, user!.email!); setMessage("Password reset requested. Check your email, or the local emulator terminal during development."); }
      else await signOut(firebaseAuth!);
    } catch { setMessage("Account action failed. Check your connection and try again."); }
    finally { setBusy(false); }
  }
  return <section className="panel settings-panel account-panel"><div className="section-head"><div><h2>Your account</h2><p>Signed in as {user.email}</p></div></div><div className="account-body"><p>Your synthetic workspace is private to this account. Signing out clears it from this screen.</p><div className="account-actions"><button disabled={busy} onClick={() => void action(true)}>Reset password</button><button disabled={busy} onClick={() => void action(false)}>Sign out</button></div>{message && <p role="status">{message}</p>}</div></section>;
}
