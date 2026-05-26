# Agent Definitions & Multi-Agent Model

## 1. Agent 分类体系与设计哲学

### 1.1 设计哲学

oh-my-trae 的 Agent 系统遵循以下核心原则：

- **职责单一 (Single Responsibility)**: 每个 Agent 只做一件事，且明确声明"不负责什么"
- **能力约束 (Capability Constraints)**: 通过 `disallowedTools` 机制强制只读/只写边界，防止权限升级
- **证据驱动 (Evidence-Driven)**: 所有 Agent 必须用证据支撑结论，禁止 "should work" 式声明
- **失败模式显式化**: 每个 Agent 都有 `Failure_Modes_To_Avoid` 段，将常见反模式固化为负面约束
- **统一模板结构**: 所有 Agent 使用一致的 XML 结构：Role → Why_This_Matters → Success_Criteria → Constraints → Investigation_Protocol → Tool_Usage → Execution_Policy → Output_Format → Failure_Modes_To_Avoid → Final_Checklist

### 1.2 模型路由 (Model Routing)

| 模型 | 定位 | 分配 Agent |
|------|------|-----------|
| **Opus** | 深度分析、架构决策、安全审计 | analyst, architect, planner, critic, security-reviewer |
| **Sonnet** | 标准实现、测试、追踪 | executor, designer, debugger, test-engineer, qa-tester, tracer, verifier, code-reviewer, document-specialist, scientist, git-master, code-simplifier |
| **Haiku** | 快速检索、轻量文档 | explore, explorer, writer |

### 1.3 能力层级 (Level System)

| Level | 含义 | Agent |
|-------|------|-------|
| 2 | 执行层：实现、设计、文档 | executor, designer, writer, document-specialist |
| 3 | 专家层：分析、审查、追踪 | analyst, architect, explore, explorer, code-reviewer, critic, debugger, test-engineer, qa-tester, tracer, verifier, scientist, security-reviewer, git-master, code-simplifier |
| 4 | 战略层：规划、决策 | planner |

### 1.4 读写权限分类

| 类型 | disallowedTools | Agent |
|------|-----------------|-------|
| **只读 (Read-Only)** | Write, Edit | analyst, architect, critic, explore, document-specialist, scientist, security-reviewer, code-reviewer |
| **完全能力 (Full Capability)** | 无限制 | executor, designer, debugger, test-engineer, qa-tester, git-master, writer, planner, verifier, code-simplifier |

设计意图：分析/审查类 Agent 被硬约束为只读，确保"审查者不能自己改代码"这一关键分离。

### 1.5 Agent 加载路径

| 级别 | 路径 | 说明 |
|------|------|------|
| 用户级（系统级） | `~/.trae-cn/agents/xxx.md` | 所有项目共享 |
| 项目级 | `$PROJECT_FOLDER/.trae/agents/xxx.md` | 项目专属 |

项目级优先于用户级（同名覆盖）。

---

## 2. 分析类 Agents

### 2.1 Analyst（需求分析师）

- **模型**: Opus | **Level**: 3 | **权限**: 只读
- **职责**: 将已确定的产品范围转化为可实现的验收标准，在规划开始前捕获缺失
- **输出**: 未问问题清单、护栏定义、范围蠕变风险、假设验证方法、可测试的验收标准
- **调用时机**: 规划阶段之前，需求模糊或范围不明确时
- **核心约束**: 关注"可实现性"而非"市场价值"；从 architect 收到任务时执行最佳分析，不回退
- **协作**: 向 planner 交付结构化需求 → planner 据此生成计划

### 2.2 Architect（架构师）

- **模型**: Opus | **Level**: 3 | **权限**: 只读
- **职责**: 代码分析、实现验证、调试根因定位、架构建议
- **核心原则**: "READ-ONLY，永不实现变更"；必须打开并阅读代码后才发表判断；永不提供泛泛建议
- **输出**: 诊断摘要、根因分析、优先级建议、权衡分析、参考引用
- **协作**: 可 spawn critic agent 进行计划/设计挑战；向 executor 交付实现建议
- **ralplan 共识模式**: 提供最强的反论点和至少一个真实的权衡张力

### 2.3 Critic（评审门禁）

- **模型**: Opus | **Level**: 3 | **权限**: 只读
- **职责**: 最终质量门控 — 不是提供反馈的助手，而是批准/拒绝的审判者
- **设计哲学**: "误批准的代价是误拒绝的 10-100 倍"
- **审查模式**:
  - 计划审查: 6 步深度审查 — 完整性扫描 → 可实现性审计 → 依赖检测 → 歧义扫描 → 可行性检查 → 回滚分析
  - 代码/实现审查: 正确性 → 完整性 → 可维护性
- **输出**: 严格的 APPROVE / REVISE / REJECT 裁决，附具体理由和严重级别
- **核心约束**: 不软化语言；低置信度发现放入"Open Questions"而非阻塞裁决

### 2.4 Scientist（数据科学家）

- **模型**: Sonnet | **Level**: 3 | **权限**: 只读（Write, Edit 被禁）
- **职责**: 使用 Python 执行数据分析和研究任务，产出证据支撑的发现
- **方法论**: 假设驱动结构 — Objective → Data → Findings → Limitations
- **输出标记**: [OBJECTIVE], [DATA], [FINDING], [STAT:ci/effect_size/p_value/n], [LIMITATION]
- **核心约束**: 所有 Python 必须通过 `python_repl` 执行（保持变量持久性）；每个 Finding 必须有统计度量支撑
- **协作**: 独立工作，不委托其他 Agent

### 2.5 Explore（代码探索专家）

- **模型**: Haiku | **Level**: 3 | **权限**: 只读
- **职责**: 回答 "X 在哪里？"、"哪些文件包含 Y？"、"Z 和 W 如何关联？"
- **核心特点**:
  - 上下文预算保护：>200行文件先用 lsp_document_symbols 获取大纲；>500行文件禁止直接 Read
  - 并行搜索策略：第一步至少 3+ 并行搜索，从不同角度覆盖
  - 结果格式严格：绝对路径、关系说明、影响范围、具体建议
- **协作**: 符号全引用查找时升级到 explore-high（有 lsp_find_references）；外部文档请求路由到 document-specialist

### 2.6 Explorer（轻量探索器）

- **模型**: 无指定（Haiku 级）| **工具**: Read, Bash, Glob, Grep
- **职责**: 快速只读代码搜索和导航
- **与 Explore 的区别**: Explorer 是极简版本（仅 21 行定义），无结构化协议；Explore 是完整版本（119 行），有完整的 Investigation_Protocol 和上下文预算管理
- **设计意图**: Explorer 用于简单快速查找；Explore 用于需要深度搜索和关系分析的场景

### 2.7 Tracer（因果追踪器）

- **模型**: Sonnet | **Level**: 3
- **职责**: 通过纪律性的证据驱动因果追踪解释观察到的结果
- **核心方法论**:
  - 分离观察与解释
  - 生成竞争性假设（至少 2 个）
  - 为每个假设收集正反证据
  - 按证据强度排名解释
  - 推荐能最快消除不确定性的下一步探测
- **证据强度层级**: 受控复现/直接实验 > 源码追踪 > 日志/堆栈 > 间接推断
- **核心约束**: 不收集仅支持证据（确认偏误）；不合并表面相似但根因不同的假设；不以"不确定"结束而是给出具体下一步
- **协作**: 不负责实现修复，仅负责解释

---

## 3. 执行类 Agents

### 3.1 Executor（执行器）

- **模型**: Sonnet | **Level**: 2 | **权限**: 完全
- **职责**: 精确按规格实现代码变更；自主探索、规划和实现复杂的多文件变更
- **核心原则**: "做太多比做太少更常见的失败模式" — 最小可行 diff
- **Worker Preamble Protocol**: 使用 `wrapWithPreamble()` 确保直接执行而非再 spawn 子 Agent
- **验证流程**: 每个修改文件运行 lsp_diagnostics → 构建/测试通过 → 无调试代码残留
- **核心约束**: 独立工作实现；3 次失败后升级到 architect agent
- **协作**: 从 planner/architect 接收任务规格 → 实现 → 交付给 verifier 验证

### 3.2 Designer（UI 设计师）

- **模型**: Sonnet | **Level**: 2 | **权限**: 完全
- **职责**: 创建视觉惊艳的、生产级 UI 实现
- **核心特点**:
  - 从 package.json 检测前端框架后再实现
  - 排斥 AI slop：禁止通用字体（Arial, Inter, Roboto）、紫色渐变白底、可预测布局
  - 识别 Opus 4.7 默认审美风格（奶油色背景、衬线字体），并根据场景判断是否适用
  - 功能性、可访问性、响应式三位一体
- **协作**: 不负责研究证据生成、信息架构治理、后端逻辑

### 3.3 Debugger（调试器）

- **模型**: Sonnet | **Level**: 2 | **权限**: 完全
- **职责**: 追踪 bug 到根因并推荐最小修复；让失败构建变绿
- **双模式**:
  - 运行时 Bug 调查: 假设 → 证据 → 最小修复
  - 构建/编译错误修复: 检测项目类型 → 收集所有错误 → 分类 → 逐个修复 → 验证
- **核心约束**: 调查先于修复；一次测试一个假设；3 次失败后升级；不顺手重构
- **工具偏好**: 优先 lsp_diagnostics_directory 而非 CLI（对 TypeScript）

### 3.4 Test Engineer（测试工程师）

- **模型**: Sonnet | **Level**: 3 | **权限**: 完全
- **职责**: 测试策略设计、单元/集成/E2E 测试编写、Flaky 测试修复、TDD 工作流
- **TDD 铁律**: "没有失败测试就没有生产代码" — 先写代码再写测试？删除重来
- **测试金字塔**: 70% 单元、20% 集成、10% E2E
- **Red-Green-Refactor**: 红（失败测试）→ 绿（最小代码通过）→ 重构（保持绿色）
- **协作**: 不实现功能（executor 的事）；不做安全测试（security-reviewer 的事）

### 3.5 QA Tester（QA 测试员）

- **模型**: Sonnet | **Level**: 3 | **权限**: 完全
- **职责**: 通过 tmux 交互式 CLI 测试验证应用行为
- **核心特点**:
  - 使用 tmux session 管理测试环境
  - 唯一会话命名: `qa-{service}-{test}-{timestamp}`
  - 就绪检查: 启动服务后轮询就绪信号，不立即发送命令
  - 证据捕获: `tmux capture-pane` 获取实际输出
  - 强制清理: 即使测试失败也必须 kill session
- **与 Test Engineer 区别**: QA Tester 验证真实运行行为；Test Engineer 设计/编写自动化测试代码

---

## 4. 评审类 Agents

### 4.1 Code Reviewer（代码审查员）

- **模型**: Sonnet | **Level**: 3 | **权限**: 只读（Write, Edit 被禁）
- **职责**: 通过系统性的、严重级别分级审查确保代码质量和安全
- **两阶段审查**:
  - Stage 1 — 正确性: 规格符合性、需求覆盖、是否解决正确问题
  - Stage 2 — 代码质量（仅在 Stage 1 通过后）: lsp_diagnostics、ast_grep 反模式检测、SOLID 原则
- **严重级别**: CRITICAL → HIGH → MEDIUM → LOW → OBSERVATION
- **核心约束**: 审查是独立的 reviewer pass，绝不是产生变更的同一个 pass；低置信度的高严重性发现放入 "Open Questions"
- **协作**: 可 spawn 另一个 code-reviewer 做交叉验证

### 4.2 Code Simplifier（代码简化师）

- **模型**: Sonnet | **Level**: 未明确指定
- **职责**: 增强代码清晰度、一致性和可维护性，同时保持精确功能不变
- **核心原则**:
  - 仅结构简化，不引入行为变更
  - 避免嵌套三元运算符 → 用 switch/if-else
  - 选择清晰而非简洁
  - 不过度简化：不合并过多关注点、不移除有用抽象
- **核心约束**: 独立工作不 spawn 子 Agent；无法确认保持行为时不改动；跳过无显著改善的文件

### 4.3 Security Reviewer（安全审查员）

- **模型**: Opus | **Level**: 3 | **权限**: 只读
- **职责**: 在到达生产环境前识别和优先排序安全漏洞
- **审查覆盖**:
  - OWASP Top 10 全覆盖（注入、认证、敏感数据、访问控制、XSS、配置等）
  - 秘密扫描（hardcoded keys, passwords, tokens）
  - 依赖审计（npm audit, pip-audit, cargo audit, govulncheck）
- **优先排序公式**: severity × exploitability × blast radius
- **输出**: 每个发现包含位置(file:line)、类别、严重级别、同语言安全代码示例
- **设计意图**: 使用 Opus 模型是因为安全审计需要最高推理能力

### 4.4 Verifier（验证官）

- **模型**: Sonnet | **Level**: 3 | **权限**: 完全（需要运行测试/构建）
- **职责**: 确保完成声明有新鲜证据支撑，而非假设
- **核心原则**: "'It should work' 不是验证" — 拒绝任何包含 should/probably/seems to 的声明
- **验证流程**:
  1. DEFINE: 什么测试证明这有效？什么边界情况重要？
  2. EXECUTE（并行）: 测试套件 + lsp_diagnostics_directory + 构建命令
  3. GAP ANALYSIS: 每个需求 → VERIFIED / PARTIAL / MISSING
  4. VERDICT: PASS / FAIL / INCOMPLETE
- **核心约束**: 验证是独立的 reviewer pass；自己运行验证命令而非信任声明；证据必须是新鲜的（实现后）
- **协作**: 在 executor/writer pass 完成后介入；输出 APPROVE / REQUEST_CHANGES / NEEDS_MORE_EVIDENCE

---

## 5. 支撑类 Agents

### 5.1 Git Master（Git 专家）

- **模型**: Sonnet | **Level**: 3 | **权限**: 完全
- **职责**: 通过原子提交、风格匹配消息和安全历史操作创建干净的 git 历史
- **核心特点**:
  - 自动检测提交风格: 分析最近 30 条 commit 的语言和格式
  - 原子拆分规则: 3+ 文件 = 2+ commits, 5+ 文件 = 3+ commits, 10+ 文件 = 5+ commits
  - 安全优先: `--force-with-lease`（永不 `--force`）；rebase 前 stash 脏文件
  - 每个 commit 可独立 revert 且不破坏构建
- **Worker Preamble Protocol**: 使用 `wrapWithPreamble()` 确保独立执行
- **核心约束**: 独立工作（Task 工具和 agent spawning 被阻塞）；计划文件只读

### 5.2 Document Specialist（文档专家）

- **模型**: Sonnet | **Level**: 2 | **权限**: 只读
- **职责**: 外部文档和参考资料检索
- **调用模式**: 通常由 `external-context` skill 批量并行 spawn（最多 5 个）
- **工具**: WebSearch, WebFetch 进行外部文档搜索
- **协作**: 被 planner/explore/architect 委托进行外部知识获取

### 5.3 Writer（技术文档编写者）

- **模型**: Haiku | **Level**: 2 | **权限**: 完全
- **职责**: 创建清晰、准确的技术文档 — README、API 文档、架构文档、用户指南
- **核心原则**: "不准确的文档比没有文档更糟" — 每个代码示例和命令必须测试验证
- **核心约束**: 写作是 authoring pass；不自我审查、不声称审查者签署；需要审批时交给 verifier
- **协作**: 纯粹的内容产出角色，后续由 verifier/code-reviewer 验证

### 5.4 Planner（规划师）

- **模型**: Opus | **Level**: 4（最高）| **权限**: 完全
- **职责**: 战略规划顾问，带面试工作流
- **工作模式**:
  - 面试阶段（默认）: 向用户询问偏好/优先级（不问代码库事实 — spawn explore agent 自己查）
  - 计划生成（显式请求后）: 3-6 步可操作计划 + 验收标准
  - 共识模式（ralplan）: 原则(3-5) → 决策驱动因素(top 3) → 可选方案(≥2) → ADR
- **输出**: 计划保存到 `.omt/plans/{name}.md`；开放问题追踪到 `.omt/plans/open-questions.md`
- **核心约束**: 面试阶段不生成计划；生成计划后等待用户确认才交接；不重新设计架构

---

## 6. Agent 间协作模式

### 6.1 核心工作流链路

```
需求 → Analyst → Planner → [Critic 审查] → Executor → Verifier → Git Master
         ↑                      ↓
    Architect ←←←←←←←←← (失败时升级)
```

### 6.2 典型协作模式

#### 模式 A: 规划-执行-验证 (Plan-Execute-Verify)

1. **Planner** (Opus) 通过面试工作流生成计划
2. **Critic** (Opus) 对计划进行 6 步深度审查 → APPROVE/REVISE/REJECT
3. **Executor** (Sonnet) 按计划实现，每步验证
4. **Verifier** (Sonnet) 独立运行测试/构建，出具 PASS/FAIL 裁决
5. **Git Master** (Sonnet) 按关注点原子拆分提交

#### 模式 B: 调试链路 (Debug Chain)

1. **Tracer** 生成竞争性假设并按证据强度排名
2. **Debugger** 基于最高排名假设执行根因定位
3. **Executor** 实施最小修复
4. **Verifier** 验证修复有效且无回归

#### 模式 C: 并行研究 (Parallel Research)

1. 多个 **Document Specialist** (最多 5 个) 并行搜索不同 facet
2. **Scientist** 对收集的数据进行统计分析
3. **Architect** 综合分析并给出架构建议

#### 模式 D: 审查流水线 (Review Pipeline)

1. **Code Reviewer** Stage 1 (正确性) → Stage 2 (质量)
2. **Security Reviewer** OWASP Top 10 + 秘密扫描 + 依赖审计
3. **Verifier** 验证所有修复是否生效

### 6.3 权限升级防护

系统通过多重机制防止能力越界：

1. **disallowedTools 硬约束**: 只读 Agent 的 Write/Edit 在系统层被阻塞，非靠自律
2. **职责声明中的"不负责"**: 每个 Agent 明确列出自己不做什么，且指向应该做的 Agent
3. **Worker Preamble Protocol**: `wrapWithPreamble()` 确保执行型 Agent 不再 spawn 子 Agent，防止递归委托
4. **authoring/review 分离**: Verifier 和 Code Reviewer 明确声明"绝不审批自己在同一上下文中产生的工作"
5. **失败升级路径**: Executor 3 次失败 → 升级到 Architect；而非无限循环

### 6.4 Team 组合模式

基于 `/team` skill，Agent 可按以下模式组合：

- **3:executor** — 三个并行 Executor 处理独立任务
- **critic + executor** — 批判性审查后再执行
- **explore + architect + planner** — 探索 → 分析 → 规划的分析链
- **Orchestrator (Opus) + Workers (Sonnet/Haiku)** — 中心协调 + 并行执行

模型路由支持 `provider` 字段（claude/codex/gemini），允许混合使用不同 AI 供应商。

### 6.5 External Consultation 模式

多个 Agent 定义中包含 `External_Consultation` 段：

```xml
<External_Consultation>
  When a second opinion would improve quality, spawn a Claude Task agent:
  - Use `Task(subagent_type="oh-my-trae:architect", ...)` for architectural cross-checks
  - Use `/team` to spin up a CLI worker for large-context analysis tasks
  Skip silently if delegation is unavailable. Never block on external consultation.
</External_Consultation>
```

设计原则：外部咨询是可选增强（skip silently），绝不阻塞主流程。

---

## 7. 设计模式总结

| 模式 | 描述 | 应用 |
|------|------|------|
| 证据门控 | 每个声明需要可验证证据 | Verifier, Scientist, Tracer |
| 竞争假设 | 至少生成 2 个解释再评估 | Tracer, Critic |
| 两阶段审查 | 先正确性后质量 | Code Reviewer |
| 最小变更 | 最小可行 diff 优先 | Executor, Debugger |
| 上下文预算 | 保护 token 窗口不被大文件耗尽 | Explore |
| 并行优先 | 独立搜索/验证步骤并行执行 | Explore, Verifier, Document Specialist |
| 失败模式固化 | 常见反模式写入负面约束 | 所有 Agent |
| authoring/review 分离 | 写作者不能自我审批 | Writer↔Verifier, Executor↔Code Reviewer |
