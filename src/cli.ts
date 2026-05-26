#!/usr/bin/env node
import { Command } from "commander";
import { setup } from "./inject.js";
import { doctor } from "./doctor.js";
import { update } from "./update.js";

const program = new Command();

program
  .name("omt")
  .description("oh-my-trae: Multi-agent orchestration for Trae IDE")
  .version("0.1.0");

program
  .command("setup")
  .description("Initialize .trae/ orchestration in a project")
  .option("-d, --dir <path>", "Target project directory", ".")
  .option("--force", "Overwrite existing hooks/agents", false)
  .action(async (opts) => {
    await setup(opts.dir, { force: opts.force });
  });

program
  .command("update")
  .description("Update .trae/ hooks and agents to latest version")
  .option("-d, --dir <path>", "Target project directory", ".")
  .action(async (opts) => {
    await update(opts.dir);
  });

program
  .command("doctor")
  .description("Check oh-my-trae installation health")
  .option("-d, --dir <path>", "Target project directory", ".")
  .action(async (opts) => {
    await doctor(opts.dir);
  });

program.parse();
