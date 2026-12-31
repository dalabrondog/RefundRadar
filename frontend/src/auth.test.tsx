import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import type { User } from "firebase/auth";
import { SessionProvider, RequireSession, AccountPanel } from "./components/Authentication";

const fake = vi.hoisted(() => ({ listener: null as null | ((user: User | null) => void), user: null as User | null, failure: "", create: vi.fn(), login: vi.fn(), logout: vi.fn(), reset: vi.fn() }));
vi.mock("./lib/auth", () => ({ firebaseAuth: {}, authMode: "emulator", authConfigurationError: "", persistenceReady: Promise.resolve() }));
vi.mock("firebase/auth", () => ({
  onIdTokenChanged: (_auth: unknown, callback: (user: User | null) => void) => { fake.listener = callback; callback(fake.user); return () => { fake.listener = null; }; },
  createUserWithEmailAndPassword: async (_auth: unknown, email: string, password: string) => { fake.create(email,password); if (fake.failure) throw { code: fake.failure }; fake.user = user(email); fake.listener?.(fake.user); },
  signInWithEmailAndPassword: async (_auth: unknown, email: string, password: string) => { fake.login(email,password); if (fake.failure) throw { code: fake.failure }; fake.user = user(email); fake.listener?.(fake.user); },
  signOut: async () => { fake.logout(); fake.user = null; fake.listener?.(null); },
  sendPasswordResetEmail: async (_auth: unknown, email: string) => { fake.reset(email); },
}));
function user(email: string) { return { uid: email, email, getIdTokenResult: async () => ({claims:{}}) } as unknown as User; }
function mount(path = "/") {
  render(<MemoryRouter initialEntries={[path]}><SessionProvider><RequireSession><h1>Private workspace</h1><AccountPanel /></RequireSession></SessionProvider></MemoryRouter>);
}
async function fill() {
  const ui = userEvent.setup();
  await ui.type(screen.getByLabelText("Email"), "fictional@example.test");
  await ui.type(screen.getByLabelText("Password"), "Synthetic-password-12");
  return ui;
}
beforeEach(() => { fake.user = null; fake.failure = ""; vi.clearAllMocks(); });
afterEach(cleanup);
describe("authenticated routes", () => {
  it("redirects a protected route to sign in without mounting workspace data", async () => {
    mount("/transactions");
    expect(await screen.findByRole("heading", {name:"Sign in"})).toBeTruthy();
    expect(screen.queryByRole("heading", {name:"Private workspace"})).toBeNull();
  });
  it("registers then signs out and removes private content", async () => {
    mount("/register"); const ui = await fill();
    await ui.click(screen.getByRole("button", {name:"Create account"}));
    expect(await screen.findByRole("heading", {name:"Private workspace"})).toBeTruthy();
    expect(fake.create).toHaveBeenCalledWith("fictional@example.test", "Synthetic-password-12");
    await ui.click(screen.getByRole("button", {name:"Sign out"}));
    expect(await screen.findByRole("heading", {name:"Sign in"})).toBeTruthy();
    expect(screen.queryByText("Signed in as fictional@example.test")).toBeNull();
  });
  it("logs in and requests password reset", async () => {
    mount("/login"); const ui = await fill();
    await ui.click(screen.getByRole("button", {name:"Sign in"}));
    await screen.findByRole("heading", {name:"Private workspace"});
    await ui.click(screen.getByRole("button", {name:"Reset password"}));
    expect(fake.reset).toHaveBeenCalledWith("fictional@example.test");
    expect(await screen.findByRole("status")).toBeTruthy();
  });
  it("shows a useful offline error and preserves input", async () => {
    fake.failure = "auth/network-request-failed"; mount("/login"); const ui = await fill();
    await ui.click(screen.getByRole("button", {name:"Sign in"}));
    expect((await screen.findByRole("alert")).textContent).toContain("Cannot reach");
    expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("fictional@example.test");
  });
  it("offers password recovery before signing in", async () => {
    mount("/login"); const ui = userEvent.setup();
    await ui.type(screen.getByLabelText("Email"), "fictional@example.test");
    await ui.click(screen.getByRole("button", {name:"Forgot password?"}));
    expect(fake.reset).toHaveBeenCalledWith("fictional@example.test");
    expect((await screen.findByRole("status")).textContent).toContain("If an account exists");
  });
  it("clears the private view when the API expires the session", async () => {
    fake.user = user("fictional@example.test"); mount();
    await screen.findByRole("heading", {name:"Private workspace"});
    await act(async () => { window.dispatchEvent(new Event("refundradar-session-expired")); });
    await waitFor(() => expect(screen.queryByRole("heading", {name:"Private workspace"})).toBeNull());
    expect((await screen.findByRole("alert")).textContent).toContain("session expired");
  });
});
