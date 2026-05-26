import path from "node:path";
import fs from "fs-extra";

export async function doctor(targetDir: string) {
  const root = path.resolve(targetDir);
  const traeDir = path.join(root, ".trae");
  const checks: Array<{ label: string; ok: boolean; detail: string }> = [];

  const hooksJsonExists = await fs.pathExists(path.join(traeDir, "hooks.json"));
  checks.push({ label: ".trae/hooks.json", ok: hooksJsonExists, detail: hooksJsonExists ? "found" : "missing" });

  const hooksDir = path.join(traeDir, "hooks");
  const hooksDirExists = await fs.pathExists(hooksDir);
  checks.push({ label: ".trae/hooks/", ok: hooksDirExists, detail: hooksDirExists ? "found" : "missing" });

  const coreHook = path.join(hooksDir, "omt_core.py");
  const coreExists = await fs.pathExists(coreHook);
  checks.push({ label: "omt_core.py", ok: coreExists, detail: coreExists ? "found" : "missing — run omt setup" });

  const agentsDir = path.join(traeDir, "agents");
  if (await fs.pathExists(agentsDir)) {
    const agents = (await fs.readdir(agentsDir)).filter((f) => f.endsWith(".md"));
    checks.push({ label: "agents", ok: agents.length > 0, detail: `${agents.length} agent(s)` });
  } else {
    checks.push({ label: "agents", ok: false, detail: "missing" });
  }

  const python = await checkPython();
  checks.push({ label: "python3", ok: python, detail: python ? "available" : "not found in PATH" });

  console.log("\n  oh-my-trae doctor\n");
  for (const c of checks) {
    const icon = c.ok ? "[OK]" : "[FAIL]";
    console.log(`  ${icon} ${c.label}: ${c.detail}`);
  }

  const allOk = checks.every((c) => c.ok);
  console.log(allOk ? "\n  All checks passed.\n" : "\n  Some checks failed. Run `omt setup` to fix.\n");
  return allOk;
}

async function checkPython(): Promise<boolean> {
  try {
    const { execSync } = await import("node:child_process");
    execSync("python3 --version", { stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
}
