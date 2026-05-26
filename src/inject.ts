import path from "node:path";
import fs from "fs-extra";
import { generateHooksJson } from "./hooks-json.js";

// docs/ is source-only documentation, NOT an install artifact — never add it here
const ASSETS = ["hooks", "agents", "commands", "skills", "templates"] as const;

export interface SetupOptions {
  force?: boolean;
}

export async function setup(targetDir: string, opts: SetupOptions = {}) {
  const root = path.resolve(targetDir);
  const traeDir = path.join(root, ".trae");

  if (await fs.pathExists(path.join(traeDir, "hooks.json")) && !opts.force) {
    console.log("[omt] .trae/ already exists. Use --force to overwrite.");
    return;
  }

  const srcRoot = path.resolve(new URL("..", import.meta.url).pathname);

  for (const asset of ASSETS) {
    const src = path.join(srcRoot, asset);
    const dest = path.join(traeDir, asset);
    if (await fs.pathExists(src)) {
      await fs.copy(src, dest, { overwrite: opts.force });
      console.log(`[omt] Copied ${asset}/ → .trae/${asset}/`);
    }
  }

  const hooksJson = generateHooksJson();
  await fs.writeJson(path.join(traeDir, "hooks.json"), hooksJson, { spaces: 2 });
  console.log("[omt] Generated .trae/hooks.json");

  const templateSrc = path.join(srcRoot, "templates", "TRAE.md");
  const templateDest = path.join(traeDir, "TRAE.md");
  if (await fs.pathExists(templateSrc) && !(await fs.pathExists(templateDest))) {
    await fs.copy(templateSrc, templateDest);
    console.log("[omt] Created .trae/TRAE.md");
  }

  console.log("[omt] Setup complete. Trae orchestration is ready.");
}
