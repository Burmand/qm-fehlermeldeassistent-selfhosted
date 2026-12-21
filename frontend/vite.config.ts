import { defineConfig } from "vite";

// In development, forward /api to FastAPI the same way nginx does in Docker
export default defineConfig({
  server: {
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
