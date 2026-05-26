import path from "node:path";
import fs from "fs-extra";
import { generateHooksJson } from "./hooks-json.js";

export async function update(targetDir: string) {
  const root = path.resolve(targetDir);
  const traeDir = path.join(root, ".trae");

  if (!(await fs.pathExists(path.join(traeDir, "hooks.json")))) {
    console.log("[omt] No .trae/ found. Run `omt setup` first.");
    return;
  }

  const srcRoot = path.resolve(new URL("..", import.meta.url).pathname);

  const hooksSrc = path.join(srcRoot, "hooks");
  const hooksDest = path.join(traeDir, "hooks");
  if (await fs.pathExists(hooksSrc)) {
    await fs.copy(hooksSrc, hooksDest, { overwrite: true });
    console.log("[omt] Updated hooks/");
  }

  const agentsSrc = path.join(srcRoot, "agents");
  const agentsDest = path.join(traeDir, "agents");
  if (await fs.pathExists(agentsSrc)) {
    await fs.copy(agentsSrc, agentsDest, { overwrite: true });
    console.log("[omt] Updated agents/");
  }

  const commandsSrc = path.join(srcRoot, "commands");
  const commandsDest = path.join(traeDir, "commands");
  if (await fs.pathExists(commandsSrc)) {
    await fs.copy(commandsSrc, commandsDest, { overwrite: true });
    console.log("[omt] Updated commands/");
  }

  const hooksJson = generateHooksJson();
  await fs.writeJson(path.join(traeDir, "hooks.json"), hooksJson, { spaces: 2 });
  console.log("[omt] Regenerated hooks.json");

  console.log("[omt] Update complete.");
}
