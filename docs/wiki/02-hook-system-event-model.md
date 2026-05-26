# Hook 系统与事件模型

oh-my-trae 的 Hook 系统是整个编排层的运行时核心——6 个 Python 脚本在 IDE 生命周期的 4 个事件点执行，负责上下文注入、技能路由、安全执法和工作流阶段门控。

> **配置作用域**：目前仅支持项目级 hooks 配置（`$PROJECT_FOLDER/.trae/hooks.json`），全局 hook 配置规划中。

---

## 1. Hook 生命周期模型

### 1.1 四种事件类型

| 事件 | 触发时机 | Matcher | Timeout | Hook 文件 |
|------|----------|---------|---------|-----------|
| `SessionStart` | 会话启动时 | `*`（全局） | 5s | `session_start.py` |
| `UserPromptSubmit` | 用户提交 prompt 时 | `*`（全局） | 5s | `keyword_detector.py` |
| `PreToolUse` | 工具调用前 | `*`（全局）+ `Agent`（特定） | 3s / 30s | `pre_tool_enforcer.py` + `inject_context.py` |
| `Stop` | 子代理尝试停止时 | 无 matcher（loop_limit: 3） | 30s | `agent_gate.py` |

### 1.2 执行顺序与配置结构

Hook 注册在 `src/hooks-json.ts` 中生成，输出为标准 `hooks.json` 格式：

```typescript
{
  version: 1,
  hooks: {
    "<EventType>": [
      {
        matcher?: string,      // 工具名匹配模式，"*" 表示所有
        loop_limit?: number,   // Stop 事件特有，控制最大重试次数
        hooks: [
          { type: "command", command: "python3 .trae/hooks/<file>.py", timeout: number }
        ]
      }
    ]
  }
}
```

**关键设计决策**：
- `PreToolUse` 注册了两个条目：`matcher: "*"` 的全局安全检查（3s timeout）和 `matcher: "Agent"` 的专用上下文注入（30s timeout，因为需要读取文件）
- `Stop` 事件没有 matcher，但有 `loop_limit: 3`，用于控制子代理的最大重试循环次数
- 所有 hook 通过 stdin 接收 JSON payload，通过 stdout 返回决策 JSON

### 1.3 Payload 输入协议

每个 hook 通过 `sys.stdin` 接收 JSON 格式的 payload：

```python
def get_payload() -> dict[str, Any]:
    return json.load(sys.stdin)  # IDE 注入的事件数据
```

不同事件的 payload 字段：
- **SessionStart**: `{"cwd": "/path/to/project"}`
- **UserPromptSubmit**: `{"user_input": "...", "cwd": "..."}`
- **PreToolUse**: `{"tool_name": "Agent", "tool_input": {...}, "cwd": "..."}`
- **Stop**: `{"loop_count": 0, "loop_limit": 3, "cwd": "..."}`

---

## 2. omt_core.py 基础层

`omt_core.py` 是所有 hook 的共享基础设施，提供 10 个核心函数：

### 2.1 仓库发现

```python
def find_repo_root(start: str) -> Optional[Path]:
```
从给定目录向上遍历，寻找 `.git` 或 `.trae` 目录。这是所有 hook 的第一步——定位项目根目录。

```python
def get_trae_dir(root: Path) -> Path:
    return root / ".trae"
```

### 2.2 决策协议（核心）

hook 系统与 IDE 之间通过三种决策 JSON 通信：

**`allow(reason)`** — 放行，不注入额外上下文：
```json
{
  "hookSpecificOutput": {
    "permissionDecision": "allow",
    "reason": "optional explanation"
  }
}
```

**`allow_with_context(context, reason)`** — 放行并注入上下文到会话：
```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow",
    "additionalContext": "<injected markdown content>",
    "reason": "injected TRAE.md"
  }
}
```

**`block(reason)`** — 阻止操作：
```json
{
  "hookSpecificOutput": {
    "permissionDecision": "block",
    "reason": "Sub-agents cannot use [1M] context window suffix."
  }
}
```

### 2.3 工具函数

| 函数 | 用途 |
|------|------|
| `read_json(path)` | 安全读取 JSON 文件，失败返回 None |
| `write_json(path, data)` | 写入 JSON 并自动创建父目录 |
| `utc_now()` | 获取 timezone-aware UTC 时间 |
| `output(result)` | 将决策 JSON 打印到 stdout |
| `log(message)` | 打印到 stderr（调试用，不影响决策） |
| `get_cwd(payload)` | 从 payload 或 os.getcwd() 获取工作目录 |

### 2.4 设计特点

- **零依赖**：纯标准库，无第三方包
- **防御性编码**：所有 JSON 解析都有异常处理，路径检查先于读取
- **统一接口**：所有 hook 遵循 `get_payload() → 处理 → output(decision)` 管线

---

## 3. 关键词到技能路由

### 3.1 触发映射表（18 个关键词 → 14 个技能）

`keyword_detector.py` 维护一个静态触发表：

| 关键词 | 目标技能 | 说明 |
|--------|----------|------|
| `autopilot` / `auto pilot` / `full auto` | autopilot | 全自动执行模式 |
| `ultrawork` / `ulw` | ultrawork | 并行高吞吐执行 |
| `ralph` | ralph | 循环直到完成模式 |
| `ralplan` | ralplan | 共识规划入口 |
| `ultraqa` / `tdd` | ultraqa | QA 循环 / TDD 模式 |
| `deep interview` | deep-interview | 深度访谈 |
| `deepsearch` | deepsearch | 代码库深度搜索 |
| `ultrathink` | ultrathink | 深度推理 |
| `deslop` / `anti-slop` | ai-slop-cleaner | AI 代码清理 |
| `deep-analyze` | sciomt | 科学分析 |
| `ccg` | ccg | 三模型编排 |
| `cancelomt` / `stopomt` | cancel | 取消执行模式 |

### 3.2 匹配策略

```python
def detect_keyword(text: str) -> str | None:
    lower = text.lower().strip()
    for trigger, skill in TRIGGERS.items():
        if re.search(rf"\b{re.escape(trigger)}\b", lower):
            return skill
    return None
```

**关键设计**：
- 大小写不敏感（`lower()`）
- 使用 `\b` 词边界匹配，避免误触发（如 "autopiloting" 不会匹配 "autopilot" 以外的词）
- `re.escape()` 防止特殊字符注入
- 首次匹配即返回（顺序敏感，但当前不存在冲突）

### 3.3 技能加载与注入流程

```
用户输入 → detect_keyword() → 找到技能名
                            → find_repo_root(cwd)
                            → 加载 .trae/skills/{skill}/SKILL.md
                            → allow_with_context("[SKILL ACTIVATED: {skill}]\n\n{content}")
```

三种输出情况：
1. **技能文件存在**：注入 `[SKILL ACTIVATED: {skill}]` + SKILL.md 全文
2. **技能文件不存在**：注入 `[KEYWORD DETECTED: {skill}] — skill file not found at ...`
3. **无 .trae 目录**：注入 `[KEYWORD DETECTED: {skill}] — no .trae/skills found`

---

## 4. 安全执行层

### 4.1 pre_tool_enforcer.py — 模型路由强制

当前实施一条安全规则：

```python
if tool_name == "Agent":
    model = tool_input.get("model", "")
    if isinstance(model, str) and "[1m]" in model.lower():
        output(block("Sub-agents cannot use [1M] context window suffix. Use tier alias: sonnet, opus, or haiku."))
```

**拦截对象**：任何尝试为子代理指定 `[1M]` 上下文窗口后缀的调用。

**设计意图**：
- 子代理应使用层级别名（haiku/sonnet/opus），不应直接指定上下文窗口大小
- 1M 上下文窗口是昂贵资源，仅主会话可使用
- 其他所有工具调用和配置一律放行（`output(allow())`）

### 4.2 安全模型特点

- **最小干预原则**：只拦截明确有害的模式，默认放行
- **快速执行**：3s timeout，仅做字符串检查，无 I/O 操作
- **可扩展**：函数结构支持添加更多规则（当前仅 1 条）

---

## 5. Harness 工作流管线

### 5.1 概念架构

Harness 是一个三阶段流水线状态机，由 `inject_context.py`（进入阶段）和 `agent_gate.py`（退出阶段）协同管理：

```
┌─────────────┐     ┌─────────────┐     ┌──────────────────┐
│  implement  │ ──→ │    check    │ ──→ │ stability-check  │
│  (phase 1)  │     │  (phase 2)  │     │    (phase 3)     │
└─────────────┘     └─────────────┘     └──────────────────┘
       │                   │                      │
       ▼                   ▼                      ▼
implement-report.md   testcases.json      stability-report.md
                                          stability-gate.json
```

### 5.2 文件系统状态布局

```
.harness/
├── .current-task          # 当前活跃任务的 slug
└── <task-slug>/
    ├── task.json          # 状态机核心文件
    ├── testcases.json     # 测试用例及状态
    ├── context/
    │   ├── implement.md   # implement 阶段注入的上下文
    │   ├── check.md       # check 阶段注入的上下文
    │   └── stability-check.md
    └── report/
        ├── implement-report.md
        ├── stability-report.md
        └── stability-gate.json
```

### 5.3 task.json Schema

```json
{
  "current_phase": 1,                    // 1=implement, 2=check, 3=stability-check
  "current_phase_active": true,          // 当前阶段是否活跃
  "current_phase_started_at": "2026-05-26T10:00:00+00:00"  // ISO 时间戳
}
```

### 5.4 inject_context.py — 阶段入口（PreToolUse[Agent]）

当 Agent 工具被调用时，此 hook 负责：

1. **识别子代理类型**（`extract_subagent_type`）：
   - 优先检查 `tool_input` 中的 `subagent_type`、`type`、`name` 字段
   - 回退到 prompt 内容中匹配 `{"implement", "check", "stability-check"}`
   
2. **更新阶段状态**（`update_current_phase`）：
   - 将 `current_phase` 设为对应数字（1/2/3）
   - 设置 `current_phase_active = true`
   - 记录 `current_phase_started_at` 时间戳

3. **注入阶段上下文**（`build_context`）：
   - 从 `.harness/<task>/context/<agent-type>.md` 读取
   - 通过 `allow_with_context()` 注入到子代理会话

### 5.5 agent_gate.py — 阶段门控（Stop 事件）

当子代理尝试结束时，此 hook 决定是否允许退出：

**路由逻辑** (`route_stop_event`)：
1. 检查是否有活跃任务（`.harness/.current-task`）
2. 检查 `task.json` 是否存在且 `current_phase_active == true`
3. 根据 `current_phase` 路由到对应检查函数

**三个阶段的完成条件**：

| 阶段 | 检查函数 | 完成条件 |
|------|----------|----------|
| implement | `check_implement()` | `report/implement-report.md` 存在且非空 |
| check | `check_testcases()` | `testcases.json` 中所有条目 `status == "passed"` |
| stability-check | `check_stability()` | `report/stability-report.md` 非空 + `stability-gate.json` 中 `blocking.total == 0` |

**loop_limit 机制**：

```python
iteration = int(payload.get("loop_count", 0) or 0) + 1
loop_limit = int(payload.get("loop_limit", DEFAULT_LOOP_LIMIT) or DEFAULT_LOOP_LIMIT)
```

- 默认 `DEFAULT_LOOP_LIMIT = 3`
- 每次 Stop 事件 `loop_count` 递增
- 检查未通过时：
  - `iteration < loop_limit` → `_block(reason)`：阻止退出，要求继续修复
  - `iteration >= loop_limit` → `_allow(reason)`：强制放行，返回主会话报告失败
- 这避免了子代理无限循环

**决策协议差异**：`agent_gate.py` 使用简化的决策格式（与 omt_core 的标准格式不同）：
```json
{"decision": "allow", "reason": "..."}
{"decision": "block", "reason": "..."}
```

### 5.6 状态转换完整流程

```
1. 主会话调度 Agent(type="implement")
   → inject_context.py 触发
   → task.json: {current_phase: 1, current_phase_active: true}
   → 注入 context/implement.md

2. implement 子代理执行工作，写 report/implement-report.md

3. implement 子代理尝试 Stop
   → agent_gate.py 触发
   → check_implement(): 检查 report 是否存在且非空
   → 通过: set_phase_active(false), allow
   → 未通过 & iteration < limit: block, 要求继续
   → 未通过 & iteration >= limit: allow, 返回主会话报告失败

4. 主会话调度 Agent(type="check")
   → 重复 2-3 流程，但检查 testcases.json

5. 主会话调度 Agent(type="stability-check")
   → 重复 2-3 流程，但检查 stability-gate.json
```

---

## 6. 架构总结

### 6.1 设计模式

| 模式 | 体现 |
|------|------|
| **事件驱动** | 4 种生命周期事件，hook 被动响应 |
| **状态机** | task.json 驱动的三阶段流水线 |
| **决策协议** | 统一的 allow/block/allow_with_context JSON 格式 |
| **关注点分离** | 每个 hook 单一职责，omt_core 提供共享基础 |
| **防御性默认** | 无法识别的状态一律 allow，不阻塞正常流程 |
| **渐进增强** | 无 .trae 目录时 graceful fallback |

### 6.2 数据流图

```
┌──────────────┐
│   Trae IDE   │
└──────┬───────┘
       │ stdin (JSON payload)
       ▼
┌──────────────┐     ┌────────────┐
│  Hook Script │ ←── │  omt_core  │ (共享函数库)
└──────┬───────┘     └────────────┘
       │ stdout (JSON decision)
       ▼
┌──────────────┐
│   Trae IDE   │ → 执行 allow/block/inject context
└──────────────┘

文件系统交互:
  .trae/TRAE.md          ← session_start 读取
  .trae/skills/*/SKILL.md ← keyword_detector 读取
  .harness/              ← inject_context + agent_gate 读写
```

### 6.3 扩展点

- **新安全规则**：在 `pre_tool_enforcer.py` 中添加 `if` 分支
- **新触发关键词**：在 `keyword_detector.py` 的 `TRIGGERS` 字典中添加条目
- **新工作流阶段**：扩展 `SUPPORTED_AGENTS` 集合和 `resolve_phase_name` 映射
- **新事件类型**：在 `hooks-json.ts` 中注册新的事件条目
