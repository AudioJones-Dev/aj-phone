import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const distDir = path.join(rootDir, "dist");
fs.mkdirSync(distDir, { recursive: true });

// Resolve esbuild via workspace vite (already installed in pnpm store)
const reqDesktop = createRequire(path.join(rootDir, "..", "desktop", "package.json"));
const viteEntry = reqDesktop.resolve("vite");
const reqVite = createRequire(viteEntry);
const esbuild = reqVite("esbuild");

await Promise.all([
  esbuild.build({
    entryPoints: [path.join(rootDir, "src", "service_worker.ts")],
    bundle: true,
    format: "esm",
    platform: "browser",
    target: ["chrome120", "edge120"],
    outfile: path.join(distDir, "background.js"),
  }),
  esbuild.build({
    entryPoints: [path.join(rootDir, "src", "content.ts")],
    bundle: true,
    format: "iife",
    platform: "browser",
    target: ["chrome120", "edge120"],
    outfile: path.join(distDir, "content.js"),
  }),
]);

const srcManifest = JSON.parse(fs.readFileSync(path.join(rootDir, "manifest.json"), "utf8"));
const distManifest = {
  ...srcManifest,
  background: {
    service_worker: "background.js",
    type: "module",
  },
  content_scripts: [
    {
      matches: [
        "https://chatgpt.com/*",
        "https://chat.openai.com/*",
        "https://claude.ai/*",
        "https://gemini.google.com/*",
      ],
      js: ["content.js"],
      run_at: "document_idle",
    },
  ],
};
fs.writeFileSync(path.join(distDir, "manifest.json"), JSON.stringify(distManifest, null, 2) + "\n");
console.log("Bundled MV3 extension to", distDir);
