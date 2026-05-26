export interface HooksConfig {
  version: number;
  hooks: Record<string, Array<{ matcher?: string; loop_limit?: number; hooks: Array<{ type: string; command: string; timeout: number }> }>>;
}

export function generateHooksJson(): HooksConfig {
  return {
    version: 1,
    hooks: {
      SessionStart: [
        {
          matcher: "*",
          hooks: [
            { type: "command", command: "python3 .trae/hooks/session_start.py", timeout: 5 },
          ],
        },
      ],
      UserPromptSubmit: [
        {
          matcher: "*",
          hooks: [
            { type: "command", command: "python3 .trae/hooks/keyword_detector.py", timeout: 5 },
          ],
        },
      ],
      PreToolUse: [
        {
          matcher: "*",
          hooks: [
            { type: "command", command: "python3 .trae/hooks/pre_tool_enforcer.py", timeout: 3 },
          ],
        },
        {
          matcher: "Agent",
          hooks: [
            { type: "command", command: "python3 .trae/hooks/inject_context.py", timeout: 30 },
          ],
        },
      ],
      Stop: [
        {
          loop_limit: 3,
          hooks: [
            { type: "command", command: "python3 .trae/hooks/agent_gate.py", timeout: 30 },
          ],
        },
      ],
    },
  };
}
