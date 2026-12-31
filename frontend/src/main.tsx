import { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import {
  ChartNoAxesCombined,
  ClipboardList,
  LogOut,
  LayoutDashboard,
  ShieldCheck,
  ArrowRight,
  Eye,
  EyeOff,
} from "lucide-react";
import { session, logout, api, type Session } from "./api";
import { Overview, Explorer } from "./Analytics";
import { Workspace, Detail } from "./Workspace";
import "@fontsource-variable/inter";
import "./style.css";

function Brand() {
  return (
    <strong className="brand">
      <svg viewBox="0 0 32 36" aria-hidden="true">
        <path d="M16 1 31 7v10q0 11-15 18Q1 28 1 17V7Z" fill="#3389ff" />
        <path
          d="M7 11l9 8 9-8M16 19v8"
          fill="none"
          stroke="white"
          strokeWidth="3"
          strokeLinecap="round"
        />
      </svg>
      YieldGuard
    </strong>
  );
}
function Login() {
  const [error, fail] = useState(""),
    [busy, wait] = useState(false),
    [show, toggle] = useState(false);
  return (
    <main className="login">
      <div className="intro">
        <Brand />
        <div className="wafer" aria-hidden="true">
          {Array.from({ length: 484 }, (_, i) => (
            <i
              key={i}
              style={{
                opacity: 0.18 + (((i * 17) ^ ((i % 22) * 53)) % 70) / 100,
              }}
            />
          ))}
        </div>
        <div>
          <span className="eyebrow">SECOM &nbsp; / &nbsp; PROCESS QUALITY</span>
          <h1>
            Semiconductor yield
            <br />
            investigations
          </h1>
        </div>
      </div>
      <form
        className="sign"
        onSubmit={async (e) => {
          e.preventDefault();
          wait(true);
          fail("");
          const fields = new FormData(e.currentTarget);
          try {
            const s = await api<Session>(
              "/token",
              new URLSearchParams({
                username: String(fields.get("username")),
                password: String(fields.get("password")),
              }),
            );
            sessionStorage.setItem("session", JSON.stringify(s));
            location.replace("/");
          } catch (err) {
            fail((err as Error).message);
            wait(false);
          }
        }}
      >
        <h1>Sign in</h1>
        <p>Use your engineer or quality manager account.</p>
        <label>
          Username
          <input autoComplete="username" name="username" required />
        </label>
        <label>
          Password
          <span className="password">
            <input
              autoComplete="current-password"
              name="password"
              type={show ? "text" : "password"}
              required
            />
            <button
              type="button"
              aria-label={show ? "Hide password" : "Show password"}
              onClick={() => toggle(!show)}
            >
              {show ? <EyeOff /> : <Eye />}
            </button>
          </span>
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
          <ArrowRight />
        </button>
      </form>
    </main>
  );
}
function App() {
  const s = session();
  if (!s) return <Login />;
  const manager = s.user.role === "manager";
  return (
    <>
      <header>
        <div className="bar">
          <Brand />
          <nav>
            <NavLink to="/">
              <LayoutDashboard />
              Overview
            </NavLink>
            <NavLink to="/features">
              <ChartNoAxesCombined />
              Feature rankings
            </NavLink>
            <NavLink to="/workspace">
              <ClipboardList />
              8D workspace
            </NavLink>
            {manager && (
              <NavLink to="/approval">
                <ShieldCheck />
                Approval
              </NavLink>
            )}
          </nav>
          <span className="user">
            {manager ? "Quality manager" : "Engineer"}
          </span>
          <button
            className="logout"
            aria-label="Sign out"
            title="Sign out"
            onClick={logout}
          >
            <LogOut />
          </button>
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/features" element={<Explorer manager={manager} />} />
          <Route path="/workspace" element={<Workspace key="all" />} />
          {manager && (
            <Route
              path="/approval"
              element={<Workspace key="approval" approval />}
            />
          )}
          <Route path="/workspace/:id" element={<Detail manager={manager} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
