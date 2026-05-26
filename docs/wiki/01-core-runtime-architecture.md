# 核心运行时架构

## 1. 系统架构总览

### 入口与模块依赖图

```
cli.ts (入口)
  ├── inject.ts   → setup()
  ├── update.ts   → update()
  └── doctor.ts   → doctor()

inject.ts
  └── hooks-json.ts → generateHooksJson()

update.ts
  └── hooks-json.ts → generateHooksJson()
```

**设计模式**：

- **命令模式 (Command Pattern)**：每个 CLI 子命令对应一个独立模块，通过 commander.js 注册 action handler
- **工厂模式 (Factory Pattern)**：`generateHooksJson()` 作为配置工厂，生成标准化的 hooks 配置对象
- **资产复制管线 (Asset Pipeline)**：setup/update 共享"从源目录复制到目标 `.trae/`"的核心逻辑，但覆写语义不同
- **关注点分离**：CLI 路由 (`cli.ts`) 与业务逻辑 (`inject/update/doctor`) 完全解耦

**外部依赖**：

| 依赖 | 用途 |
|------|------|
| `commander ^12.1.0` | CLI 参数解析、子命令路由 |
| `fs-extra ^11.2.0` | 文件系统操作（copy/pathExists/writeJson/readdir） |

**运行时要求**：Node.js >= 18，Python3（hooks 执行层）

---

## 2. CLI 命令模型

### 命令注册

`omt` CLI 通过 `commander.js` 注册三个子命令：

| 命令 | 描述 | 选项 | 默认值 |
|------|------|------|--------|
| `omt setup` | 初始化 `.trae/` 编排层 | `-d, --dir <path>`, `--force` | dir=`.`, force=`false` |
| `omt update` | 增量更新 hooks/agents/commands | `-d, --dir <path>` | dir=`.` |
| `omt doctor` | 健康检查诊断 | `-d, --dir <path>` | dir=`.` |

### 执行流

```
用户输入 → commander 解析 → async action handler → 模块函数(targetDir, opts)
```

所有命令共享 `-d/--dir` 选项，支持对任意目录执行操作（默认当前目录）。

---

## 3. 资产注入管线

### setup() 流程 (`inject.ts`)

```
1. 解析目标目录 → path.resolve(targetDir)
2. 幂等检查 → .trae/hooks.json 存在且无 --force → 中止
3. 定位源资产 → import.meta.url 向上一级（npm 包根目录）
4. 遍历 ASSETS 数组 → 逐个复制到 .trae/
5. 生成 hooks.json → generateHooksJson() → writeJson
6. 复制 TRAE.md 模板 → 仅在目标不存在时复制（不覆写）
```

**ASSETS 常量**：

```typescript
const ASSETS = ["hooks", "agents", "commands", "skills", "templates"] as const;
```

**目标结构**：

```
<project>/
└── .trae/
    ├── hooks.json          ← 生成的配置
    ├── TRAE.md             ← 模板（仅首次）
    ├── hooks/              ← Python hook 脚本
    │   ├── omt_core.py
    │   ├── session_start.py
    │   ├── keyword_detector.py
    │   ├── pre_tool_enforcer.py
    │   ├── inject_context.py
    │   └── agent_gate.py
    ├── agents/             ← Agent 定义（.md）
    │   ├── architect.md
    │   ├── executor.md
    │   ├── planner.md
    │   └── ... (17 个 agent)
    ├── commands/           ← 命令定义（.md）
    │   ├── autopilot.md
    │   ├── ask.md
    │   └── ... (30+ 命令)
    ├── skills/             ← 技能定义
    │   ├── AGENTS.md
    │   ├── autopilot/SKILL.md
    │   └── ...
    └── templates/          ← 模板文件
```

### 覆写语义

| 操作 | setup (无 --force) | setup --force | update |
|------|-------------------|---------------|--------|
| 已存在 .trae/ | **中止**（不做任何事） | 继续执行 | 继续执行 |
| hooks/ | 不覆写 | 覆写 | **始终覆写** |
| agents/ | 不覆写 | 覆写 | **始终覆写** |
| commands/ | 不覆写 | 覆写 | **始终覆写** |
| skills/ | 不覆写 | 覆写 | 不更新 |
| templates/ | 不覆写 | 覆写 | 不更新 |
| hooks.json | 生成 | 重新生成 | **重新生成** |
| TRAE.md | 仅目标不存在时复制 | 仅目标不存在时复制 | 不更新 |

**关键设计决策**：

- `update` 只更新 hooks/agents/commands 三个核心运行时目录 + hooks.json，**不触碰** skills/templates（用户可能已自定义）
- `setup` 的幂等性由 `hooks.json` 存在性检查保障
- TRAE.md 采用"不存在才复制"策略，保护用户自定义内容

### 源资产定位

```typescript
const srcRoot = path.resolve(new URL("..", import.meta.url).pathname);
```

利用 ESM 的 `import.meta.url` 定位当前模块所在目录，向上一级到达包根目录。这确保无论 `omt` 是全局安装还是 npx 执行，都能正确找到资产文件。

---

## 4. 配置生成机制

### HooksConfig 接口

```typescript
export interface HooksConfig {
  version: number;
  hooks: Record<string, Array<{
    matcher?: string;
    loop_limit?: number;
    hooks: Array<{
      type: string;
      command: string;
      timeout: number;
    }>;
  }>>;
}
```

**Schema 结构**：

```
HooksConfig
├── version: number (当前固定为 1)
└── hooks: Record<LifecycleEvent, RuleArray>
    └── Rule
        ├── matcher?: string (glob 模式，"*" 匹配所有)
        ├── loop_limit?: number (循环限制)
        └── hooks: Array<HookEntry>
            ├── type: "command"
            ├── command: string (shell 命令)
            └── timeout: number (秒)
```

### 生命周期事件类型

| 事件 | 触发时机 | 已注册 Hook | 超时 |
|------|---------|------------|------|
| `SessionStart` | 会话启动 | `session_start.py` (matcher: `*`) | 5s |
| `UserPromptSubmit` | 用户提交 prompt | `keyword_detector.py` (matcher: `*`) | 5s |
| `PreToolUse` | 工具调用前 | `pre_tool_enforcer.py` (matcher: `*`) | 3s |
| `PreToolUse` | Agent 工具调用前 | `inject_context.py` (matcher: `Agent`) | 30s |
| `Stop` | Agent 停止 | `agent_gate.py` (loop_limit: 3) | 30s |

### Hook 执行模型

- **matcher 机制**：`"*"` 匹配所有工具，具名 matcher（如 `"Agent"`）仅匹配特定工具
- **loop_limit**：限制 Stop 事件的最大循环次数（防止无限循环）
- **timeout 分级**：轻量检测 3-5s，重型注入/判断 30s
- **执行方式**：所有 hook 统一通过 `python3 .trae/hooks/<script>.py` 调用

### Hook 职责分工

| Hook 脚本 | 职责 |
|-----------|------|
| `session_start.py` | 会话初始化（注入上下文、加载配置） |
| `keyword_detector.py` | 关键词检测（技能/模式触发） |
| `pre_tool_enforcer.py` | 工具使用前置校验/策略强制 |
| `inject_context.py` | Agent 调用前注入额外上下文 |
| `agent_gate.py` | 循环终止门控（验证完成条件） |

---

## 5. 错误处理策略

整体采用**静默失败 + 用户提示**策略：

- `setup`：幂等检查失败 → 打印提示，return（不抛异常）
- `update`：前置条件检查 → 打印提示，return
- `doctor`：所有检查收集到数组 → 统一格式化输出 [OK]/[FAIL]
- `fs.pathExists` 检查资产存在性 → 不存在则跳过（静默）
- Python 检查使用 try/catch → 捕获后返回 boolean

**设计哲学**：CLI 工具面向开发者，错误信息简洁直接，不抛异常不崩溃，始终给出可操作的修复建议（"Run `omt setup` to fix"）。

---

## 6. 扩展性设计

### 添加新 Hook

1. 在 `hooks/` 目录添加 Python 脚本
2. 在 `hooks-json.ts` 的 `generateHooksJson()` 中注册到对应生命周期事件

### 添加新 Agent/Command/Skill

1. 在对应目录添加 `.md` 定义文件
2. 无需修改 TypeScript 代码（纯文件级扩展）

### 添加新生命周期事件

1. 在 `generateHooksJson()` 返回值中添加新的事件 key
2. 对应添加 Python hook 脚本

**限制**：hooks.json 为纯生成式（无合并逻辑），每次 update 都会完全重新生成，不保留用户在 hooks.json 中的手动修改。
