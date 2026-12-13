import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { viteSingleFile } from "vite-plugin-singlefile";
export default defineConfig({
  plugins: [react(), viteSingleFile()],
  base: "./",
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 100000000, chunkSizeWarningLimit: 4000 },
  test: { environment: "jsdom", setupFiles: ["./src/test-setup.js"], globals: true },
});
