import { initializeApp } from "firebase/app";
import { connectAuthEmulator, getAuth, browserSessionPersistence, setPersistence } from "firebase/auth";

export const authMode = import.meta.env.VITE_AUTH_MODE || "local";
export let authConfigurationError = "";
function initializeAuthentication() {
  try {
    if (!["local", "emulator", "firebase"].includes(authMode)) throw new Error();
    if (authMode === "local") return null;
    const projectId = import.meta.env.VITE_FIREBASE_PROJECT_ID || "demo-refundradar";
    if (authMode === "emulator" && (!["localhost", "127.0.0.1"].includes(window.location.hostname) || projectId !== "demo-refundradar")) throw new Error();
    if (authMode === "firebase" && (projectId.startsWith("demo-") || !import.meta.env.VITE_FIREBASE_API_KEY || !import.meta.env.VITE_FIREBASE_AUTH_DOMAIN)) throw new Error();
    const auth = getAuth(initializeApp({ projectId, apiKey: import.meta.env.VITE_FIREBASE_API_KEY || "demo-auth-emulator-key", authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || "localhost" }));
    if (authMode === "emulator") {
      const url = import.meta.env.VITE_FIREBASE_AUTH_EMULATOR_URL || "http://127.0.0.1:9099";
      const parsed = new URL(url);
      if (parsed.protocol !== "http:" || parsed.hostname !== "127.0.0.1" || parsed.pathname !== "/" || parsed.username || parsed.password || parsed.search || parsed.hash) throw new Error();
      connectAuthEmulator(auth, url, { disableWarnings: true });
    }
    return auth;
  } catch {
    authConfigurationError = "Sign-in configuration is incomplete. Check the public Firebase settings and restart the frontend.";
    return null;
  }
}
export const firebaseAuth = initializeAuthentication();
export const persistenceReady = firebaseAuth ? setPersistence(firebaseAuth, browserSessionPersistence) : Promise.resolve();
export class SessionExpiredError extends Error {}
export async function authorizationHeaders(): Promise<Record<string, string>> {
  if (!firebaseAuth?.currentUser) return {};
  try {
    return { Authorization: `Bearer ${await firebaseAuth.currentUser.getIdToken()}` };
  } catch (error) {
    if (["auth/user-token-expired", "auth/invalid-user-token", "auth/user-disabled"].includes((error as {code?: string})?.code || "")) {
      window.dispatchEvent(new Event("refundradar-session-expired"));
      throw new SessionExpiredError("Your session expired. Sign in again.");
    }
    throw error;
  }
}
