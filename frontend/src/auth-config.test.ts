import { afterEach, expect, it, vi } from "vitest";
afterEach(() => { vi.unstubAllEnvs(); vi.resetModules(); });
it("fails closed with a visible configuration error for missing hosted settings", async () => {
  vi.stubEnv("VITE_AUTH_MODE", "firebase"); vi.stubEnv("VITE_FIREBASE_PROJECT_ID", "demo-refundradar");
  const auth = await import("./lib/auth");
  expect(auth.firebaseAuth).toBeNull(); expect(auth.authConfigurationError).toContain("configuration");
});
it("rejects unknown authentication modes instead of opening the workspace", async () => {
  vi.stubEnv("VITE_AUTH_MODE", "unknown");
  const auth = await import("./lib/auth");
  expect(auth.firebaseAuth).toBeNull(); expect(auth.authConfigurationError).not.toBe("");
});
it("preserves the unauthenticated native local workflow explicitly", async () => {
  vi.stubEnv("VITE_AUTH_MODE", "local");
  const auth = await import("./lib/auth");
  expect(auth.firebaseAuth).toBeNull(); expect(auth.authConfigurationError).toBe("");
});
