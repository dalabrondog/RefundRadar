import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, loadEnv } from "vite";
if (process.env.VERCEL) {
  const config = { ...loadEnv("production", process.cwd(), "VITE_"), ...process.env };
  if (config.VITE_AUTH_MODE !== "firebase" || !config.VITE_API_BASE_URL?.startsWith("https://")) throw new Error("Vercel requires Firebase authentication and an explicit HTTPS backend URL.");
  if (!config.VITE_FIREBASE_PROJECT_ID || config.VITE_FIREBASE_PROJECT_ID.startsWith("demo-") || !config.VITE_FIREBASE_API_KEY || !config.VITE_FIREBASE_AUTH_DOMAIN) throw new Error("Vercel requires the Firebase public web configuration.");
}
export default defineConfig({
  cacheDir: process.env.VITE_AUTH_MODE === "emulator" ? "node_modules/.vite-auth" : "node_modules/.vite",
  plugins: [react(), tailwindcss()],
  // Keep hooks and the renderer on the same React instance after dependency updates.
  resolve: { dedupe: ["react", "react-dom"] },
  optimizeDeps: {
    include: [
      "react",
      "react-dom",
      "react-dom/client",
      "react/jsx-runtime",
      "react/jsx-dev-runtime",
      "react-router-dom",
      "lucide-react",
    ],
  },
  server: { host: "localhost", port: 5173, strictPort: true },
});
