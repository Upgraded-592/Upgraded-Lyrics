// Builds ../upgraded-lyrics-aligner.js from Composer's auto-align code (AGPL-3.0,
// https://github.com/better-lyrics/composer). See build.ps1.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const here = import.meta.dirname;
const composer = resolve(process.env.COMPOSER_DIR);
const src = resolve(composer, "src");
const ort = JSON.parse(readFileSync(resolve(composer, "node_modules/onnxruntime-web/package.json"), "utf8"));

// An extension is a single file, so the worker is built into it.
const inlineWorker = {
  name: "inline-worker",
  enforce: "pre",
  transform(code) {
    const made = 'new Worker(new URL("./worker.ts", import.meta.url), { type: "module" })';
    if (!code.includes(made)) return null;
    return `import InlineWorker from "./worker.ts?worker&inline";\n${code.replace(made, "new InlineWorker()")}`;
  },
};

export default {
  root: composer,
  configFile: false,
  envFile: false,
  publicDir: false,
  plugins: [inlineWorker],
  define: {
    __ORT_VERSION__: JSON.stringify(ort.version),
  },
  resolve: {
    alias: [
      // Composer's app parts that the aligner doesn't need here: settings, toasts, its model list.
      { find: "sonner", replacement: resolve(here, "stubs.ts") },
      { find: "@/utils/split-character", replacement: resolve(here, "stubs.ts") },
      { find: "@/audio/separation/shared-separation-worker", replacement: resolve(here, "stubs.ts") },
      { find: "@/audio/alignment/hubertfa/model-registry", replacement: resolve(here, "models.ts") },
      { find: "@", replacement: src },
    ],
    conditions: ["onnxruntime-web-use-extern-wasm", "import", "module", "browser", "default"],
  },
  worker: { format: "es", rollupOptions: { output: { inlineDynamicImports: true } } },
  build: {
    outDir: resolve(here, ".."),
    emptyOutDir: false,
    target: "chrome120",
    lib: { entry: resolve(here, "index.ts"), formats: ["es"], fileName: () => "upgraded-lyrics-aligner.js" },
    rollupOptions: { output: { inlineDynamicImports: true } },
  },
};
