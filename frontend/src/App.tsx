import { useEffect, useRef, useState } from "react";
import {
  BrowserRouter,
  NavLink,
  Link,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import {
  Radar,
  LayoutDashboard,
  ArrowLeftRight,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  ChartNoAxesCombined,
  Settings as SettingsIcon,
  Menu,
  X,
  Plus,
  CreditCard,
  RefreshCw,
  Database,
} from "lucide-react";
import { WorkspaceProvider } from "./hooks/WorkspaceProvider";
import { useWorkspace } from "./hooks/useWorkspace";
import { useHealth } from "./hooks/useHealth";
import { dateLabel } from "./utils/finance";
import type { Transaction } from "./models/transaction";
import { NewTransaction } from "./components/NewTransaction";
import { TransactionDetails } from "./components/TransactionDetails";
import { ErrorBox } from "./components/UI";
import { Overview } from "./pages/Overview";
import { Transactions } from "./pages/Transactions";
import { Refunds } from "./pages/Refunds";
import { Disputes } from "./pages/Disputes";
import { Settings } from "./pages/Settings";
import { Analytics } from "./pages/Analytics";
import { Assistant } from "./pages/Assistant";
import { Sandbox } from "./pages/Sandbox";
import { SessionProvider, RequireSession } from "./components/Authentication";
import { useSession } from "./hooks/useSession";
const navigation = [
  { path: "/", label: "Overview", icon: LayoutDashboard },
  { path: "/transactions", label: "Transactions", icon: ArrowLeftRight },
  { path: "/refunds", label: "Refund Tracker", icon: RotateCcw },
  { path: "/disputes", label: "Disputes", icon: ShieldAlert },
  { path: "/assistant", label: "AI Assistant", icon: Sparkles },
  { path: "/sandbox", label: "Payment Sandbox", icon: CreditCard },
  { path: "/analytics", label: "Payment Analytics", icon: ChartNoAxesCombined },
  { path: "/settings", label: "Settings", icon: SettingsIcon },
];
function Shell() {
  const session = useSession();
  const { pathname } = useLocation();
  const { snapshot, loading, error, reload, notice } = useWorkspace();
  const health = useHealth();
  const [mobile, setMobile] = useState(false);
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState<Transaction | null>(null);
  const keyboardNavigation = useRef(false);
  useEffect(() => {
    const keyboard = () => {
      keyboardNavigation.current = true;
    };
    const pointer = () => {
      keyboardNavigation.current = false;
    };
    window.addEventListener("keydown", keyboard);
    window.addEventListener("pointerdown", pointer);
    return () => {
      window.removeEventListener("keydown", keyboard);
      window.removeEventListener("pointerdown", pointer);
    };
  }, []);
  const title =
    navigation.find((n) => n.path === pathname)?.label ?? "Page not found";
  useEffect(() => {
    document.title = `${title} | RefundRadar`;
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
    if (keyboardNavigation.current)
      document.getElementById("page-title")?.focus();
  }, [title, pathname]);
  useEffect(() => {
    if (!mobile) return;
    document.querySelector<HTMLAnchorElement>("#main-navigation a")?.focus();
    const listener = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMobile(false);
        document.getElementById("navigation-toggle")?.focus();
      }
    };
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, [mobile]);
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <aside className="sidebar">
        <Link to="/" className="wordmark">
          <span className="brand-symbol">
            <Radar />
          </span>
          RefundRadar<span className="wordmark-dot">.</span>
        </Link>
        <div className="workspace-label">
          <Database />
          <div>
            <strong>{session.user ? "Your workspace" : "Demo workspace"}</strong>
            <span>{session.user ? "Private simulation" : "Local simulation"}</span>
          </div>
        </div>
        <nav
          aria-label="Main navigation"
          id="main-navigation"
          className={mobile ? "navigation expanded" : "navigation"}
        >
          {navigation.map(({ path, label, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === "/"}
              onClick={() => setMobile(false)}
            >
              <Icon />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          <p>Educational simulation.<br />No real money or bank connections.</p>
        </div>
      </aside>
      <div className="workspace-main">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> <strong>{title}</strong>
          </div>
          <div className="connection">
            <span role="status" className={`connection-label ${health.status}`}>
              <span aria-hidden="true" />
              Backend {health.status}
            </span>
            <button
              className="icon-button"
              disabled={health.status === "checking"}
              onClick={() => {
                health.reconnect();
                reload();
              }}
              aria-label="Reconnect backend"
            >
              <RefreshCw />
            </button>
          </div>
          <button
            id="navigation-toggle"
            className="icon-button mobile-toggle"
            aria-controls="main-navigation"
            aria-expanded={mobile}
            aria-label={mobile ? "Close navigation" : "Open navigation"}
            onClick={() => setMobile(!mobile)}
          >
            {mobile ? <X /> : <Menu />}
          </button>
        </header>
        <main id="main" tabIndex={-1}>
          <div className="page-heading">
            <div>
              <h1 id="page-title" tabIndex={-1}>
                {title}
              </h1>
            </div>
            {pathname !== "/analytics" && <button
              className="primary"
              onClick={() => setCreating(true)}
              disabled={loading || !!error}
            >
              <Plus />
              New Transaction
            </button>}
          </div>
          {pathname === "/analytics" ? <div className="demo-strip"><span><Database />PhonePe Pulse · Published aggregates</span><span>Public data · separate from workspace simulation</span></div> : <div className="demo-strip">
            <span>
              <Database />
              Synthetic workspace
            </span>
            <span>
              Demo date:{" "}
              {snapshot
                ? dateLabel(snapshot.dashboard.demo_date)
                : "loading..."}
            </span>
          </div>}
          {pathname !== "/analytics" && health.status === "offline" && !error && (
            <ErrorBox
              message="Backend offline. Data cannot be loaded or changed until reconnection."
              retry={() => {
                health.reconnect();
                reload();
              }}
            />
          )}
          {loading && pathname !== "/analytics" ? (
            <div className="loading" role="status">
              <RefreshCw />
              Loading demo workspace...
            </div>
          ) : error && pathname !== "/analytics" ? (
            <><ErrorBox
              message={error}
              retry={() => {
                health.reconnect();
                reload();
              }}
            />{pathname === "/settings" && <Settings />}</>
          ) : (
            <Routes>
              <Route path="/sandbox" element={<Sandbox />} />
              <Route path="/" element={<Overview open={setSelected} />} />
              <Route
                path="/transactions"
                element={<Transactions open={setSelected} />}
              />
              <Route path="/refunds" element={<Refunds open={setSelected} />} />
              <Route
                path="/disputes"
                element={<Disputes open={setSelected} />}
              />
              <Route
                path="/assistant"
                element={<Assistant />}
              />
              <Route
                path="/analytics"
                element={<Analytics />}
              />
              <Route path="/settings" element={<Settings />} />
              <Route
                path="*"
                element={
                  <section className="panel unavailable">
                    <h2>This page does not exist</h2>
                    <Link to="/">Return to Overview</Link>
                  </section>
                }
              />
            </Routes>
          )}
          <footer className="page-footer">
            {pathname === "/analytics" ? "PhonePe Pulse / Published platform aggregates / CDLA-Permissive-2.0" : <>RefundRadar / Synthetic demonstration /{" "}{snapshot?.dashboard.transaction_count ?? 0} internal transactions</>}
          </footer>
        </main>
      </div>
      {creating && <NewTransaction close={() => setCreating(false)} />}
      {selected && (
        <TransactionDetails
          transaction={selected}
          close={() => setSelected(null)}
        />
      )}
      {notice && (
        <div className="toast" role="status">
          {notice}
        </div>
      )}
    </div>
  );
}
export default function App() {
  return (
    <BrowserRouter>
      <SessionProvider><RequireSession><WorkspaceProvider>
        <Shell />
      </WorkspaceProvider></RequireSession></SessionProvider>
    </BrowserRouter>
  );
}
