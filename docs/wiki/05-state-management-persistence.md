# 状态管理与持久化模型

## 1. 目录架构

oh-my-trae 的状态通过三个目录层级实现关注点分离：

### 1.1 源码仓库（oh-my-trae 项目自身）

```
oh-my-trae/
├── hooks/          # Python hooks（6个）: session_start.py, inject_context.py, agent_gate.py, keyword_detector.py, pre_tool_enforcer.py, omt_core.py
├── agents/         # 20个 agent 定义（.md）: explore, planner, architect, executor, verifier...
├── skills/         # 40+ skill 目录，每个含 SKILL.md
├── commands/       # 27个 command 定义（.md）
├── templates/      # TRAE.md 模板（安装时注入目标项目）
└── scripts/        # 安装/升级脚本
```

### 1.2 .trae/ 目录 — 运行时注入层

`.trae/` 是安装到目标项目中的运行时目录，通过 `omc-setup` skill 创建。结构：

```
<target-project>/.trae/
├── TRAE.md         # 从 templates/TRAE.md 生成，session_start.py 读取并注入
├── hooks.json      # Hook 注册配置
├── hooks/          # Hook 脚本副本
├── agents/         # Agent prompt 文件
├── skills/         # Skill 定义
├── commands/       # Command 定义
└── context/        # 子代理上下文文件（<agent-type>.md）
```

**生命周期**：由 `/omt setup` 创建，跟随项目 `.gitignore`。`session_start.py` 在每次会话启动时读取 `.trae/TRAE.md` 注入系统上下文。

### 1.3 .omt/ 目录 — 项目级持久状态

`.omt/` 存储项目的运行时状态、记忆和计划：

```
<project>/.omt/
├── state/              # 模式状态（JSON per mode）
│   ├── setup-state.json
│   ├── autopilot.json
│   ├── ralph.json
│   ├── ultrawork.json
│   └── sessions/       # 会话级状态
├── notepad.md          # 工作记忆（带时间戳条目，7天自动过期）
├── project-memory.json # 项目记忆（持久，不过期）
├── plans/              # 计划文件
├── research/           # 研究产出
├── wiki/               # 项目知识库
└── logs/               # 执行日志
```

### 1.4 .harness/ 目录 — 工作流状态机

`.harness/` 是结构化任务执行的运行时目录：

```
<project>/.harness/
├── .current-task       # 纯文本，当前活跃任务的 slug
└── <task-slug>/        # 每个任务一个目录
    ├── task.json       # 任务状态（phase、进度）
    ├── testcases.json  # 测试用例状态数组
    ├── context/        # 子代理上下文
    │   ├── implement.md
    │   ├── check.md
    │   └── stability-check.md
    └── report/         # 阶段报告
        ├── implement-report.md
        ├── stability-report.md
        └── stability-gate.json
```

---

## 2. 会话生命周期

### 2.1 会话启动（session_start.py）

`session_start.py` 是 SessionStart hook，执行流程：

1. 从 payload 获取 `cwd`
2. 调用 `find_repo_root(cwd)` 向上查找 `.git` 或 `.trae` 目录
3. 定位 `.trae/TRAE.md`
4. 读取全文内容
5. 通过 `allow_with_context(content, "injected TRAE.md")` 注入为系统上下文

```python
def main() -> None:
    payload = get_payload()
    cwd = str(payload.get("cwd") or Path.cwd())
    root = find_repo_root(cwd)
    trae_dir = get_trae_dir(root)  # root / ".trae"
    trae_md = trae_dir / "TRAE.md"
    context = trae_md.read_text(encoding="utf-8", errors="replace").strip()
    output(allow_with_context(context, "injected TRAE.md"))
```

### 2.2 会话状态跟踪

会话状态存储在 `.omt/state/sessions/{sessionId}/`。状态文件由 OMC 的 `state_write` / `state_read` MCP 工具管理，支持的 mode 包括：autopilot, autoresearch, team, ralph, ultrawork, ultraqa, deep-interview, self-improve, ralplan, omc-teams, skill-active。

---

## 3. Harness 工作流状态机

### 3.1 task.json Schema

```json
{
  "current_phase": 1,           // 1=implement, 2=check, 3=stability-check
  "current_phase_active": true, // 当前阶段是否有活跃子代理
  "current_phase_started_at": "2026-05-26T10:00:00+00:00"  // ISO timestamp
}
```

### 3.2 阶段推进状态机

```
implement (phase=1) → check (phase=2) → stability-check (phase=3)
```

**进入阶段**（`inject_context.py` — PreToolUse[Agent] hook）：
- 检测子代理类型（从 `subagent_type`/`type`/`name` 字段或 prompt 内容匹配）
- 仅处理 `{"implement", "check", "stability-check"}` 三种代理
- 更新 `task.json`：设置 `current_phase`、`current_phase_active=true`、记录时间戳
- 从 `context/<agent-type>.md` 读取上下文注入子代理

**退出阶段**（`agent_gate.py` — Stop hook）：
- 子代理尝试结束时触发
- 根据 `current_phase` 路由到对应验证函数

### 3.3 阶段门控验证

| 阶段 | 验证函数 | 通过条件 |
|------|-----------|----------|
| implement | `check_implement()` | `report/implement-report.md` 存在且非空 |
| check | `check_testcases()` | `testcases.json` 中所有条目 `status == "passed"` |
| stability-check | `check_stability()` | `report/stability-report.md` 非空 + `stability-gate.json` 中 `blocking.total == 0` |

### 3.4 loop_limit 安全阀

每个阶段有迭代次数限制（默认 `DEFAULT_LOOP_LIMIT = 3`）：

- `iteration = loop_count + 1`（从 payload 的 `loop_count` 字段读取）
- 验证失败 + 未超限 → **block**，子代理必须继续修复
- 验证失败 + 已达上限 → **allow**，放行并返回主会话报告失败
- 验证通过 → **allow**，设置 `current_phase_active = false`

```python
if not ok:
    if iteration >= loop_limit:
        set_phase_active(task_dir, False)
        return _allow(f"{reason}\n已达到 loop_limit={loop_limit}，返回主会话。")
    return _block(f"{reason}\n请继续修复后再次尝试结束。")
```

---

## 4. 项目记忆与笔记本模型

### 4.1 project-memory.json

存储路径：`.omt/project-memory.json`

由 OMC MCP 工具 `project_memory_read` / `project_memory_write` / `project_memory_add_note` / `project_memory_add_directive` 管理。支持的 section：

- `techStack` — 技术栈信息
- `build` — 构建配置
- `conventions` — 编码规范
- `structure` — 项目结构
- `notes` — 按 category 分类的笔记（build, test, deploy, env, architecture）
- `directives` — 用户指令（priority: high/normal）

**持久性**：永久保存，不自动过期。需要手动更新或删除。

### 4.2 notepad.md

存储路径：`.omt/notepad.md`

三个 section：

1. **Priority Context**（顶部）— 始终加载，建议 <500 字符，通过 `notepad_write_priority` 替换式写入
2. **Working Memory**（中部）— 带时间戳条目，7天自动过期，通过 `notepad_write_working` 追加
3. **Manual**（底部）— 永不自动清理，通过 `notepad_write_manual` 追加

过期机制：`notepad_prune(daysOld: 7)` 清理 Working Memory 中超龄条目。

---

## 5. 配置模板系统

### 5.1 TRAE.md 模板

源文件：`templates/TRAE.md`（当前为空文件，实际内容由 `omc-setup` Phase 1 从 `docs/CLAUDE.md` 或在线源下载生成）。

生成后的 TRAE.md 包含完整的 OMT 运行时配置：

```xml
<operating_principles>...</operating_principles>
<model_routing>...</model_routing>
<agent_catalog>...</agent_catalog>
<skills>...</skills>
<tools>...</tools>
<execution_protocol>...</execution_protocol>
<hooks>...</hooks>
<state_paths>...</state_paths>
<commands>...</commands>
```

### 5.2 注入机制

```
templates/TRAE.md → [omc-setup] → .trae/TRAE.md → [session_start.py] → 系统上下文
```

- **安装时**：`omc-setup` Phase 1 将配置写入目标位置（local: `.claude/CLAUDE.md`，global: `~/.claude/CLAUDE.md`，或 `.trae/TRAE.md`）
- **运行时**：`session_start.py` 每次会话启动时读取 `.trae/TRAE.md` 并通过 hook 的 `additionalContext` 字段注入

### 5.3 定制点

1. **Agent 上下文**：`.trae/context/<agent>.md` 文件可为每个子代理定制注入内容
2. **Skill 文件**：`.trae/skills/<name>/SKILL.md` 被 `keyword_detector.py` 读取并注入
3. **Hook 行为**：`pre_tool_enforcer.py` 可阻止特定工具调用模式（如禁止子代理使用 1M 上下文窗口）

---

## 6. 核心工具函数（omt_core.py）

为所有 hook 提供共享基础设施：

| 函数 | 用途 |
|------|------|
| `find_repo_root(start)` | 从 cwd 向上查找 `.git` 或 `.trae` |
| `get_trae_dir(root)` | 返回 `root / ".trae"` |
| `read_json(path)` | 安全读取 JSON，失败返回 None |
| `write_json(path, data)` | 写入 JSON（自动创建父目录，2空格缩进） |
| `utc_now()` | 返回 UTC 时间戳 |
| `allow(reason)` / `block(reason)` | Hook 决策输出 |
| `allow_with_context(context, reason)` | 允许并注入额外上下文 |
| `get_payload()` | 从 stdin 读取 JSON payload |
| `get_cwd(payload)` | 提取工作目录 |

---

## 7. 子系统协调模型

各目录通过文件系统作为共享状态总线协调：

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│ session_start│────▶│ .trae/TRAE.md│     │ .omt/state/     │
│   (hook)    │     │  (只读)       │     │  (读写)          │
└─────────────┘     └──────────────┘     └─────────────────┘
                                                  ▲
┌──────────────┐     ┌──────────────────┐         │
│inject_context│────▶│.harness/task.json │─────────┘
│   (hook)    │     │  (读写)           │
└──────────────┘     └──────────────────┘
        │                     ▲
        ▼                     │
┌──────────────┐     ┌───────┴──────────┐
│ agent_gate   │────▶│.harness/report/   │
│   (hook)    │     │.harness/testcases │
└──────────────┘     └──────────────────┘
```

**协调规则**：
- `.trae/` 只读（运行时不修改，仅安装时写入）
- `.harness/` 读写（workflow 执行期间持续更新）
- `.omt/` 读写（跨会话持久状态）
- Hook 之间不直接通信，通过文件系统的 task.json 状态字段间接协调
- `current_phase_active` 是核心协调标志：`inject_context.py` 设为 true，`agent_gate.py` 设为 false
