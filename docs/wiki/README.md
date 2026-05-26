# oh-my-trae 架构全景 Wiki

> 从后端视角深入剖析 oh-my-trae 的模型设计与功能架构

---

## 目录

- [概述](#概述)
- [一、核心运行时架构](#一核心运行时架构)
  - [1.1 系统架构总览](#11-系统架构总览)
  - [1.2 CLI 命令模型](#12-cli-命令模型)
  - [1.3 资产注入管线](#13-资产注入管线)
  - [1.4 配置生成机制](#14-配置生成机制)
  - [1.5 错误处理与扩展性](#15-错误处理与扩展性)
- [二、Hook 系统与事件模型](#二hook-系统与事件模型)
  - [2.1 Hook 生命周期模型](#21-hook-生命周期模型)
  - [2.2 omt_core.py 基础层](#22-omt_corepy-基础层)
  - [2.3 关键词到技能路由](#23-关键词到技能路由)
  - [2.4 安全执行层](#24-安全执行层)
  - [2.5 Harness 工作流管线](#25-harness-工作流管线)
- [三、Agent 定义与多智能体模型](#三agent-定义与多智能体模型)
  - [3.1 设计哲学与分类体系](#31-设计哲学与分类体系)
  - [3.2 分析类 Agents](#32-分析类-agents)
  - [3.3 执行类 Agents](#33-执行类-agents)
  - [3.4 评审类 Agents](#34-评审类-agents)
  - [3.5 支撑类 Agents](#35-支撑类-agents)
  - [3.6 Agent 间协作模式](#36-agent-间协作模式)
- [四、Skills 系统与命令模型](#四skills-系统与命令模型)
  - [4.1 Skill 架构设计](#41-skill-架构设计)
  - [4.2 自主执行类 Skills](#42-自主执行类-skills)
  - [4.3 多智能体编排类 Skills](#43-多智能体编排类-skills)
  - [4.4 分析研究类 Skills](#44-分析研究类-skills)
  - [4.5 开发工作流类 Skills](#45-开发工作流类-skills)
  - [4.6 知识管理类 Skills](#46-知识管理类-skills)
  - [4.7 命令接口设计](#47-命令接口设计)
- [五、状态管理与持久化模型](#五状态管理与持久化模型)
  - [5.1 目录架构](#51-目录架构)
  - [5.2 会话生命周期](#52-会话生命周期)
  - [5.3 Harness 工作流状态机](#53-harness-工作流状态机)
  - [5.4 项目记忆与笔记本](#54-项目记忆与笔记本)
  - [5.5 配置模板系统](#55-配置模板系统)
- [六、系统全景图](#六系统全景图)
  - [6.1 请求处理全链路](#61-请求处理全链路)
  - [6.2 模块交互矩阵](#62-模块交互矩阵)
  - [6.3 核心设计模式](#63-核心设计模式)
  - [6.4 技术决策记录](#64-技术决策记录)

---

## 概述

**oh-my-trae** 是面向 Trae IDE 的多智能体编排层（Multi-Agent Orchestration Layer），将 AI Coding Agent 从单一对话模式提升为可组合、可路由、可验证的工程化系统。

### 核心数据

| 维度 | 数据 |
|------|------|
| 语言栈 | TypeScript (CLI) + Python (Hooks Runtime) |
| CLI 工具 | `omt` (setup/update/doctor) |
| Hook 事件 | 4 种 (SessionStart, UserPromptSubmit, PreToolUse, Stop) |
| Agent 角色 | 20 个 (4 大类) |
| Skills | 39 个 (7 大类) |
| Commands | 27 个 (Skill 的薄代理层) |
| 状态目录 | 3 层 (.trae/ → .omt/ → .harness/) |

### 架构分层

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 5: Skills (39)                                       │
│  自主循环 │ 多智能体编排 │ 分析研究 │ 开发工作流 │ 知识管理    │
├─────────────────────────────────────────────────────────────┤
│  Layer 4: Commands (27)                                     │
│  Skill 的薄代理层，延迟加载 SKILL.md                          │
├─────────────────────────────────────────────────────────────┤
│  Layer 3: Agents (20)                                       │
│  分析类 │ 执行类 │ 评审类 │ 支撑类                            │
├─────────────────────────────────────────────────────────────┤
│  Layer 2: Hook Runtime (Python)                             │
│  omt_core │ session_start │ keyword_detector │              │
│  pre_tool_enforcer │ inject_context │ agent_gate            │
├─────────────────────────────────────────────────────────────┤
│  Layer 1: CLI Runtime (TypeScript)                          │
│  cli.ts │ inject.ts │ update.ts │ doctor.ts │ hooks-json.ts │
├─────────────────────────────────────────────────────────────┤
│  Layer 0: Filesystem State                                  │
│  .trae/ (注入运行时) │ .omt/ (持久状态) │ .harness/ (工作流)  │
└─────────────────────────────────────────────────────────────┘
```

---

## 一、核心运行时架构

> 详细报告: [01-core-runtime-architecture.md](01-core-runtime-architecture.md)

### 1.1 系统架构总览

```
cli.ts (入口, commander.js)
  ├── inject.ts   → setup()      # 初始化 .trae/
  ├── update.ts   → update()     # 增量更新
  └── doctor.ts   → doctor()     # 健康检查

inject.ts / update.ts
  └── hooks-json.ts → generateHooksJson()  # 配置工厂
```

**设计模式**:
- **命令模式**: 每个 CLI 子命令对应独立模块
- **工厂模式**: `generateHooksJson()` 生成标准化配置
- **资产管线模式**: setup/update 共享复制逻辑，覆写语义不同

**外部依赖仅 2 个**: `commander ^12.1.0` (CLI路由) + `fs-extra ^11.2.0` (文件操作)

### 1.2 CLI 命令模型

| 命令 | 功能 | 关键参数 |
|------|------|----------|
| `omt setup` | 初始化项目 .trae/ 目录 | `-d <path>`, `--force` |
| `omt update` | 增量更新 hooks/agents/commands | `-d <path>` |
| `omt doctor` | 检查安装健康度 | `-d <path>` |

**执行流（setup）**:
1. 解析目标目录 → 检查 `.trae/hooks.json` 是否已存在
2. 通过 `import.meta.url` 定位 npm 包源目录
3. 遍历 5 种资产类型 (hooks/agents/commands/skills/templates) → `fs.copy()`
4. 调用 `generateHooksJson()` → 写入 `.trae/hooks.json`
5. 复制 `templates/TRAE.md` → `.trae/TRAE.md`

### 1.3 资产注入管线

| 资产类型 | setup 行为 | update 行为 | 可用户定制 |
|----------|-----------|-------------|-----------|
| hooks/ | 复制 | 覆写 | 否 |
| agents/ | 复制 | 覆写 | 否 |
| commands/ | 复制 | 覆写 | 否 |
| skills/ | 复制 | **保留** | 是 |
| templates/ | 复制 | **保留** | 是 |
| hooks.json | 生成 | 重新生成 | 否 |
| TRAE.md | 复制(仅不存在时) | **保留** | 是 |

**关键设计**: update 时 skills/templates/TRAE.md 不被覆盖，因为它们是用户可定制的。

### 1.4 配置生成机制

`HooksConfig` 接口:
```typescript
interface HooksConfig {
  version: number;
  hooks: Record<string, Array<{
    matcher?: string;       // 事件匹配器 ("*" 或具体工具名)
    loop_limit?: number;    // Stop 事件循环限制
    hooks: Array<{
      type: string;         // "command"
      command: string;      // "python3 .trae/hooks/<script>.py"
      timeout: number;      // 超时秒数 (3-30s)
    }>
  }>>;
}
```

4 种生命周期事件注册:

| 事件 | 触发时机 | Hook 脚本 | 超时 |
|------|----------|-----------|------|
| SessionStart | 会话启动 | session_start.py | 5s |
| UserPromptSubmit | 用户输入提交 | keyword_detector.py | 5s |
| PreToolUse(*) | 任何工具调用前 | pre_tool_enforcer.py | 3s |
| PreToolUse(Agent) | Agent 工具调用前 | inject_context.py | 30s |
| Stop | Agent 停止时 | agent_gate.py | 30s |

### 1.5 错误处理与扩展性

**错误策略**: 静默失败 + 用户友好消息，不抛异常。`pathExists` 检查在操作前执行，失败时打印 `[omt]` 前缀提示。

**扩展点**:
- 添加新 Hook: 在 `generateHooksJson()` 中增加事件配置 + 编写对应 Python 脚本
- 添加新 Agent/Skill: 在对应目录放入 `.md` 文件即可
- 添加新生命周期事件: 修改 HooksConfig 注册

---

## 二、Hook 系统与事件模型

> 详细报告: [02-hook-system-event-model.md](02-hook-system-event-model.md)

### 2.1 Hook 生命周期模型

```
IDE 事件 → hooks.json 路由 → Python 脚本 (stdin JSON) → stdout JSON 决策
```

**事件流水线**:

| 事件 | 时序 | 用途 | 可决策 |
|------|------|------|--------|
| SessionStart | 会话首消息前 | 注入系统上下文 | allow + context |
| UserPromptSubmit | 用户输入后 | 关键词路由 | allow + context |
| PreToolUse | 工具执行前 | 安全/上下文注入 | allow/block |
| Stop | 子任务结束时 | 工作流门控 | allow/block |

**Payload 协议** (stdin → hook):
```json
// SessionStart
{"cwd": "/path/to/project"}

// UserPromptSubmit
{"user_input": "autopilot 做个登录页", "cwd": "..."}

// PreToolUse
{"tool_name": "Agent", "tool_input": {...}, "cwd": "..."}

// Stop
{"loop_count": 1, "loop_limit": 3, "cwd": "..."}
```

### 2.2 omt_core.py 基础层

10 个零外部依赖工具函数:

| 函数 | 用途 |
|------|------|
| `find_repo_root(cwd)` | 向上查找含 `.trae/` 的目录 |
| `get_trae_dir(root)` | 返回 `.trae/` 路径 |
| `get_payload()` | 从 stdin 解析 JSON |
| `output(decision)` | 输出决策 JSON 到 stdout |
| `allow(reason?)` | 构造 allow 决策 |
| `block(reason)` | 构造 block 决策 |
| `allow_with_context(ctx, reason)` | allow + 注入 markdown 上下文 |
| `read_json(path)` | 安全 JSON 读取 |
| `write_json(path, data)` | 原子 JSON 写入 |
| `utc_now()` | UTC 时间戳 |

**决策协议** (hook → stdout):
```json
// 放行
{"hookSpecificOutput": {"decision": "allow", "reason": "..."}}

// 放行 + 注入上下文
{"hookSpecificOutput": {"decision": "allow", "reason": "...", "context": "..."}}

// 阻止
{"hookSpecificOutput": {"decision": "block", "reason": "..."}}
```

### 2.3 关键词到技能路由

`keyword_detector.py` 维护 18 个触发词 → 14 个 Skill 的映射:

| 触发词 | 目标 Skill |
|--------|-----------|
| autopilot / auto pilot / full auto | autopilot |
| ultrawork / ulw | ultrawork |
| ralph | ralph |
| ralplan | ralplan |
| ultraqa / tdd | ultraqa |
| deep interview | deep-interview |
| deepsearch | deepsearch |
| ultrathink | ultrathink |
| deslop / anti-slop | ai-slop-cleaner |
| deep-analyze | sciomc |
| ccg | ccg |
| cancelomt / stopomt | cancel |

**匹配策略**: `\b` 词边界正则，大小写不敏感，输入文本 `.lower().strip()` 后逐项扫描。

**激活流程**:
1. 提取 `user_input` → 正则匹配 → 确定 skill 名
2. 查找 `.trae/skills/{skill}/SKILL.md` 文件
3. 读取全文 → 通过 `allow_with_context()` 注入到会话
4. 标记 `[SKILL ACTIVATED: {skill}]`

### 2.4 安全执行层

`pre_tool_enforcer.py` — 当前仅一条规则:

```python
if tool_name == "Agent":
    if "[1m]" in model.lower():
        block("Sub-agents cannot use [1M] context window suffix.")
```

**设计哲学**: 最小干预，3s 超时，快速 allow 为默认路径。

### 2.5 Harness 工作流管线

三阶段状态机:

```
┌──────────┐     ┌──────────┐     ┌──────────────────┐
│ implement │ ──→ │  check   │ ──→ │ stability-check  │
│ (phase=1) │     │ (phase=2)│     │   (phase=3)      │
└──────────┘     └──────────┘     └──────────────────┘
     ↑                ↑                    ↑
 inject_context   inject_context      inject_context
 (entry gate)     (entry gate)        (entry gate)
     ↓                ↓                    ↓
 agent_gate       agent_gate           agent_gate
 (exit gate)      (exit gate)          (exit gate)
```

**入口 (inject_context.py)**:
- 识别 subagent_type ∈ {implement, check, stability-check}
- 读取 `.harness/{task}/context/{phase}.md` 注入上下文
- 设置 `task.json.current_phase_active = true`

**出口 (agent_gate.py)**:
- 验证阶段交付物（implement: 非空报告; check: 全部测试通过; stability: 无 blocking items）
- 通过 → `current_phase_active = false`, allow
- 失败 + 未达 loop_limit → block（要求继续修复）
- 失败 + 达到 loop_limit → force allow（报告失败退回主会话）

---

## 三、Agent 定义与多智能体模型

> 详细报告: [03-agent-definitions-multi-agent-model.md](03-agent-definitions-multi-agent-model.md)

### 3.1 设计哲学与分类体系

**三层模型路由**:
| 模型层 | 适用场景 | 代表 Agent |
|--------|----------|-----------|
| Opus | 架构/安全/深度分析 | architect, security-reviewer, critic |
| Sonnet | 标准执行/审查 | executor, code-reviewer, designer |
| Haiku | 快速查找/轻量任务 | git-master, writer |

**读写权限分离** (8 只读 / 12 读写):
- **只读 Agent**: analyst, architect, critic, scientist, explore, explorer, tracer, security-reviewer
- **读写 Agent**: executor, designer, debugger, test-engineer, qa-tester, code-reviewer, code-simplifier, verifier, git-master, document-specialist, writer, planner

### 3.2 分析类 Agents

| Agent | 角色 | 核心能力 |
|-------|------|----------|
| Analyst | 需求分析师 | 需求澄清、歧义检测、优先级评估 |
| Architect | 架构师 | 系统设计、技术选型、架构评审 (只读) |
| Critic | 评审门禁 | 多视角评估、风险识别、方案比较 |
| Scientist | 数据科学家 | 假设检验、实验设计、数据分析 |
| Explore/Explorer | 代码探索 | 文件搜索、符号查找、依赖追踪 |
| Tracer | 因果追踪 | 竞争假设、证据收集、根因分析 |

### 3.3 执行类 Agents

| Agent | 角色 | 核心能力 |
|-------|------|----------|
| Executor | 执行器 | 按规格实现代码、遵循现有模式 |
| Designer | UI 设计师 | 前端实现、视觉设计、响应式布局 |
| Debugger | 调试器 | 根因分析、回归隔离、栈追踪解析 |
| Test Engineer | 测试工程师 | 测试策略、E2E 覆盖、TDD 流程 |
| QA Tester | QA 测试员 | 交互式 CLI 测试、tmux 会话管理 |

### 3.4 评审类 Agents

| Agent | 角色 | 核心能力 |
|-------|------|----------|
| Code Reviewer | 代码审查 | 严重性分级、逻辑缺陷检测、SOLID 检查 |
| Code Simplifier | 代码简化 | 去冗余、提可读性、保持功能不变 |
| Security Reviewer | 安全审查 | OWASP Top 10、secrets 检测、不安全模式 |
| Verifier | 验证官 | 证据驱动完成度检查、测试充分性 |

### 3.5 支撑类 Agents

| Agent | 角色 | 核心能力 |
|-------|------|----------|
| Git Master | Git 专家 | 原子提交、rebase、风格检测 |
| Document Specialist | 文档专家 | 外部文档搜索、参考资料整理 |
| Writer | 技术文档 | README/API 文档/注释编写 |
| Planner | 规划师 | 战略规划、访谈工作流 |

### 3.6 Agent 间协作模式

**模式 A: 规划-执行-验证 (Plan-Execute-Verify)**
```
Planner → Executor → Verifier
   ↑                    │
   └── 失败回滚 ────────┘
```

**模式 B: 调试链路 (Debug Chain)**
```
Tracer (竞争假设) → Debugger (修复) → Test Engineer (验证)
```

**模式 C: 并行研究 (Parallel Research)**
```
Lead → [Document Specialist ×5] → Scientist (综合)
```

**模式 D: 审查流水线 (Review Pipeline)**
```
Code Reviewer → Security Reviewer → Code Simplifier → Verifier
```

**权限升级防护**: Worker Preamble Protocol 防止递归委派；3 次失败自动升级到更高模型层。

---

## 四、Skills 系统与命令模型

> 详细报告: [04-skills-system-command-model.md](04-skills-system-command-model.md)

### 4.1 Skill 架构设计

**SKILL.md 格式**:
```yaml
---
name: skill-name
description: One-line description
level: 5          # 1-7 能力等级
triggers:
  - keyword1
  - keyword2
model: sonnet     # 推荐模型层
pipeline:
  - phase: plan
    agent: planner
  - phase: execute
    agent: executor
---

# Skill Name

[Markdown 指令体 — 工作流定义、约束、输出格式]
```

**加载优先级**: 内置 > 用户全局 > 项目本地

**调用方式**:
1. 显式调用: `/skill-name` 或 Skill 工具
2. 关键词自动激活: keyword_detector.py 注入
3. Command 代理: `commands/*.md` 延迟加载

### 4.2 自主执行类 Skills

层次化组合关系: `autopilot > ralph > ultrawork > ultraqa`

| Skill | 核心模式 | 终止条件 |
|-------|----------|----------|
| Autopilot | 端到端流水线 (plan→implement→verify) | 验证通过 |
| Ralph | PRD 驱动持久化循环 + reviewer 验证 | reviewer 通过 |
| Ultrawork | 并行执行引擎 (多 agent 分发) | 全部任务完成 |
| UltraQA | 质量门循环 (test→fix→retest) | 零失败 |
| Self-Improve | 进化式代码改进 (锦标赛选择) | 迭代预算耗尽 |

### 4.3 多智能体编排类 Skills

| Skill | 编排模式 | Agent 组合 |
|-------|----------|-----------|
| Team | N-Agent 共享任务列表 | Claude Code 原生 team |
| CCG | 三模型编排 | Claude + Codex + Gemini via CLI |
| Ralplan | 共识规划 | Planner + Architect + Critic 循环 |
| Sciomc | 并行科学家 | N × Scientist (AUTO 模式) |
| OMC-Teams | CLI 工作运行时 | tmux pane 中的 claude/codex/gemini |

### 4.4 分析研究类 Skills

| Skill | 方法论 | 输出 |
|-------|--------|------|
| Deep-Interview | 苏格拉底式问答 + 数学模糊度评分 | 精确需求规格 |
| Deep-Dive | 两阶段 (trace → deep-interview) | 因果分析 + 需求结晶 |
| Autoresearch | 有状态改进循环 + 评估器 | 迭代优化结果 |
| Trace | 竞争假设 + 证据层次 | 根因报告 |
| External-Context | 并行文档专家 Agent | 聚合外部参考 |

### 4.5 开发工作流类 Skills

| Skill | 用途 | 关键机制 |
|-------|------|----------|
| Verify | 变更验证 | 运行应用 + 观察行为 |
| Release | 发布助手 | 分析 repo release rules → 引导 |
| Deepinit | 层级化 AGENTS.md | 递归目录分析 → 文档生成 |
| AI-Slop-Cleaner | 清理 AI 生成代码 | 回归安全、删除优先 |
| Cancel | 终止活跃模式 | 清除 .omt/state/ |

### 4.6 知识管理类 Skills

| Skill | 数据模型 | 持久化 |
|-------|----------|--------|
| Wiki | Markdown 知识库 (wiki_add/query/ingest) | docs/wiki/ |
| Learner | 从会话提取可复用技能 | skills/ 目录 |
| Skillify | 工作流 → 技能草稿 | SKILL.md 文件 |
| Remember | 项目知识整理 | project-memory / notepad |
| Writer-Memory | 作家记忆系统 (角色/场景/关系) | 专用数据结构 |

### 4.7 命令接口设计

**Command .md 格式**:
```markdown
# OMC <command-name>

## Dispatch
Read `.trae/skills/<skill-name>/SKILL.md` and follow instructions.
```

**设计决策**: Command 是 Skill 的薄代理 — 延迟加载 SKILL.md 以节省 context window，不在会话启动时加载全部 skill 内容。

27 个 Command 覆盖全部核心工作流。

---

## 五、状态管理与持久化模型

> 详细报告: [05-state-management-persistence.md](05-state-management-persistence.md)

### 5.1 目录架构

三层分离的关注点:

**Agent 加载路径**（优先级从高到低）:
- 用户级：`~/.trae-cn/agents/xxx.md`
- 项目级：`$PROJECT_FOLDER/.trae/agents/xxx.md`

**Hook 配置路径**:
- 目前仅支持项目级：`$PROJECT_FOLDER/.trae/hooks.json`（全局 hook 配置规划中）

```
项目根目录/
├── .trae/                  # Layer A: 注入运行时（只读，omt 管理）
│   ├── hooks.json          # 事件路由配置（仅项目级）
│   ├── hooks/              # Python hook 脚本
│   ├── agents/             # Agent 定义 (.md)（也可放 ~/.trae-cn/agents/）
│   ├── commands/           # Command 代理 (.md)
│   ├── skills/             # Skill 定义 (*/SKILL.md)
│   ├── templates/          # 模板资产
│   └── TRAE.md             # 主配置模板
│
├── .omt/                   # Layer B: 持久化项目状态
│   ├── state/              # 按模式存储 JSON (autopilot/ralph/...)
│   ├── sessions/           # 会话元数据
│   ├── notepad.md          # 优先级/工作/手动三段笔记
│   ├── project-memory.json # 结构化项目记忆
│   ├── plans/              # 执行计划
│   ├── research/           # 研究产出
│   └── wiki/               # Wiki 知识库
│
└── .harness/               # Layer C: 工作流状态机（短期）
    ├── .current-task        # 当前活跃任务 slug
    └── {task-slug}/
        ├── task.json        # 阶段状态 + 元数据
        └── context/         # 按阶段的 subagent 上下文
            ├── implement.md
            ├── check.md
            └── stability-check.md
```

### 5.2 会话生命周期

```
IDE 启动会话
  → SessionStart 事件触发
    → session_start.py 执行
      → find_repo_root(cwd) 定位项目
        → 读取 .trae/TRAE.md 全文
          → allow_with_context() 注入为系统上下文
```

会话状态跟踪: `.omt/sessions/{session-id}.json` + `.omt/state/sessions/{session-id}/`

### 5.3 Harness 工作流状态机

**task.json Schema**:
```json
{
  "slug": "feat-login",
  "description": "实现登录页面",
  "created_at": "2026-05-26T09:00:00Z",
  "current_phase": 1,
  "current_phase_active": true,
  "current_phase_started_at": "2026-05-26T09:01:00Z",
  "loop_count": 0
}
```

**阶段转换规则**:

| 阶段 | phase 值 | 入口验证 | 出口验证 |
|------|----------|----------|----------|
| implement | 1 | 无 | 非空执行报告 |
| check | 2 | implement 通过 | 全部测试用例通过 |
| stability-check | 3 | check 通过 | stability-gate.json 无 blocking |

**loop_limit 安全阀**: 默认 3 次。超限后 force-allow 退回主会话报告失败。

### 5.4 项目记忆与笔记本

**project-memory.json**: 结构化分区 (techStack, build, conventions, structure, notes, directives)

**notepad.md**: 三段式
| 段 | 语义 | TTL |
|----|------|-----|
| Priority | 每次会话启动必加载 (<500 chars) | 永久 |
| Working | 时间戳条目 | 7 天自动清理 |
| Manual | 用户手动写入 | 永久 |

### 5.5 配置模板系统

`templates/TRAE.md` → 被 `omt setup` 复制到 `.trae/TRAE.md` → 被 `session_start.py` 在每次会话启动时注入为系统上下文。

用户可编辑 `.trae/TRAE.md` 自定义行为（update 不会覆盖）。内容包含:
- Agent 目录与触发词
- 工具列表与路径
- 执行协议
- Hook 行为说明
- 命令快速参考

---

## 六、系统全景图

### 6.1 请求处理全链路

```
用户输入 "autopilot 做个登录页"
  │
  ├─→ [UserPromptSubmit] keyword_detector.py
  │     └─→ 匹配 "autopilot" → 加载 skills/autopilot/SKILL.md
  │         └─→ allow_with_context(SKILL.md 内容)
  │
  ├─→ IDE 解析 SKILL.md 指令 → 开始 autopilot 工作流
  │     └─→ 创建 .omt/state/autopilot.json (active=true)
  │
  ├─→ [PreToolUse(Agent)] 派生 Planner subagent
  │     ├─→ pre_tool_enforcer.py: 检查 model 合规 → allow
  │     └─→ inject_context.py: 注入阶段上下文 → allow_with_context
  │
  ├─→ Planner 产出计划 → Executor 执行
  │     └─→ [PreToolUse] 每个工具调用经过安全检查
  │
  ├─→ [Stop] 阶段完成
  │     └─→ agent_gate.py: 验证交付物
  │         ├─→ 通过: allow, 进入下一阶段
  │         └─→ 失败: block, 要求修复 (或达 loop_limit 强制退出)
  │
  └─→ 全部阶段通过 → cancel 模式 → 清除 state
```

### 6.2 模块交互矩阵

```
              CLI    Hooks    Agents    Skills    State
CLI            -    生成配置     -         -      写入.trae/
Hooks          -       -     注入上下文  触发激活  读写状态
Agents         -    被管控      协作       被调度    -
Skills         -    被激活    调度agent     组合      读写
State        被写入  被读写      -        被读写      -
```

### 6.3 核心设计模式

| 模式 | 应用位置 | 目的 |
|------|----------|------|
| 事件驱动架构 | Hook 系统 | 解耦 IDE 与业务逻辑 |
| 状态机 | .harness/ 工作流 | 确保阶段严格递进 |
| 最小权限原则 | Agent 读写分离 | 防止能力升级 |
| 延迟加载 | Command → SKILL.md | 节省 context window |
| 文件系统即数据库 | .omt/ + .harness/ | 零依赖状态管理 |
| 工厂模式 | generateHooksJson() | 标准化配置生成 |
| 管道模式 | 资产注入 (5 种) | 可预测的初始化流程 |
| 安全阀 | loop_limit | 防止无限循环 |

### 6.4 技术决策记录

| 决策 | 理由 |
|------|------|
| TypeScript CLI + Python Hooks | CLI 需要 npm 生态 (commander/fs-extra); Hooks 需要轻量快速启动 (Python 脚本 < 3s) |
| 文件系统状态 (非 DB) | 零依赖、可 git 跟踪、人类可读、跨工具兼容 |
| Hook 通过 stdin/stdout JSON 通信 | 进程隔离、无共享内存、超时可控、崩溃不影响主进程 |
| Skills 不被 update 覆盖 | 用户可定制内容，update 应保守 |
| 20 个 Agent 而非更少 | 专精优于通用 — 每个角色有明确约束，防止能力蔓延 |
| loop_limit=3 作为默认 | 平衡自主修复能力与无限循环风险 |
| Command 作为 Skill 的薄代理 | 节省 context window — 39 个 SKILL.md 全量加载会消耗大量 token |

---

## 附录: 文件索引

| 路径 | 类型 | 描述 |
|------|------|------|
| src/cli.ts | TypeScript | CLI 入口 |
| src/inject.ts | TypeScript | 资产注入 (setup) |
| src/update.ts | TypeScript | 增量更新 |
| src/doctor.ts | TypeScript | 健康检查 |
| src/hooks-json.ts | TypeScript | 配置工厂 |
| hooks/omt_core.py | Python | Hook 基础库 |
| hooks/session_start.py | Python | 会话启动 hook |
| hooks/keyword_detector.py | Python | 关键词路由 hook |
| hooks/pre_tool_enforcer.py | Python | 安全强制 hook |
| hooks/inject_context.py | Python | 上下文注入 hook |
| hooks/agent_gate.py | Python | 阶段门控 hook |
| agents/*.md (×20) | Markdown | Agent 角色定义 |
| skills/*/SKILL.md (×39) | Markdown | Skill 工作流定义 |
| commands/*.md (×27) | Markdown | Command 代理层 |
| templates/TRAE.md | Markdown | 主配置模板 |

---

*Generated by Research Team (5 groups) — 2026-05-26*
