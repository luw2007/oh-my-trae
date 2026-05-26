# Skills 系统与命令模型

## 1. Skill 架构设计

### 1.1 SKILL.md 格式规范

每个 skill 是一个独立目录，包含 `SKILL.md` 文件作为定义。采用 YAML frontmatter + Markdown body 的结构：

```markdown
---
name: skill-name                    # 唯一标识符（kebab-case）
description: Brief description      # 一行描述，用于列表展示
argument-hint: "<args format>"      # 参数格式提示（可选）
triggers:                           # 关键词触发列表（可选）
  - "keyword1"
  - "keyword2"
aliases: [alt-name]                 # 别名（可选）
agent: executor                     # 指定使用的 agent（可选）
model: sonnet                       # 模型覆盖（可选）
pipeline: [skill-a, skill-b]        # 多 skill 流水线（可选）
next-skill: follow-up-skill         # 显式交接目标（可选）
next-skill-args: --direct           # 交接参数（可选）
handoff: .omt/specs/output.md       # 交接产物路径（可选）
handoff-policy: approval-required   # 交接策略（可选）
level: 4                            # 技能等级 1-7（可选）
user-invocable: false               # 是否用户可直接调用（可选）
role: config-writer                 # 功能角色标注（可选）
scope: ~/.claude/**                 # 写入范围标注（可选）
---
```

### 1.2 Skill 等级系统（Level 1-7）

| Level | 含义 | 典型 Skill |
|-------|------|-----------|
| 2 | 简单工具/配置 | verify, cancel, hud, setup, skill, visual-verdict |
| 3 | 中等复杂度工作流 | ultraqa, deep-interview, release, ai-slop-cleaner, ultragoal |
| 4 | 高复杂度编排 | autopilot, ralph, ultrawork, team, ralplan, sciomt, self-improve, autoresearch, external-context, deep-dive |
| 7 | 自进化能力 | learner, skillify, writer-memory |

### 1.3 加载机制

Skills 存在三个作用域，按优先级：
1. **Built-in skills** — 插件 `skills/` 目录（只读，随 oh-my-trae 发布）
2. **User skills** — `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/omt-learned/`（用户级学习型技能）
3. **Project skills** — `.omt/skills/`（项目级自定义技能）

加载流程：扫描各目录 → 解析 YAML frontmatter → 注册到技能注册表 → 根据 triggers 建立关键词映射。

### 1.4 关键词触发路由

自动激活表：

| Skill | 触发关键词 |
|-------|-----------|
| autopilot | "autopilot", "build me", "I want a" |
| ultrawork | "ulw", "ultrawork" |
| ralph | "ralph", "don't stop until" |
| deep-interview | "deep interview", "interview me", "ouroboros", "don't assume" |
| cancel | "stop", "cancel", "abort" |
| deep-dive | "deep dive", "deep-dive", "trace and interview", "investigate deeply" |

关键词检测由 hook 系统的 `keyword-detector` 钩子实现，匹配后通过 `[MAGIC KEYWORD: ...]` 标签注入 system-reminder，触发对应 skill 加载。

### 1.5 调用方式

```bash
# 显式调用（斜杠命令）
/oh-my-trae:skill-name arg1 arg2

# 通过 Skill 工具调用
Skill("oh-my-trae:skill-name")

# 关键词自动检测激活
"autopilot build me a REST API"  # 自动触发 autopilot skill
```

### 1.6 Skill 生命周期

1. **创建** — 新建 `skill-name/SKILL.md`，定义 frontmatter + workflow
2. **注册** — 从 frontmatter 自动检测，无需手动注册
3. **激活** — 通过斜杠命令、Skill 工具、或关键词触发
4. **执行** — 按 SKILL.md 中的 Steps/Workflow 执行
5. **状态管理** — 通过 `.omt/state/sessions/{sessionId}/` 持久化
6. **退出** — 通过 cancel skill 或自然完成退出

---

## 2. 自主执行类 Skills

### 2.1 Autopilot — 全自主端到端流水线

**定位**：从想法到可运行代码的全自主流水线，包含 5 个 Phase。

**执行流程**：
- Phase 0: 需求扩展（analyst + architect 协作）
- Phase 1: 技术规划（architect 设计方案）
- Phase 2: 并行实现（ultrawork 调度多 executor）
- Phase 3: 集成验证（ultraqa 循环测试修复）
- Phase 4: 多视角审查（architect + security-reviewer + code-reviewer 并行审批）
- Phase 5: 清理（删除所有状态文件，调用 cancel）

**组合关系**：autopilot > ralph > ultrawork > ultraqa（层层嵌套）

**适用场景**：完整项目从 0 到 1，多阶段复杂工程。

**终止条件**：Phase 4 所有审查者 APPROVE，或达到最大迭代。

### 2.2 Ralph — PRD 驱动的持久化循环

**定位**：保证任务完成的持久化循环，直到所有用户故事验证通过才停止。

**核心机制**：
- 自动生成 `prd.json`（用户故事 + 验收标准）
- 逐个 story 迭代执行，直到 `passes: true`
- 通过 `progress.txt` 跨迭代追踪进度和教训
- 完成前必须通过 reviewer 验证（默认 architect，可选 `--critic=codex`）
- 支持 `--no-deslop` 跳过清理 pass

**状态持久化**：
- `.omt/state/sessions/{sessionId}/prd.json`（PRD 状态）
- `.omt/state/sessions/{sessionId}/progress.txt`（进度日志）

**与 Ultrawork 的关系**：Ralph 在 ultrawork 之上添加了持久化、自动重试、结构化故事追踪和强制验证。

### 2.3 Ultrawork — 并行执行引擎

**定位**：组件级并行执行引擎，不是独立持久化模式。

**核心特性**：
- 意图锚定（先确认实现/调查/评估/研究）
- 并行上下文收集（直接工具 + exploration/docs agents）
- 依赖感知任务图（Parallel Execution Waves + Dependency Matrix）
- 模型分级路由：
  - LOW tier (Haiku): 简单查找/定义
  - MEDIUM tier (Sonnet): 标准实现
  - HIGH tier (Opus): 复杂分析/重构

**执行策略**：
```
Task(subagent_type="oh-my-trae:executor", model="haiku", prompt="...")
Task(subagent_type="oh-my-trae:executor", model="sonnet", prompt="...")
Task(subagent_type="oh-my-trae:executor", model="opus", prompt="...")
```

**设计哲学**：可组合组件，ralph 和 autopilot 在其上叠加持久化和验证层。

### 2.4 UltraQA — 质量门循环

**定位**：自主 QA 循环，反复运行直到质量目标达成。

**循环模式**：`qa-tester → architect verification → fix → repeat`（最多 5 次）

**支持的目标类型**：
| 调用方式 | 目标类型 | 检查内容 |
|---------|---------|---------|
| `--tests` | 测试 | 所有测试套件通过 |
| `--build` | 构建 | 构建退出码为 0 |
| `--lint` | Lint | 无 lint 错误 |
| `--typecheck` | 类型检查 | 无 TypeScript 错误 |
| `--custom "pattern"` | 自定义 | 输出中匹配自定义模式 |
| `--interactive` | 交互式 | 通过 qa-tester agent 测试 CLI/服务 |

**层级关系**：UltraQA 是 Ralph/Team 下的验证/修复子循环，不是竞争的会话循环。

### 2.5 Self-Improve — 进化式代码改进引擎

**定位**：自主进化代码改进，使用锦标赛选择机制。

**执行策略**：完全自主，一旦通过 gate check 就持续运行直到停止条件。

**状态结构**：
```
<self-improve-root>/
├── config/          # 用户配置（settings.json, goal.md, harness.md）
├── state/           # 运行时状态（iteration_state, research_briefs/）
├── plans/           # 当前轮计划
└── tracking/        # 可视化数据（raw_data.json, progress.png）
```

**安全边界**：
- 信任边界：循环只执行基准命令，不安装包/修改系统配置
- 封印文件：validate.sh 防止循环修改评估代码本身

---

## 3. 多智能体编排类 Skills

### 3.1 Team — N 协调 Agent 共享任务列表

**定位**：使用 Claude Code 原生 teams 功能，N 个协调 agent 并行执行。

**调用方式**：
```
/oh-my-trae:team N:agent-type "task description"
/oh-my-trae:team ralph "task description"  # 包裹在 Ralph 持久化循环中
```

**架构**：分阶段流水线（Staged Pipeline）
- `team-plan`: 任务分解
- `team-exec`: 并行执行（支持 executor, debugger, designer, codex, gemini 等 agent 类型）
- `team-verify`: 验证
- `team-fix`: 修复

**冲突策略**：使用确定性冲突策略 `refuse`、`adopt_existing`、`artifact_only`。

**与 Ralph 的组合**：`ralph` 修饰符将整个 team pipeline 包裹在 Ralph 持久化循环中（失败重试 + architect 验证）。

### 3.2 CCG — Claude-Codex-Gemini 三模型编排

**定位**：通过 `/ask` skill 路由到 Codex CLI 和 Gemini CLI，获取并行外部视角后 Claude 综合。

**执行协议**：
1. 分解请求为可寻址问题
2. 通过 Bash 调用 `omt ask codex` + `omt ask gemini`（直接 CLI 路径）
3. Claude 综合两个输出为最终答案

**前置条件**：需安装 `@openai/codex` 和 `@google/gemini-cli`。

**适用场景**：需要多模型视角但不需启动 tmux 团队 worker。

### 3.3 Ralplan — 共识规划入口

**定位**：`/oh-my-trae:plan --consensus` 的简写别名，触发迭代规划直到共识达成。

**执行流程**：
1. **Planner** 创建初始计划 + RALPLAN-DR 摘要
2. **User feedback**（仅 `--interactive` 模式）
3. **Architect** 架构审查（提供最强的 steelman 反论）
4. **Critic** 质量评估（原则-选项一致性、替代方案公平性、风险缓解清晰性）
5. **Re-review loop**（最多 5 次迭代直到 Critic APPROVE）

**RALPLAN-DR 结构化审议**：
- 原则（3-5 条）
- 决策驱动因素（前 3）
- 可行方案（≥2）+ 有界 pros/cons
- 深思模式（`--deliberate`）：添加 pre-mortem（3 场景）+ 扩展测试计划

**规划/执行边界**：Ralplan 是纯规划模块，产出标记为 `pending approval`，执行前不得进行任何变更操作。

### 3.4 Sciomt — 并行科学家 Agent 编排

**定位**：多阶段研究工作流，分解复杂研究目标为并行调查。

**执行阶段**：
1. **Decomposition** — 将研究目标分解为 3-7 个独立阶段/假设
2. **Execution** — 每个阶段并行运行 scientist agent
3. **Verification** — 交叉验证发现，检查一致性
4. **Synthesis** — 聚合结果为综合报告

**子命令**：
```
/oh-my-trae:sciomt <goal>          # 标准研究（带用户检查点）
/oh-my-trae:sciomt AUTO: <goal>    # 全自主直到完成
/oh-my-trae:sciomt status          # 检查当前研究会话
/oh-my-trae:sciomt resume          # 恢复中断的研究
```

### 3.5 OMT-Teams — CLI 团队运行时（tmux）

**定位**：通过 tmux 面板生成 N 个 CLI worker 进程并行执行。

**支持的 Agent 类型**：`claude`、`codex`、`gemini`。

**前置条件**：
- tmux 二进制文件（或 `CMUX_SURFACE_ID` 用于原地分割）
- 对应 CLI 已安装（claude/codex/gemini）

**与 Team skill 的区别**：omt-teams 是基于进程的 CLI-first 运行时（tmux 面板），而 team 使用 Claude Code 原生 teams 功能（内置 subagent）。

---

## 4. 分析研究类 Skills

### 4.1 Deep-Interview — 苏格拉底式深度访谈

**定位**：受 Ouroboros 项目启发的苏格拉底式提问 + 数学模糊度评分，确保执行前达到水晶般清晰的规格。

**核心机制**：
- **每轮一个问题**：针对最弱清晰度维度
- **数学模糊度评分**：每次回答后计算，透明展示
- **阈值门控**：模糊度 ≤ `omt.deepInterview.ambiguityThreshold`（默认 0.2）才允许继续
- **拓扑枚举门**：Round 0 确认顶层组件列表并锁定
- **挑战 Agent**：特定轮次阈值激活以转换视角

**输出流水线**：`deep-interview → omt-plan consensus refinement → pending approval → explicitly approved execution`

**Autoresearch 模式**（`--autoresearch`）：作为 autoresearch skill 的零学习成本设置通道，收集 mission + evaluator 后交接。

### 4.2 Deep-Dive — 两阶段流水线（trace → deep-interview）

**定位**：先调查 WHY（trace），再精确定义 WHAT（deep-interview），通过 3 点注入机制连接。

**阶段**：
- Phase 1-2: 初始化 + 确认 trace lane 假设（1 次用户交互）
- Phase 3: Trace 自主运行（3 个并行因果调查 lane）
- Phase 4: Interview 交互式（逐问提问）
- Phase 5: Execution Bridge 交接

**3 点注入机制**：trace 发现 → 丰富起点 + 系统上下文 + 种子问题 → interview 初始化。

**设计动机**：避免用户手动从 `/trace` 切到 `/deep-interview` 时丢失上下文。

### 4.3 Autoresearch — 有状态的单任务改进循环

**定位**：有界的、评估器驱动的迭代改进，拥有一个 mission，持续迭代直到通过或超时。

**特性**：
- 严格的 evaluator 合约
- Markdown 决策日志
- `--max-runtime` 最大运行时间停止行为
- 支持 `--cron` 周期性重运行
- 支持 `--resume` 恢复中断的运行

**产物目录**：`.omt/autoresearch/`

**前置条件**：通常需要先通过 `/deep-interview --autoresearch` 生成 mission 和 evaluator。

### 4.4 Trace — 竞争假设驱动的证据追踪

**定位**：证据驱动的追踪引擎，在 Claude 内置 team 模式中编排竞争的 tracer 假设。

**核心追踪合约**（必须保持的区分）：
1. Observation — 实际观察到的现象
2. Hypotheses — 竞争性解释
3. Evidence For — 支持每个解释的证据
4. Evidence Against / Gaps — 反驳或缺失的信息
5. Current Best Explanation — 当前最优解释
6. Critical Unknown — 区分顶部解释的缺失事实
7. Discriminating Probe — 最高价值的下一步以消除不确定性

**默认 3 Lane 假设**：
1. 代码路径/实现原因
2. 配置/环境/编排原因
3. 测量/产物/假设不匹配原因

**证据强度层级**：有明确的证据强弱分级体系。

**强伪证/反驳规则**：严格的伪证检验标准。

### 4.5 External-Context — 并行文档专家 Agent

**定位**：调用并行 document-specialist agent 进行外部 web 搜索和文档查询。

**协议**：
1. **Facet Decomposition** — 将查询分解为独立方面
2. **Parallel Agent Invocation** — 并行启动 document-specialist agent
3. **Synthesis Output Format** — 综合格式化输出

```
Task(subagent_type="oh-my-trae:document-specialist", model="sonnet", 
     prompt="Search for: <facet>. Use WebSearch and WebFetch...")
```

---

## 5. 开发工作流类 Skills

### 5.1 Verify — 变更验证

**定位**：将模糊的"应该能工作"声明转化为具体证据。

**验证优先级**：
1. 现有测试 → 2. 类型检查/构建 → 3. 窄范围直接命令检查 → 4. 手动/交互式验证

**核心规则**：无证据不得宣称变更完成；检查失败必须清晰展示。

### 5.2 Release — 通用发布助手

**定位**：分析仓库发布规则，缓存到 `.omt/RELEASE_RULE.md`，然后引导发布。

**执行流程**：
1. Step 0: 加载或构建发布规则（首次运行分析 CI 工作流、版本源、发布触发器、测试门、CHANGELOG 等）
2. Step 1+: 根据规则引导版本号、变更日志、标签等操作

**支持的生态**：npm, PyPI, Cargo, Docker, GitHub Packages 等。

### 5.3 Deepinit — 层级化 AGENTS.md 文档

**定位**：为整个代码库创建层级化的 AGENTS.md AI 可读文档。

**层级标签系统**：
```
/AGENTS.md                          ← Root（无 parent tag）
├── src/AGENTS.md                   ← <!-- Parent: ../AGENTS.md -->
│   ├── src/components/AGENTS.md    ← <!-- Parent: ../AGENTS.md -->
│   └── src/utils/AGENTS.md        ← <!-- Parent: ../AGENTS.md -->
```

**AGENTS.md 模板**：包含 Purpose、Key Files、Subdirectories、Dependencies、For AI Agents 等标准节。

### 5.4 AI-Slop-Cleaner — 回归安全的代码清理

**定位**：清理 AI 生成代码中的臃肿/重复/过度抽象，采用删除优先的工作流。

**模式**：
- 标准模式：清理 + 回归验证
- `--review` 模式：仅审查不修改
- 限定文件列表模式：清理范围限定在指定文件

**Ralph 集成**：作为 Ralph 完成后的有界清理 pass，范围限定为 Ralph session 的变更文件。

### 5.5 Self-Improve — 自主进化引擎

（详见 2.5 节）

---

## 6. 知识管理类 Skills

### 6.1 Wiki — 持久化 Markdown 知识库

**定位**：受 Karpathy LLM Wiki 概念启发，跨会话积累的持久化知识库。

**操作**：
| 操作 | 说明 |
|------|------|
| Ingest | 处理知识为 wiki 页面（可触及多个页面） |
| Query | 按关键词/标签搜索所有页面 |
| Lint | 健康检查（孤儿页面、过期内容、断裂交叉引用） |
| Quick Add | 快速添加单页 |
| List/Read/Delete | 基本 CRUD |
| Log | 操作日志 |

**分类系统**：architecture, decision, pattern, debugging, environment, session-log, reference, convention

**存储**：`docs/wiki/` 目录，支持交叉引用。

### 6.2 Learner / Skillify — 从会话提取技能

**Learner**（已废弃，兼容别名）→ **Skillify**（推荐）

**定位**：将当前会话中发现的可重复工作流转化为可复用的 OMT skill 草案。

**质量门**（提取前必须全部为真）：
- "能在 5 分钟内 Google 到吗？" → 否
- "这是特定于这个代码库的吗？" → 是
- "这需要真正的调试工作才发现的吗？" → 是

**Skillify 工作流**：
1. 识别会话中的可重复模式
2. 提取步骤、触发器、约束
3. 格式化为 SKILL.md 草案
4. 写入 `.omt/skills/` 或 `~/.claude/skills/omt-learned/`

### 6.3 Remember — 项目知识整理

**定位**：审查可复用的项目知识，决定存放位置。

**存储表面**：
- Project memory — 持久化团队/项目知识
- Notepad priority — 短高信号上下文（影响后续 turn）
- Notepad working — 临时活跃会话笔记
- Docs/AGENTS/CLAUDE 文件 — 当真正属于那里时的持久化指令

**规则**：不是所有东西都塞进一个存储；偏好 project memory 存持久知识；不确定的标记为不确定。

### 6.4 Writer-Memory — 作家专用记忆系统

**定位**：面向虚构创作者的跨会话上下文维护。

**追踪维度**：
- Characters（캐릭터）：情感弧线、态度、对话语调、语体等级
- World（세계관）：设定、规则、氛围、约束
- Relationships（관계）：角色动态和随时间的演化
- Scenes（장면）：镜头构成、叙述语调、情感标签
- Themes（테마）：情感主题、作者意图

**持久化**：`.writer-memory/memory.json`（git 友好格式）

**特色命令**：validate（检查对话是否匹配角色语调）、synopsis（生成情感聚焦的概要）

---

## 7. 命令接口设计

### 7.1 Command .md 格式

命令文件位于 `commands/` 目录，是 skill 的轻量级入口点。格式极其精简：

```markdown
---
description: ""
---

# OMT <command-name>

This compatibility command keeps `/oh-my-trae:<command-name>` available 
without loading the full `<command-name>` skill description in every 
Claude Code session.

## Dispatch

1. Read the full bundled skill instructions from the active OMT plugin/install: 
   `skills/<command-name>/SKILL.md`.
2. Follow that SKILL.md exactly, treating the user's arguments as:

\`\`\`text
$ARGUMENTS
\`\`\`

If the file is not directly readable from the current working directory, 
locate it under the active `CLAUDE_PLUGIN_ROOT`/`OMT_PLUGIN_ROOT`, 
package root, or installed OMT plugin directory, then continue.
```

### 7.2 Command 与 Skill 的关系

Commands 是 Skills 的**薄代理层**（thin wrapper），其设计目的：
- **减少上下文消耗**：command .md 只有几行，不需要在每个会话中加载完整 SKILL.md
- **延迟加载**：只有在实际调用时才读取完整 SKILL.md
- **统一入口**：保持 `/oh-my-trae:<name>` 的斜杠命令可用性

### 7.3 命令清单（27 个）

| Command | 对应 Skill | 备注 |
|---------|-----------|------|
| ask.md | ask | 顾问路由 |
| autoresearch.md | autoresearch | 有状态改进循环 |
| ccg.md | ccg | 三模型编排 |
| configure-notifications.md | configure-notifications | 通知配置 |
| debug.md | debug | 会话/仓库诊断 |
| deep-dive.md | deep-dive | 两阶段流水线 |
| deepinit.md | deepinit | AGENTS.md 生成 |
| external-context.md | external-context | 外部文档搜索 |
| hud.md | hud | HUD 配置 |
| learner.md | skillify | 已废弃别名 |
| mcp-setup.md | mcp-setup | MCP 服务器配置 |
| omt-doctor.md | omt-doctor | 安装诊断 |
| omt-setup.md | omt-setup | 安装/刷新 |
| omt-teams.md | omt-teams | tmux CLI 团队 |
| project-session-manager.md | project-session-manager | 工作树管理 |
| psm.md | project-session-manager | PSM 别名 |
| release.md | release | 发布助手 |
| remember.md | remember | 知识整理 |
| sciomt.md | sciomt | 并行研究 |
| self-improve.md | self-improve | 进化引擎 |
| skill.md | skill | 技能管理 |
| skillify.md | skillify | 技能提取 |
| trace.md | trace | 证据追踪 |
| verify.md | verify | 变更验证 |
| visual-verdict.md | visual-verdict | 视觉 QA |
| wiki.md | wiki | 知识库 |
| writer-memory.md | writer-memory | 作家记忆 |

### 7.4 特殊命令模式

1. **别名命令**：`psm.md` 是 `project-session-manager` 的别名（直接 passthrough）
2. **路由命令**：`setup` skill 根据首参数路由到 omt-setup / omt-doctor / mcp-setup
3. **废弃兼容**：`learner.md` 保持向后兼容，实际调用 `skillify`

---

## 8. 架构模式总结

### 8.1 组合层次

```
autopilot
  └── ralph (持久化 + 验证)
       └── ultrawork (并行执行)
            └── ultraqa (质量门循环)
```

### 8.2 状态管理模式

所有执行模式 skill 通过 `.omt/state/` 管理生命周期：
- `state_write(mode="xxx")` 激活
- `state_read(mode="xxx")` 检查状态
- `state_clear(mode="xxx")` 退出
- Hook 系统通过读取 state 决定是否注入持久化提示（"The boulder never stops"）

### 8.3 Skill 流水线（Pipeline）模式

通过 frontmatter 声明多技能流水线：
```yaml
pipeline: [deep-interview, plan]          # 技能链
next-skill: plan                          # 交接目标
next-skill-args: --consensus --direct     # 交接参数
handoff: .omt/specs/deep-dive-{slug}.md   # 交接产物
handoff-policy: approval-required         # 需用户批准才继续
```

### 8.4 Agent 委派模式

Skills 通过 Task 工具委派工作给专门 agent：
```
Task(subagent_type="oh-my-trae:<agent>", model="<tier>", prompt="...")
```

常见 agent 类型：executor, architect, security-reviewer, code-reviewer, qa-tester, document-specialist, explorer

### 8.5 冲突管理

当多个执行模式可能重叠时，使用确定性冲突策略：
- `refuse` — 拒绝启动新模式
- `adopt_existing` — 采纳已有模式
- `artifact_only` — 只记录产物，不启动新循环

### 8.6 Company Context 集成

Skills 可通过 `.claude/omt.jsonc` 或 `~/.config/claude-omt/config.jsonc` 配置的 `companyContext.tool` 获取公司级上下文，作为引用性建议注入规划过程。
