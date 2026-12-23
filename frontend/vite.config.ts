import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  // Development only: in production nginx does this forwarding.
  const target = loadEnv(mode, ".", "").API_PROXY_TARGET || "http://localhost:8000";
  return {
    plugins: [react(), tailwindcss()],
    server: { proxy: { "/api": target, "/ws": { target, ws: true } } },
  };
});
