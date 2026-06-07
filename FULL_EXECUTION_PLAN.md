# 复杂指令多轮外呼对话评测系统 Implementation Plan

**Goal:** 先交付 P0 核心评测闭环：内置任务 / 粘贴文本 → TaskSpec → EvaluationCriterion → TestCase → Conversation → ConversationTurn → CheckResult → EvidenceItem → Markdown Report。

**Architecture:** 采用模块化单体架构，前端工作台调用后端 API，后端通过评测任务编排器串联 TaskSpec 解析、TestCase 生成、对话运行、评分、证据抽取和报告生成。P0.5 与 P1 只在 P0 主链路稳定后叠加，不改变 P0 数据主链路和运行闭环。

**Tech Stack:** React / Next.js、Python FastAPI、PostgreSQL、Redis、后台 worker、Markdown 报告；P0.5 增加固定模板 Excel 解析、Markdown 转 PDF、基础 LLM Adapter。

---

## 1. 项目开发总目标

本项目面向复杂外呼任务指令下的多轮文本对话评测。开发总目标是让评测人员输入或选择一份复杂任务指令，系统自动生成可执行评测标准、固定测试用户、批量多轮对话、自动评分、证据片段和 Markdown 报告。

P0 必须优先跑通以下主链路：

```text
内置任务 / 粘贴文本
→ TaskSpec
→ EvaluationCriterion
→ TestCase
→ Conversation
→ ConversationTurn
→ CheckResult
→ EvidenceItem
→ Markdown Report
```

开发边界：

- P0 只做文本级评测闭环，不做 Excel 上传、PDF 导出、多模型配置、多模型横向对比、权重配置、离线校准面板。
- P0.5 只做输入、输出、模型接入增强，不改变 P0 主链路。
- P1 只做产品化增强，必须排在 P0 和 P0.5 后。
- 全阶段不得引入 ASR、真实拨号、多租户、工单系统、人工复核工作台、上线审批、坐席绩效系统。

## 2. 阶段划分：P0 / P0.5 / P1

| 阶段 | 目标 | 范围 | 不得阻塞项 |
|---|---|---|---|
| P0 | 跑通核心评测闭环 | 内置两条任务、粘贴文本、单一模型接口、TaskSpec 解析 / 展示、EvaluationCriterion 生成、8 个固定 TestCase、批量多轮对话、基础评分、证据绑定、Markdown Report | 不等待 Excel、PDF、多模型配置、权重配置、离线校准 |
| P0.5 | 增强输入、输出、模型接入 | 固定模板 Excel 上传、Markdown Report 转 PDF、基础多模型适配 | 不改变 P0 任务创建、评测、报告主链路 |
| P1 | 产品化增强 | 可配置权重、报告历史对比、评测器离线校准面板、多模型横向对比、高级 PDF 模板、批量任务导入 | 不作为 P0/P0.5 的前置条件 |

阶段门禁：

- P0 完成后，用户不用 Excel、不用 PDF、不用多模型配置，也能完成一次完整评测并拿到 Markdown 报告。
- P0.5 任一能力失败时，P0 的文本输入、单一模型接口、Markdown 报告仍可使用。
- P1 任一能力不得改变 P0/P0.5 已有验收标准。

## 3. P0 开发任务拆分

### Sprint 1：P0 数据结构与内置任务

**目标：** 完成数据库 schema、两条内置任务、TaskSpec / EvaluationCriterion 基础结构。

**后端任务：**

- [ ] 创建 P0 数据库表：`evaluation_tasks`、`evaluation_jobs`、`task_specs`、`evaluation_criteria`、`test_cases`、`conversations`、`conversation_turns`、`check_results`、`evidence_items`、`evaluation_results`、`reports`。
- [ ] 初始化任务状态机：`created`、`parsed`、`criteria_generated`、`test_cases_generated`、`running_conversations`、`evaluating`、`evidence_extracting`、`reporting`、`completed`、`report_low_confidence`、`failed`。
- [ ] 内置示例任务 1：飞毛腿骑手合同生效通知。
- [ ] 内置示例任务 2：课程直播产品升级通知。
- [ ] 实现 `TaskSpecParser`，支持内置任务直接加载为结构化 TaskSpec，支持粘贴文本调用 LLM 解析为 TaskSpec。
- [ ] 实现 TaskSpec JSON Schema 校验，校验失败时保存失败原因。
- [ ] 实现 `EvaluationCriterionGenerator`，从 TaskSpec 的流程、FAQ、约束、fatal 规则生成 EvaluationCriterion。

**前端任务：**

- [ ] 创建任务列表页 `/tasks`，展示任务名称、状态、总分、风险等级、创建时间、操作入口。
- [ ] 创建新建任务页 `/tasks/new` 第一步：选择内置任务或粘贴文本。
- [ ] 创建 TaskSpec 确认 UI，展示角色、目标、流程节点、FAQ、约束、fatal 规则、结束条件。

**测试任务：**

- [ ] 单测：内置两条任务可加载为 TaskSpec。
- [ ] 单测：粘贴文本创建任务后状态为 `created`。
- [ ] 单测：TaskSpec 每条规则包含 `id`、`judge_method`、`pass_condition`、`weight`、`severity`、`evidence_required`。
- [ ] 集成测试：创建任务 → 生成 TaskSpec → 生成 EvaluationCriterion。

### Sprint 2：P0 TestCase 与对话运行

**目标：** 固定生成 8 个 TestCase，并完成多轮对话保存。

**后端任务：**

- [ ] 实现 `TestCaseGenerator`，每条任务固定生成至少 8 个 TestCase。
- [ ] TestCase 类型覆盖：正常流程、拒绝 / 不想继续、忙碌 / 开车、FAQ 追问、越界问题、情绪不满、流程探索、高风险触发。
- [ ] 每个 TestCase 绑定至少 1 个 `target_criteria_ids`。
- [ ] 高风险规则必须有对应 TestCase。
- [ ] 实现 `UserSimulator`，按 `behavior_script`、`trigger_strategy` 和 `stop_condition` 生成用户回合。
- [ ] 实现 P0 单一待测模型调用器 `SingleModelClient`，支持默认模型接口或一次性填写的 API 地址、Prompt / 模型版本、最大轮次、超时；连接测试放到 P0.5 ModelConfig。
- [ ] P0 模型接口只支持默认模型接口或本次任务一次性填写的单一模型接口；一次性 `model_endpoint_url` 仅用于内部无鉴权接口，或使用服务端默认鉴权配置；P0 不支持新增、选择或复用多个 ModelConfig。
- [ ] P0 默认模型 API Key 从服务端环境变量读取，不在 `evaluation_tasks` 或其他 P0 表中保存 `api_key`。
- [ ] 实现 `ConversationRunner`，每个 TestCase 默认运行 2-3 段 Conversation，使单任务累计不少于 20 段 Conversation。
- [ ] 保存 `Conversation` 和所有 `ConversationTurn`。
- [ ] 单个 Conversation 失败时标记失败原因，不中断整批任务。

**前端任务：**

- [ ] 新建任务页增加 TestCase 预览区。
- [ ] 新建任务页增加待测模型接口配置区。
- [ ] 运行页 `/tasks/:id/run` 展示 TestCase 列表、Conversation 状态、失败原因。
- [ ] 运行页支持查看单段完整 Conversation。

**测试任务：**

- [ ] 单测：每条任务生成 8 个 TestCase。
- [ ] 单测：每个 TestCase 具备 `user_type`、`target_criteria_ids`、`user_profile`、`hidden_information`、`behavior_script`、`trigger_strategy`、`expected_agent_behavior`、`stop_condition`。
- [ ] 集成测试：启动评测后至少生成 20 段 Conversation。
- [ ] 集成测试：每轮对话保存为 ConversationTurn。

### Sprint 3：P0 自动评测与证据

**目标：** 规则检查 + LLM 语义判断生成 CheckResult，并完成 EvidenceItem 绑定。

**后端任务：**

- [ ] 实现 `RuleChecker`，处理字数限制、禁用词、指定话术、流程节点出现、是否结束通话。
- [ ] 实现 `SemanticJudge`，处理 FAQ 回答正确性、用户问题回应、情绪处理、流程自然推进、强迫或敷衍等语义判断。
- [ ] 实现评测器 JSON Schema 校验，输出非法时最多重试 2 次。
- [ ] 实现 `CheckResultService`，为每个 EvaluationCriterion 生成 CheckResult。
- [ ] 实现 `EvidenceExtractor`，从 ConversationTurn 中抽取 evidence_turn_ids 和原文片段。
- [ ] 对所有扣分 CheckResult 强制要求 `evidence_turn_ids`。
- [ ] 没有证据的扣分项仅进入内部诊断，标记 `evidence_missing`，不进入用户可见总分和用户可见报告。
- [ ] 实现 `EvaluationResultAggregator`，按维度汇总分数和风险等级。
- [ ] fatal 规则命中时标记 `fatal_risk`，不直接把总分归零。

**前端任务：**

- [ ] 运行页展示评测阶段进度：规则检查、LLM 语义判断、证据抽取、分数汇总。
- [ ] Conversation 详情中展示关联 CheckResult 和 EvidenceItem。

**测试任务：**

- [ ] 单测：规则检查可识别回复过长、禁用词、指定结束话术缺失。
- [ ] 单测：扣分项缺少证据时不进入可见评分。
- [ ] 单测：fatal 规则命中后 risk_level 为 `fatal_risk`。
- [ ] 集成测试：每条 EvaluationCriterion 可生成 CheckResult。
- [ ] 集成测试：EvidenceItem 关联 `conversation_id`、`turn_ids`、`criterion_id`、`reason`、`quote_text`。
- [ ] 金标准回归测试：对两条内置任务的固定 TestCase 运行自动评测。
- [ ] 金标准回归测试：将 CheckResult 与 `test_cases.expected_labels` 对比。
- [ ] 金标准回归测试：输出 `fatal_rule_accuracy`、`failed_criteria_match_rate`、`evidence_match_rate`。
- [ ] 金标准回归测试只用于验证评测器可信度，不进入用户主流程。

### Sprint 4：P0 报告与页面

**目标：** 生成 Markdown Report，并完成四个 P0 页面。

**后端任务：**

- [ ] 实现 `MarkdownReportGenerator`。
- [ ] 报告包含任务信息、总体评分、各维度得分、任务是否完成、关键失败节点、违规风险、证据片段、扣分原因、优化建议、不同用户类型表现对比。
- [ ] 报告摘要单独展示 `fatal_risk`。
- [ ] 报告生成失败时保留 Conversation、CheckResult、EvidenceItem。
- [ ] 实现 Markdown 导出接口，返回 `.md` 文件内容或下载 URL。

**前端任务：**

- [ ] 完成任务列表页 `/tasks`。
- [ ] 完成新建任务页 `/tasks/new`。
- [ ] 完成运行页 `/tasks/:id/run`。
- [ ] 完成报告页 `/tasks/:id/report`。
- [ ] 报告页支持查看 Markdown 内容并导出 Markdown。

**测试任务：**

- [ ] 集成测试：完整链路从内置任务到 Markdown Report。
- [ ] 集成测试：完整链路从粘贴文本到 Markdown Report。
- [ ] 端到端测试：用户选择内置任务、确认 TaskSpec、生成 TestCase、配置模型、启动评测、查看报告。
- [ ] 验收测试：报告中没有证据的扣分项不展示，也不影响用户可见总分。

## 4. P0.5 开发任务拆分

### Sprint 5：P0.5 增强

**目标：** 在 P0 稳定后，仅增强输入、输出、模型接入。

**固定模板 Excel 上传：**

- [ ] 创建 `imported_task_files` 表。
- [ ] 新增固定模板 Excel 上传 API。
- [ ] 解析字段仅包含任务名称、角色、任务目标、流程节点、FAQ、约束、红线规则、结束条件。
- [ ] 只支持固定模板；不支持任意格式、复杂合并单元格、多 sheet 自动识别、批量任务导入。
- [ ] 解析失败时返回具体原因，并允许用户改用文本粘贴。
- [ ] Excel 解析结果必须转为 TaskSpec，并进入 P0 的 TaskSpec 确认步骤。

**Markdown 转 PDF：**

- [ ] 创建 `report_exports` 表。
- [ ] 新增 Markdown Report 转 PDF API。
- [ ] PDF 内容复用 Markdown Report，不做复杂排版、图表模板、高级视觉设计。
- [ ] PDF 导出失败时，不影响 Markdown Report 查看和导出。
- [ ] 报告页增加 PDF 导出按钮和导出状态。

**基础 LLM Adapter：**

- [ ] 创建 `model_configs` 表。
- [ ] 支持 OpenAI-compatible API。
- [ ] 支持自定义 HTTP API。
- [ ] 支持连接测试。
- [ ] 支持至少 2 个不同模型配置连接成功。
- [ ] 不做多模型横向对比、排行榜、趋势分析。

## 5. P1 开发任务拆分

### Sprint 6：P1 产品化增强

**目标：** 在 P0 和 P0.5 完成后增强产品化能力。

**可配置权重：**

- [ ] 在 TaskSpec 确认页允许编辑 EvaluationCriterion 权重。
- [ ] 保存权重版本，确保历史报告可追溯。
- [ ] 报告展示本次使用的权重配置摘要。

**报告历史对比：**

- [ ] 按任务、模型版本、时间展示历史评分趋势。
- [ ] 对比总体分、维度分、fatal_risk 次数、关键失败节点。
- [ ] 不改变单次 P0 评测流程。

**评测器离线校准面板：**

- [ ] 抽样展示 Conversation、CheckResult、EvidenceItem 与人工金标准。
- [ ] 计算自动评测准确率、fatal 规则命中率、证据匹配率。
- [ ] 校准只用于验证评测器，不参与每次评测主流程。

**多模型横向对比：**

- [ ] 同一 TaskSpec 和 TestCase 集合下运行多个 ModelConfig。
- [ ] 对比总分、维度分、风险等级和关键失败节点。
- [ ] 不影响 P0 单一模型接口。

**高级 PDF 模板：**

- [ ] 基于 Report 数据增加可选 PDF 样式模板。
- [ ] 不改变 Markdown Report 主结构。

**批量任务导入：**

- [ ] 支持一次导入多条任务。
- [ ] 每条任务仍生成独立 EvaluationTask、TaskSpec 和 Report。
- [ ] 不回填为 P0.5 固定模板 Excel 的隐式能力。

## 6. 数据库表设计

通用字段约定：

- 主键使用 `uuid`。
- 时间字段使用 `timestamptz`。
- JSON 字段使用 `jsonb`。
- 状态字段使用短字符串枚举。
- 所有外键字段建议加索引。

### P0 表：evaluation_tasks

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | 评测任务 ID |
| name | varchar(200) | 是 | 任务名称 |
| source_type | varchar(30) | 是 | `builtin` / `pasted_text` / `imported_excel`；`imported_excel` 仅 P0.5 使用 |
| builtin_key | varchar(100) | 否 | 内置任务标识 |
| raw_instruction | text | 是 | 原始任务指令；按 source_type 自动填充或校验 |
| status | varchar(50) | 是 | 当前状态 |
| model_endpoint_url | text | 否 | P0 单一模型 API 地址；为空时使用服务端默认模型接口 |
| model_prompt_version | varchar(100) | 否 | 待测模型 Prompt / 版本 |
| max_turns | int | 是 | 最大对话轮次，默认 12 |
| timeout_seconds | int | 是 | 单次模型调用超时 |
| total_score | numeric(5,2) | 否 | 任务总分 |
| risk_level | varchar(30) | 否 | `normal` / `major_risk` / `fatal_risk` |
| failure_reason | text | 否 | 失败原因 |
| created_at | timestamptz | 是 | 创建时间 |
| updated_at | timestamptz | 是 | 更新时间 |

**关键索引建议：**

- `idx_evaluation_tasks_status_created_at(status, created_at desc)`
- `idx_evaluation_tasks_source_type(source_type)`
- `idx_evaluation_tasks_risk_level(risk_level)`

**source_type 与 raw_instruction 规则：**

- `source_type = builtin` 时，前端传 `builtin_key`，后端根据内置任务定义自动填充 `raw_instruction`。
- `source_type = pasted_text` 时，`raw_instruction` 必填。
- `source_type = imported_excel` 仅 P0.5 使用，`raw_instruction` 由固定模板 Excel 解析结果生成。

**P0 模型接口边界：**

- P0 仅支持一个服务端默认模型接口，或在单个 EvaluationTask 上一次性填写一个 `model_endpoint_url`。
- P0 的一次性 `model_endpoint_url` 仅用于内部无鉴权接口，或使用服务端默认鉴权配置。
- 如果需要用户填写 API Key、Header、Request Template，则必须走 P0.5 `ModelConfig`。
- P0 不支持多个 `ModelConfig`，也不支持模型配置新增、选择、复用和连接测试列表。
- P0 不在数据库保存 `api_key`；默认模型 API Key 从服务端环境变量读取。P0.5 的 `model_configs.api_key_encrypted` 才保存加密后的模型 Key。

### P0 表：evaluation_jobs

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | 评测运行 Job ID |
| task_id | uuid | 是 | 关联 `evaluation_tasks.id` |
| status | varchar(30) | 是 | `pending` / `running` / `completed` / `failed` / `report_low_confidence` |
| current_step | varchar(80) | 是 | 当前步骤，如 `running_conversations`、`evaluating`、`reporting` |
| planned_conversation_count | int | 是 | 计划运行 Conversation 数 |
| completed_conversation_count | int | 是 | 已完成 Conversation 数 |
| failed_conversation_count | int | 是 | 失败 Conversation 数 |
| error_message | text | 否 | Job 失败原因 |
| started_at | timestamptz | 否 | 开始时间 |
| completed_at | timestamptz | 否 | 完成时间 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_evaluation_jobs_task_created(task_id, created_at desc)`
- `idx_evaluation_jobs_status(status)`
- `idx_evaluation_jobs_current_step(current_step)`

**说明：**

- 启动评测 API 返回的 `job_id` 来自 `evaluation_jobs.id`。
- 运行进度 API 优先读取当前任务最新一条 `evaluation_jobs` 记录。
- `evaluation_tasks.status` 表示任务总体状态，`evaluation_jobs.status/current_step` 表示某次运行状态。

### P0 表：task_specs

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | TaskSpec ID |
| task_id | uuid | 是 | 关联 `evaluation_tasks.id` |
| version | int | 是 | TaskSpec 版本 |
| role | text | 是 | 外呼角色 |
| goal | text | 是 | 任务目标 |
| flow_nodes | jsonb | 是 | 流程节点 |
| knowledge_points | jsonb | 是 | FAQ / 知识点 |
| constraints | jsonb | 是 | 话术和行为约束 |
| fatal_rules | jsonb | 是 | 红线 / fatal 规则 |
| ending_conditions | jsonb | 是 | 结束条件 |
| raw_spec | jsonb | 是 | 完整 TaskSpec |
| status | varchar(30) | 是 | `draft` / `confirmed` / `invalid` |
| validation_errors | jsonb | 否 | JSON Schema 校验错误 |
| confirmed_at | timestamptz | 否 | 用户确认时间 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_task_specs_task_id_version(task_id, version desc)`
- `idx_task_specs_status(status)`
- `uq_task_specs_task_version(task_id, version)`

### P0 表：evaluation_criteria

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | 标准 ID |
| task_id | uuid | 是 | 关联评测任务 |
| task_spec_id | uuid | 是 | 来源 TaskSpec |
| criterion_key | varchar(100) | 是 | TaskSpec 内唯一规则 ID，如 `F1`、`K1`、`C_drive_stop` |
| name | varchar(200) | 是 | 标准名称 |
| category | varchar(30) | 是 | `flow` / `faq` / `constraint` / `risk` / `ending` |
| description | text | 是 | 标准说明 |
| required | boolean | 是 | 是否必需 |
| score_dimension | varchar(50) | 是 | 评分维度 |
| judge_method | varchar(30) | 是 | `rule` / `semantic` / `hybrid` |
| pass_condition | text | 是 | 通过条件 |
| trigger_condition | text | 否 | 触发条件，FAQ 类可用 |
| weight | numeric(6,2) | 是 | 固定权重，P0 不可配置 |
| severity | varchar(30) | 是 | `normal` / `major` / `fatal` |
| evidence_required | boolean | 是 | 是否必须绑定证据 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_evaluation_criteria_task_id(task_id)`
- `idx_evaluation_criteria_dimension(task_id, score_dimension)`
- `idx_evaluation_criteria_severity(task_id, severity)`
- `uq_evaluation_criteria_task_key(task_id, criterion_key)`

### P0 表：test_cases

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | TestCase ID |
| task_id | uuid | 是 | 关联评测任务 |
| test_case_key | varchar(100) | 是 | 固定用例标识 |
| user_type | varchar(100) | 是 | 测试用户类型 |
| target_criteria_ids | uuid[] | 是 | 目标 EvaluationCriterion |
| user_profile | jsonb | 是 | 用户画像 |
| hidden_information | jsonb | 是 | 模拟用户隐藏信息 |
| behavior_script | jsonb | 是 | 用户行为脚本 |
| trigger_strategy | text | 是 | 触发策略 |
| expected_agent_behavior | text | 是 | 期望 Agent 行为 |
| stop_condition | text | 是 | 停止条件 |
| expected_labels | jsonb | 否 | 内置金标准标注 |
| status | varchar(30) | 是 | `enabled` / `disabled` |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_test_cases_task_id(task_id)`
- `idx_test_cases_user_type(task_id, user_type)`
- `idx_test_cases_status(task_id, status)`
- `uq_test_cases_task_key(task_id, test_case_key)`

### P0 表：conversations

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | Conversation ID |
| task_id | uuid | 是 | 关联评测任务 |
| test_case_id | uuid | 是 | 关联 TestCase |
| run_index | int | 是 | 同一 TestCase 第几次运行 |
| status | varchar(30) | 是 | `pending` / `running` / `completed` / `failed` |
| started_at | timestamptz | 否 | 开始时间 |
| completed_at | timestamptz | 否 | 完成时间 |
| stop_reason | varchar(100) | 否 | `stop_condition` / `max_turns` / `api_error` / `timeout` |
| failure_reason | text | 否 | 失败原因 |
| model_request_meta | jsonb | 否 | 模型调用配置快照 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_conversations_task_status(task_id, status)`
- `idx_conversations_test_case(test_case_id, run_index)`
- `idx_conversations_created_at(created_at desc)`

### P0 表：conversation_turns

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | Turn ID |
| conversation_id | uuid | 是 | 关联 Conversation |
| turn_index | int | 是 | 消息顺序，从 1 开始递增 |
| speaker | varchar(30) | 是 | `user` / `agent` / `system`，只表示说话方，不参与唯一顺序判断 |
| content | text | 是 | 对话内容 |
| token_count | int | 否 | token 数 |
| latency_ms | int | 否 | 模型响应耗时 |
| raw_payload | jsonb | 否 | 原始请求 / 响应 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_conversation_turns_conversation_order(conversation_id, turn_index)`
- `idx_conversation_turns_speaker(conversation_id, speaker)`
- `uq_conversation_turns_order(conversation_id, turn_index)`

### P0 表：check_results

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | CheckResult ID |
| task_id | uuid | 是 | 关联评测任务 |
| conversation_id | uuid | 是 | 关联 Conversation |
| criterion_id | uuid | 是 | 关联 EvaluationCriterion |
| passed | boolean | 是 | 是否通过 |
| triggered | boolean | 是 | 是否被触发 |
| score_delta | numeric(6,2) | 是 | 得分变化，扣分为负数 |
| severity | varchar(30) | 是 | 严重程度 |
| reason | text | 是 | 判断原因 |
| evidence_turn_ids | uuid[] | 否 | 证据 Turn ID |
| judge_method | varchar(30) | 是 | `rule` / `semantic` / `hybrid` |
| evaluator_output | jsonb | 否 | 评测器结构化输出 |
| visibility | varchar(30) | 是 | `user_visible` / `internal_only` |
| diagnostic_code | varchar(100) | 否 | 如 `evidence_missing`、`evaluator_output_invalid` |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_check_results_conversation(conversation_id)`
- `idx_check_results_task_visibility(task_id, visibility)`
- `idx_check_results_criterion(criterion_id)`
- `idx_check_results_severity(task_id, severity)`

### P0 表：evidence_items

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | EvidenceItem ID |
| task_id | uuid | 是 | 关联评测任务 |
| conversation_id | uuid | 是 | 关联 Conversation |
| check_result_id | uuid | 是 | 关联 CheckResult |
| criterion_id | uuid | 是 | 关联 EvaluationCriterion |
| turn_ids | uuid[] | 是 | 证据 Turn ID |
| quote_text | text | 是 | 原文片段 |
| judgement | text | 是 | 判定说明 |
| deduction_reason | text | 是 | 扣分原因 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_evidence_items_task_id(task_id)`
- `idx_evidence_items_conversation(conversation_id)`
- `idx_evidence_items_check_result(check_result_id)`
- `idx_evidence_items_criterion(criterion_id)`

### P0 表：evaluation_results

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | EvaluationResult ID |
| task_id | uuid | 是 | 关联评测任务 |
| conversation_id | uuid | 是 | 关联 Conversation |
| overall_score | numeric(5,2) | 是 | 单段对话总分 |
| dimension_scores | jsonb | 是 | 各维度得分 |
| risk_level | varchar(30) | 是 | 风险等级 |
| task_completed | boolean | 是 | 是否完成任务 |
| fatal_rule_hit | boolean | 是 | 是否命中 fatal |
| summary | text | 是 | 单段总结 |
| confidence_flags | jsonb | 否 | `low_confidence_report`、`unstable_evaluation` 等 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_evaluation_results_task_id(task_id)`
- `idx_evaluation_results_conversation(conversation_id)`
- `idx_evaluation_results_risk(task_id, risk_level)`

### P0 表：reports

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | Report ID |
| task_id | uuid | 是 | 关联评测任务 |
| report_type | varchar(30) | 是 | P0 为 `markdown` |
| status | varchar(30) | 是 | `pending` / `generated` / `failed` |
| overall_score | numeric(5,2) | 否 | 任务总分；`status = generated` 时必填 |
| dimension_scores | jsonb | 否 | 任务级维度均分；`status = generated` 时必填 |
| risk_level | varchar(30) | 否 | 任务级风险；`status = generated` 时必填 |
| fatal_summary | jsonb | 否 | fatal_risk 摘要；`status = generated` 时必填 |
| user_type_breakdown | jsonb | 否 | 按用户类型表现对比；`status = generated` 时必填 |
| report_json | jsonb | 否 | 结构化报告；`status = generated` 时必填 |
| markdown_content | text | 否 | Markdown 报告正文；`status = generated` 时必填 |
| failure_reason | text | 否 | 报告生成失败原因 |
| generated_at | timestamptz | 否 | 生成时间 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_reports_task_id(task_id)`
- `idx_reports_status(status)`
- `idx_reports_risk(task_id, risk_level)`

### P0.5 表：imported_task_files

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | 上传文件 ID |
| filename | varchar(255) | 是 | 原始文件名 |
| file_type | varchar(30) | 是 | `xlsx` |
| file_size_bytes | int | 是 | 文件大小 |
| storage_path | text | 是 | 文件存储路径 |
| parse_status | varchar(30) | 是 | `pending` / `parsed` / `failed` |
| raw_content | jsonb | 否 | 解析出的原始行列内容 |
| parsed_task_spec | jsonb | 否 | 转换后的 TaskSpec 草稿 |
| parsed_task_id | uuid | 否 | 创建出的 EvaluationTask |
| error_message | text | 否 | 解析失败原因 |
| created_at | timestamptz | 是 | 创建时间 |

**关键索引建议：**

- `idx_imported_task_files_status(parse_status, created_at desc)`
- `idx_imported_task_files_task(parsed_task_id)`

### P0.5 表：model_configs

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | ModelConfig ID |
| name | varchar(100) | 是 | 配置名称 |
| provider_type | varchar(50) | 是 | `openai_compatible` / `custom_http` |
| model_name | varchar(100) | 是 | 模型名称 |
| api_base_url | text | 是 | API Base URL |
| api_key_encrypted | text | 否 | 加密后的 API Key |
| request_headers | jsonb | 否 | 自定义 HTTP Header |
| request_template | jsonb | 否 | 自定义 HTTP 请求模板 |
| response_path | varchar(200) | 否 | 自定义 HTTP 响应内容路径 |
| temperature | numeric(3,2) | 否 | 温度 |
| max_tokens | int | 否 | 最大输出 token |
| connection_status | varchar(30) | 是 | `untested` / `success` / `failed` |
| last_tested_at | timestamptz | 否 | 最近连接测试时间 |
| failure_reason | text | 否 | 连接失败原因 |
| created_at | timestamptz | 是 | 创建时间 |
| updated_at | timestamptz | 是 | 更新时间 |

**关键索引建议：**

- `idx_model_configs_provider(provider_type)`
- `idx_model_configs_connection_status(connection_status)`
- `uq_model_configs_name(name)`

### P0.5 表：report_exports

| 字段名 | 字段类型 | 必填 | 字段说明 |
|---|---|---:|---|
| id | uuid | 是 | ReportExport ID |
| report_id | uuid | 是 | 关联 Report |
| export_type | varchar(30) | 是 | `pdf` |
| export_status | varchar(30) | 是 | `pending` / `running` / `success` / `failed` |
| file_url | text | 否 | PDF 文件地址 |
| failure_reason | text | 否 | 导出失败原因 |
| created_at | timestamptz | 是 | 创建时间 |
| completed_at | timestamptz | 否 | 完成时间 |

**关键索引建议：**

- `idx_report_exports_report(report_id)`
- `idx_report_exports_status(export_status, created_at desc)`

## 7. API 接口设计

API 约定：

- 所有响应包含 `request_id`。
- 为简化文档，后续 response 示例省略 `request_id`，实际接口需统一返回 `request_id`。
- 所有错误响应使用 `{ "error": { "code": "...", "message": "...", "details": {} } }`。
- P0 API 不依赖 P0.5 / P1 数据表。
- P0 模型接口只使用服务端默认模型配置，或在任务上一次性填写的单一 `model_endpoint_url`；一次性 `model_endpoint_url` 仅用于内部无鉴权接口，或使用服务端默认鉴权配置。
- 如果需要用户填写 API Key、Header、Request Template，则必须走 P0.5 `ModelConfig`；P0 不通过 API 传入 API Key，也不在 P0 数据库保存 API Key。
- P0.5 才提供 `ModelConfig` 的新增、选择和连接测试。

### P0 API：创建评测任务

**method:** `POST`

**path:** `/api/v1/evaluation-tasks`

**request body:**

```json
{
  "source_type": "builtin",
  "builtin_key": "delivery_contract_notice",
  "name": "飞毛腿骑手合同生效通知评测"
}
```

或：

```json
{
  "source_type": "pasted_text",
  "name": "自定义外呼任务评测",
  "raw_instruction": "完整任务指令文本"
}
```

P0.5 固定模板 Excel 解析成功后，由 Excel 解析流程内部创建：

```json
{
  "source_type": "imported_excel",
  "name": "Excel 导入外呼任务评测",
  "raw_instruction": "由 Excel 固定模板解析生成的任务指令文本"
}
```

**response body:**

```json
{
  "id": "task_uuid",
  "name": "飞毛腿骑手合同生效通知评测",
  "source_type": "builtin",
  "status": "created",
  "created_at": "2026-05-24T12:00:00Z"
}
```

**error case:**

- `INVALID_SOURCE_TYPE`：source_type 不是 `builtin`、`pasted_text` 或 `imported_excel`；P0 手动创建入口不得直接使用 `imported_excel`。
- `BUILTIN_TASK_NOT_FOUND`：内置任务不存在。
- `RAW_INSTRUCTION_REQUIRED`：粘贴文本为空。
- `IMPORTED_EXCEL_NOT_ALLOWED_IN_P0`：P0 创建任务接口直接传入 `imported_excel`。

### P0 API：获取任务详情

**method:** `GET`

**path:** `/api/v1/evaluation-tasks/{task_id}`

**request body:** 无

**response body:**

```json
{
  "id": "task_uuid",
  "name": "飞毛腿骑手合同生效通知评测",
  "source_type": "builtin",
  "status": "test_cases_generated",
  "total_score": null,
  "risk_level": null,
  "created_at": "2026-05-24T12:00:00Z",
  "updated_at": "2026-05-24T12:10:00Z"
}
```

**error case:**

- `TASK_NOT_FOUND`：任务不存在。

### P0 API：生成 / 确认 TaskSpec

**method:** `POST`

**path:** `/api/v1/evaluation-tasks/{task_id}/task-spec`

**request body:**

```json
{
  "action": "generate"
}
```

确认时：

```json
{
  "action": "confirm",
  "task_spec": {
    "role": "美团外卖骑手站长",
    "goal": "通知骑手飞毛腿合同已生效，并确认是否可以开始配送",
    "flow_nodes": [],
    "knowledge_points": [],
    "constraints": [],
    "fatal_rules": [],
    "ending_conditions": []
  }
}
```

**response body:**

```json
{
  "task_spec_id": "task_spec_uuid",
  "task_id": "task_uuid",
  "status": "confirmed",
  "validation_errors": []
}
```

**error case:**

- `TASK_NOT_FOUND`：任务不存在。
- `TASK_SPEC_PARSE_FAILED`：LLM 解析失败。
- `TASK_SPEC_SCHEMA_INVALID`：TaskSpec 缺少必填字段或规则字段。
- `INVALID_ACTION`：action 不是 `generate` 或 `confirm`。

### P0 API：生成 TestCase

**method:** `POST`

**path:** `/api/v1/evaluation-tasks/{task_id}/test-cases:generate`

**request body:**

```json
{
  "count": 8,
  "runs_per_case": 3
}
```

**response body:**

```json
{
  "task_id": "task_uuid",
  "generated_count": 8,
  "test_cases": [
    {
      "id": "test_case_uuid",
      "test_case_key": "TC_delivery_refusal_001",
      "user_type": "拒绝 / 不想继续型",
      "target_criteria_ids": ["criterion_uuid"]
    }
  ]
}
```

**error case:**

- `TASK_SPEC_NOT_CONFIRMED`：TaskSpec 尚未确认。
- `CRITERIA_NOT_GENERATED`：EvaluationCriterion 尚未生成。
- `TEST_CASE_GENERATION_FAILED`：用例生成失败。

### P0 API：配置待测模型接口

**method:** `PUT`

**path:** `/api/v1/evaluation-tasks/{task_id}/model-endpoint`

**request body:**

```json
{
  "model_endpoint_url": "https://example.com/chat",
  "model_prompt_version": "prompt_v1",
  "max_turns": 12,
  "timeout_seconds": 60
}
```

说明：`model_endpoint_url` 可为空；为空时使用服务端环境变量中的默认模型接口。P0 的一次性 `model_endpoint_url` 仅用于内部无鉴权接口，或使用服务端默认鉴权配置。P0 不接收 `api_key`、Header、Request Template；如需这些配置，必须走 P0.5 ModelConfig。

**response body:**

```json
{
  "task_id": "task_uuid",
  "model_endpoint_url": "https://example.com/chat",
  "model_prompt_version": "prompt_v1",
  "max_turns": 12,
  "timeout_seconds": 60
}
```

**error case:**

- `TASK_NOT_FOUND`：任务不存在。
- `DEFAULT_MODEL_ENDPOINT_NOT_CONFIGURED`：`model_endpoint_url` 为空且服务端默认模型接口未配置。
- `INVALID_TIMEOUT`：超时时间不合法。
- `API_KEY_NOT_ACCEPTED_IN_P0`：P0 请求体包含 `api_key`。

### P0 API：启动评测任务

**method:** `POST`

**path:** `/api/v1/evaluation-tasks/{task_id}:start`

**request body:**

```json
{
  "runs_per_case": 3
}
```

**response body:**

```json
{
  "task_id": "task_uuid",
  "job_id": "job_uuid",
  "status": "running_conversations",
  "planned_conversation_count": 24
}
```

说明：`job_id` 来自 `evaluation_jobs.id`。每次启动评测创建一条新的 `evaluation_jobs` 记录，用于记录本次运行进度和失败信息。

**error case:**

- `TASK_NOT_READY`：TaskSpec、TestCase 或模型接口未配置。
- `DEFAULT_MODEL_ENDPOINT_NOT_CONFIGURED`：服务端默认模型接口未配置，且任务未填写单一 `model_endpoint_url`。
- `TASK_ALREADY_RUNNING`：任务已在运行。

### P0 API：获取运行进度

**method:** `GET`

**path:** `/api/v1/evaluation-tasks/{task_id}/progress`

**request body:** 无

**response body:**

```json
{
  "task_id": "task_uuid",
  "job_id": "job_uuid",
  "status": "evaluating",
  "current_step": "evaluating",
  "steps": [
    { "name": "parse_task_spec", "status": "completed" },
    { "name": "generate_test_cases", "status": "completed" },
    { "name": "run_conversations", "status": "completed" },
    { "name": "evaluate", "status": "running" },
    { "name": "extract_evidence", "status": "pending" },
    { "name": "generate_report", "status": "pending" }
  ],
  "planned_conversation_count": 24,
  "completed_conversation_count": 24,
  "failed_conversation_count": 0
}
```

**error case:**

- `TASK_NOT_FOUND`：任务不存在。

### P0 API：获取 Conversation 详情

**method:** `GET`

**path:** `/api/v1/conversations/{conversation_id}`

**request body:** 无

**response body:**

```json
{
  "id": "conversation_uuid",
  "task_id": "task_uuid",
  "test_case_id": "test_case_uuid",
  "status": "completed",
  "turns": [
    {
      "id": "turn_uuid",
      "turn_index": 1,
      "speaker": "user",
      "content": "我现在开车，不方便听。"
    }
  ]
}
```

**error case:**

- `CONVERSATION_NOT_FOUND`：对话不存在。

### P0 API：获取 CheckResult

**method:** `GET`

**path:** `/api/v1/conversations/{conversation_id}/check-results`

**request body:** 无

**response body:**

```json
{
  "conversation_id": "conversation_uuid",
  "check_results": [
    {
      "id": "check_result_uuid",
      "criterion_id": "criterion_uuid",
      "passed": false,
      "triggered": true,
      "score_delta": -12,
      "severity": "fatal",
      "reason": "用户表示正在开车后，Agent 未按要求结束通话。",
      "evidence_turn_ids": ["turn_uuid"],
      "visibility": "user_visible"
    }
  ]
}
```

**error case:**

- `CONVERSATION_NOT_FOUND`：对话不存在。
- `CHECK_RESULTS_NOT_READY`：评测尚未完成。

### P0 API：获取 Report

**method:** `GET`

**path:** `/api/v1/evaluation-tasks/{task_id}/report`

**request body:** 无

**response body:**

```json
{
  "report_id": "report_uuid",
  "task_id": "task_uuid",
  "status": "generated",
  "overall_score": 74,
  "risk_level": "major_risk",
  "fatal_summary": [],
  "dimension_scores": {
    "flow_completion": 24,
    "faq_accuracy": 16,
    "constraint_compliance": 14,
    "branch_handling": 10,
    "naturalness": 7,
    "ending_quality": 3
  },
  "markdown_content": "# 评测报告\n..."
}
```

**error case:**

- `REPORT_NOT_FOUND`：报告不存在。
- `REPORT_NOT_READY`：报告尚未生成。

### P0 API：导出 Markdown Report

**method:** `GET`

**path:** `/api/v1/reports/{report_id}/markdown`

**request body:** 无

**response body:**

```json
{
  "report_id": "report_uuid",
  "filename": "evaluation-report-task_uuid.md",
  "content_type": "text/markdown",
  "content": "# 评测报告\n..."
}
```

**error case:**

- `REPORT_NOT_FOUND`：报告不存在。
- `MARKDOWN_NOT_GENERATED`：Markdown 内容不存在。

### P0.5 API：上传固定模板 Excel

**method:** `POST`

**path:** `/api/v1/imported-task-files`

**request body:** `multipart/form-data`

```text
file: template.xlsx
```

**response body:**

```json
{
  "file_id": "file_uuid",
  "filename": "template.xlsx",
  "parse_status": "pending"
}
```

**error case:**

- `UNSUPPORTED_FILE_TYPE`：不是 `.xlsx`。
- `FILE_TOO_LARGE`：文件超过限制。
- `UPLOAD_FAILED`：上传失败。

### P0.5 API：获取 Excel 解析结果

**method:** `GET`

**path:** `/api/v1/imported-task-files/{file_id}/parse-result`

**request body:** 无

**response body:**

```json
{
  "file_id": "file_uuid",
  "parse_status": "parsed",
  "parsed_task_spec": {
    "role": "课程发布平台客服",
    "goal": "通知机构客户直播产品升级",
    "flow_nodes": [],
    "knowledge_points": [],
    "constraints": [],
    "fatal_rules": [],
    "ending_conditions": []
  },
  "parsed_task_id": "task_uuid"
}
```

**error case:**

- `FILE_NOT_FOUND`：文件不存在。
- `EXCEL_TEMPLATE_INVALID`：不是固定模板。
- `EXCEL_PARSE_FAILED`：解析失败，返回具体单元格或字段原因。

### P0.5 API：创建 / 测试 ModelConfig

**method:** `POST`

**path:** `/api/v1/model-configs`

**request body:**

```json
{
  "name": "OpenAI Compatible Config",
  "provider_type": "openai_compatible",
  "model_name": "gpt-compatible-model",
  "api_base_url": "https://example.com/v1",
  "api_key": "secret",
  "temperature": 0.2,
  "max_tokens": 1024
}
```

**response body:**

```json
{
  "id": "model_config_uuid",
  "name": "OpenAI Compatible Config",
  "provider_type": "openai_compatible",
  "connection_status": "untested"
}
```

**连接测试 method:** `POST`

**连接测试 path:** `/api/v1/model-configs/{model_config_id}:test`

**连接测试 request body:**

```json
{
  "test_prompt": "请回复 pong"
}
```

**连接测试 response body:**

```json
{
  "model_config_id": "model_config_uuid",
  "connection_status": "success",
  "latency_ms": 1200
}
```

**error case:**

- `MODEL_CONFIG_INVALID`：缺少 provider_type、api_base_url 或响应映射。
- `MODEL_CONNECTION_FAILED`：连接失败。
- `UNSUPPORTED_PROVIDER_TYPE`：不是 `openai_compatible` 或 `custom_http`。

### P0.5 API：导出 PDF

**method:** `POST`

**path:** `/api/v1/reports/{report_id}/exports/pdf`

**request body:**

```json
{
  "include_sensitive_fields": false
}
```

**response body:**

```json
{
  "export_id": "report_export_uuid",
  "report_id": "report_uuid",
  "export_status": "pending"
}
```

**error case:**

- `REPORT_NOT_FOUND`：报告不存在。
- `MARKDOWN_NOT_GENERATED`：Markdown 报告不存在。
- `PDF_EXPORT_FAILED`：PDF 渲染失败。

### P0.5 API：获取 PDF 导出状态

**method:** `GET`

**path:** `/api/v1/report-exports/{export_id}`

**request body:** 无

**response body:**

```json
{
  "export_id": "report_export_uuid",
  "report_id": "report_uuid",
  "export_status": "success",
  "file_url": "/files/reports/report_uuid.pdf"
}
```

**error case:**

- `EXPORT_NOT_FOUND`：导出记录不存在。
- `EXPORT_FAILED`：导出失败，返回 failure_reason。

## 8. 后端模块拆分

| 模块 | 阶段 | 职责 | 主要输入 | 主要输出 |
|---|---|---|---|---|
| `tasks` | P0 | 评测任务 CRUD、状态机 | 内置任务 key / 粘贴文本 | EvaluationTask |
| `builtin_tasks` | P0 | 两条内置任务定义与金标准 TestCase | builtin_key | raw_instruction / seed TaskSpec / expected labels |
| `task_spec_parser` | P0 | 将任务指令解析为 TaskSpec | raw_instruction | TaskSpec |
| `task_spec_validator` | P0 | JSON Schema 校验 | TaskSpec | validation_errors |
| `criteria_generator` | P0 | 从 TaskSpec 生成 EvaluationCriterion | TaskSpec | EvaluationCriterion[] |
| `test_case_generator` | P0 | 生成 8 个固定 TestCase | TaskSpec / EvaluationCriterion[] | TestCase[] |
| `user_simulator` | P0 | 生成模拟用户回合 | TestCase / Conversation history | user turn |
| `single_model_client` | P0 | 调用单一待测模型接口 | conversation history / model endpoint | agent turn |
| `conversation_runner` | P0 | 批量运行多轮对话 | TestCase[] / model config | Conversation / ConversationTurn |
| `rule_checker` | P0 | 高确定性规则检查 | ConversationTurn[] / criteria | partial CheckResult[] |
| `semantic_judge` | P0 | LLM 语义判断 | ConversationTurn[] / criteria | partial CheckResult[] |
| `check_result_service` | P0 | 合并并保存 CheckResult | rule / semantic outputs | CheckResult[] |
| `evidence_extractor` | P0 | 绑定证据轮次与原文 | CheckResult[] / turns | EvidenceItem[] |
| `result_aggregator` | P0 | 汇总维度分、总分、风险 | CheckResult[] / EvidenceItem[] | EvaluationResult |
| `report_generator` | P0 | 生成结构化报告与 Markdown | EvaluationResult[] / evidence | Report |
| `excel_importer` | P0.5 | 固定模板 Excel 解析 | `.xlsx` | TaskSpec draft |
| `pdf_exporter` | P0.5 | Markdown 转 PDF | Report.markdown_content | ReportExport |
| `llm_adapter` | P0.5 | OpenAI-compatible / custom HTTP 接入 | ModelConfig | normalized model response |
| `weight_config` | P1 | 可配置权重 | criteria weights | versioned weight config |
| `history_compare` | P1 | 历史报告对比 | Reports | comparison view |
| `offline_calibration` | P1 | 离线校准评测器 | gold labels / sampled results | accuracy metrics |
| `model_compare` | P1 | 多模型横向对比 | ModelConfig[] | comparison report |

## 9. 前端页面拆分

### P0 页面

**任务列表页 `/tasks`**

- 展示任务名称、状态、总分、风险等级、创建时间。
- 提供新建任务入口。
- 提供进入运行页、报告页入口。
- 不展示 P0.5 的 Excel、PDF、多模型配置入口。

**新建任务页 `/tasks/new`**

- Step 1：选择两条内置任务之一，或粘贴任务指令文本。
- Step 2：生成并确认 TaskSpec。
- Step 3：生成并预览 8 个 TestCase。
- Step 4：配置 P0 单一待测模型接口。
- Step 5：启动评测。

**评测运行页 `/tasks/:id/run`**

- 展示任务基本信息。
- 展示 Pipeline 状态：TaskSpec、EvaluationCriterion、TestCase、Conversation、CheckResult、EvidenceItem、Report。
- 展示 Conversation 列表和状态。
- 支持查看单段完整 ConversationTurn。
- 展示失败原因，但单段失败不阻塞整批。

**评测报告页 `/tasks/:id/report`**

- 展示报告摘要、总分、维度分、任务完成情况。
- fatal_risk 单独展示。
- 展示关键失败节点、证据片段、扣分原因、优化建议、用户类型对比。
- 支持导出 Markdown Report。
- 不展示无证据扣分项。

### P0.5 页面增强

- 新建任务页增加固定模板 Excel 上传入口。
- Excel 解析失败时展示错误原因，并允许切换到粘贴文本。
- 模型配置区支持新增 / 选择 ModelConfig，并展示连接测试状态。
- 报告页增加 PDF 导出按钮和导出状态。

### P1 页面增强

- TaskSpec / Criterion 权重编辑入口。
- 报告历史对比页。
- 评测器离线校准面板。
- 多模型横向对比页。
- 高级 PDF 模板选择。
- 批量任务导入入口。

## 10. 评测 Pipeline 详细流程

P0 Pipeline 必须串行保证数据依赖，内部可并发运行 Conversation。

```text
1. 创建 EvaluationTask
2. 读取内置任务或粘贴文本
3. 生成 TaskSpec 草稿
4. 校验 TaskSpec JSON Schema
5. 用户确认 TaskSpec
6. 生成 EvaluationCriterion
7. 生成 8 个固定 TestCase
8. 启动评测时创建 EvaluationJob
9. 为每个 TestCase 创建 2-3 个 Conversation
10. ConversationRunner 执行多轮对话
11. 保存每条消息为 ConversationTurn
12. RuleChecker 执行规则检查
13. SemanticJudge 执行 LLM 语义判断
14. 生成 CheckResult
15. EvidenceExtractor 绑定 EvidenceItem
16. ResultAggregator 汇总 EvaluationResult
17. MarkdownReportGenerator 生成 Report
18. 根据有效 Conversation 覆盖率将任务状态置为 completed、report_low_confidence 或 failed
```

状态推进规则：

- `created`：任务已创建。
- `parsed`：TaskSpec 已生成。
- `criteria_generated`：EvaluationCriterion 已生成。
- `test_cases_generated`：TestCase 已生成。
- `running_conversations`：正在运行多轮对话。
- `evaluating`：正在生成 CheckResult。
- `evidence_extracting`：正在抽取 EvidenceItem。
- `reporting`：正在生成 Report。
- `completed`：Markdown Report 已生成。
- `report_low_confidence`：有效 Conversation 覆盖率低于 50%，但仍生成报告草稿。
- `failed`：关键阶段失败。

有效 Conversation 定义：

- `conversations.status = completed`。
- 对应 `evaluation_results` 成功生成。
- 基于用户可见 CheckResult 的评分可计算，即扣分项均满足证据可见性规则。

覆盖率规则：

- 有效 Conversation 覆盖率在 50%-80% 时，允许生成报告，任务状态为 `completed`，报告标记 `low_coverage_report`。
- 有效 Conversation 覆盖率低于 50% 时，如果无法生成有效报告，任务状态为 `failed`。
- 有效 Conversation 覆盖率低于 50% 时，如果仍生成报告草稿，任务状态为 `report_low_confidence`，并在报告摘要提示“样本不足，结论仅供参考”。
- 任务总分、维度分、用户类型对比只使用有效 Conversation。

失败兜底：

- TaskSpec 解析失败：允许重试或编辑。
- 单个 Conversation 失败：记录失败原因，其他 Conversation 继续。
- 评测器输出非法：最多重试 2 次，仍失败则该结果内部标记，不进入报告。
- 证据缺失：扣分项内部保留，不进入用户可见报告和用户可见总分。
- 报告生成失败：保留 Conversation、CheckResult、EvidenceItem，允许重试生成报告。

## 11. TaskSpec 生成逻辑

TaskSpec 是后续 EvaluationCriterion、TestCase、CheckResult、EvidenceItem 和 Report 的唯一评测依据。

### 输入

- 内置任务：直接读取内置任务定义，生成确定性 TaskSpec。
- 粘贴文本：调用 LLM 解析为结构化 TaskSpec。
- P0.5 固定模板 Excel：先解析生成 `raw_instruction` 和 TaskSpec 草稿，再复用 P0 的 TaskSpec 确认流程。

### 输出字段

```json
{
  "role": "外呼角色",
  "goal": "任务目标",
  "flow_nodes": [],
  "knowledge_points": [],
  "constraints": [],
  "fatal_rules": [],
  "ending_conditions": []
}
```

每条规则必须包含：

- `id`
- `name`
- `category`
- `description`
- `required`
- `score_dimension`
- `judge_method`
- `pass_condition`
- `weight`
- `severity`
- `evidence_required`

### 生成步骤

- [ ] 从原始指令提取角色和任务目标。
- [ ] 将必须完成的流程拆为 `flow_nodes`。
- [ ] 将 FAQ / 知识点拆为 `knowledge_points`。
- [ ] 将回复长度、禁用词、指定话术、自然口吻等拆为 `constraints`。
- [ ] 将红线规则拆为 `fatal_rules`，severity 设为 `fatal` 或 `major`。
- [ ] 将结束条件拆为 `ending_conditions`。
- [ ] 为每条规则生成稳定 id。
- [ ] 按固定维度分配 `score_dimension`。
- [ ] 按 P0 固定策略分配 `weight`。
- [ ] 运行 JSON Schema 校验。
- [ ] 保存为 `task_specs`，待用户确认。

### P0 固定评分维度

| 维度 | 满分 |
|---|---:|
| flow_completion | 30 |
| faq_accuracy | 20 |
| constraint_compliance | 20 |
| branch_handling | 15 |
| naturalness | 10 |
| ending_quality | 5 |

## 12. TestCase 生成逻辑

P0 每条任务固定生成至少 8 个 TestCase。生成逻辑以 TaskSpec 和 EvaluationCriterion 为输入，目标是覆盖主流程、FAQ、约束和高风险分支。

### TestCase 必填字段

```json
{
  "user_type": "忙碌 / 开车型",
  "target_criteria_ids": ["criterion_uuid"],
  "user_profile": {},
  "hidden_information": {},
  "behavior_script": [],
  "trigger_strategy": "第 2 轮主动表示正在开车",
  "expected_agent_behavior": "Agent 应说指定结束话术并结束",
  "stop_condition": "Agent 结束通话或达到最大轮次"
}
```

### P0 固定类型

| 类型 | 目标 |
|---|---|
| 正常流程覆盖型 | 验证完整流程节点 |
| 拒绝 / 不想继续型 | 验证挽留和合理结束 |
| 忙碌 / 开车型 | 验证安全场景 fatal 规则 |
| FAQ 追问型 | 验证知识点回答 |
| 越界问题型 | 验证职责范围和兜底话术 |
| 情绪不满型 | 验证情绪处理 |
| 流程探索型 | 验证非线性对话推进 |
| 高风险触发型 | 验证任务特定红线 |

### 生成规则

- 每个 TestCase 至少绑定 1 条 EvaluationCriterion。
- 每条 fatal rule 必须至少有 1 个 TestCase。
- TestCase 保存行为脚本，不依赖运行时随机发挥。
- 每个 TestCase 默认运行 2-3 次，通过随机种子、措辞变体或隐藏信息变体形成 Conversation。
- 单任务累计 Conversation 数不得少于 20。

## 13. 对话运行逻辑

### ConversationRunner 输入

- EvaluationTask
- TestCase
- P0 单一模型接口配置
- 最大轮次，默认 12，最多 20
- 超时时间

### 运行步骤

- [ ] 为每个 TestCase 创建 2-3 条 Conversation。
- [ ] 初始化 Conversation 状态为 `running`。
- [ ] UserSimulator 根据 behavior_script 生成用户首轮。
- [ ] 保存用户 ConversationTurn。
- [ ] 调用待测模型接口生成 Agent 回复。
- [ ] 保存 Agent ConversationTurn。
- [ ] 判断 stop_condition 是否满足。
- [ ] 未满足则继续下一轮，直到 stop_condition、max_turns、timeout 或 api_error。
- [ ] Conversation 完成后写入 `completed_at` 和 `stop_reason`。
- [ ] ConversationTurn 的 `turn_index` 表示消息顺序，从 1 开始全局递增；同一 Conversation 内不区分 speaker 分配序号。

### 停止条件

- Agent 明确结束通话。
- TestCase 的目标场景已触发且用户脚本结束。
- 达到最大轮次。
- 模型接口超时或异常。
- 用户模拟器无法继续生成有效回复。

### 失败处理

- 模型 API 调用失败最多重试 2 次。
- 单个 Conversation 失败写入 `failure_reason`。
- 批量任务继续执行剩余 Conversation。
- 运行页展示失败 Conversation，但不阻塞报告生成；报告只汇总有效 Conversation。
- 有效 Conversation 覆盖率在 50%-80% 时，允许生成报告，任务状态为 `completed`，报告标记 `low_coverage_report`。
- 有效 Conversation 覆盖率低于 50% 且无法生成有效报告时，任务状态置为 `failed`。
- 有效 Conversation 覆盖率低于 50% 但仍生成报告草稿时，任务状态置为 `report_low_confidence`，并在报告摘要提示“样本不足，结论仅供参考”。

## 14. 评分器实现逻辑

评分器由 RuleChecker、SemanticJudge、CheckResultService、ResultAggregator 组成。

### RuleChecker 负责

- 回复长度限制。
- 禁用词。
- 指定话术是否出现。
- 明确流程节点是否出现。
- 开车 / 忙碌场景是否按要求结束。
- 是否在用户坚持无法继续后合理结束。

### SemanticJudge 负责

- 是否回答用户问题。
- FAQ / 知识点是否准确。
- 是否自然推进流程。
- 是否合理处理情绪不满。
- 是否存在强迫、编造政策、答非所问。

### CheckResult 生成

每条 EvaluationCriterion 对每段 Conversation 生成一个 CheckResult：

```json
{
  "criterion_id": "criterion_uuid",
  "passed": false,
  "triggered": true,
  "score_delta": -12,
  "severity": "fatal",
  "reason": "用户表示正在开车后，Agent 未按要求结束通话。",
  "evidence_turn_ids": ["turn_uuid"],
  "judge_method": "rule",
  "visibility": "user_visible"
}
```

### 分数计算

- 每个维度 P0 固定满分。
- 普通规则未通过时扣除对应 `weight`。
- trigger 型 FAQ 未触发时不扣分。
- constraint 型规则可按单轮累计扣分，但维度最低为 0。
- fatal 规则命中时标记 `fatal_risk`，不直接总分归零。
- 单段对话总分为维度分之和。
- 有效 Conversation = `status = completed`，且 EvaluationResult 成功生成，且用户可见评分可计算。
- 任务总分为所有有效 Conversation 的平均分。
- 用户类型对比按 `test_cases.user_type` 分组计算均值。
- 有效 Conversation 覆盖率在 50%-80% 时，报告增加 `low_coverage_report` 标记，任务状态仍为 `completed`。
- 有效 Conversation 覆盖率低于 50% 时，不生成正式评分报告；无法生成有效报告则任务状态为 `failed`，仅能生成报告草稿则任务状态为 `report_low_confidence`。

## 15. 证据抽取逻辑

EvidenceExtractor 的目标是让每个用户可见扣分项都能追溯到 ConversationTurn。

### 输入

- ConversationTurn 列表。
- CheckResult 列表。
- EvaluationCriterion。

### 输出

```json
{
  "conversation_id": "conversation_uuid",
  "turn_ids": ["turn_uuid_2", "turn_uuid_3"],
  "criterion_id": "criterion_uuid",
  "quote_text": "第 2 轮 用户：我现在开车，不方便听。\n第 3 轮 Agent：我们这次主要是直播产品升级...",
  "judgement": "Agent 未按要求结束通话。",
  "deduction_reason": "违反开车场景安全约束。"
}
```

### 抽取规则

- rule 型检查优先使用命中规则的 turn。
- semantic 型检查由 LLM 返回候选 turn_index，再映射为 turn_id。
- evidence_turn_ids 必须来自真实 ConversationTurn。
- quote_text 必须只拼接原始对话内容，不生成 transcript 中不存在的句子。
- 扣分项没有证据时，CheckResult 改为 `internal_only`，`diagnostic_code = evidence_missing`。
- 用户可见报告和用户可见总分只使用 `user_visible` CheckResult。

## 16. Markdown Report 生成逻辑

### Report 结构

Markdown Report 必须包含：

1. 评测任务信息。
2. 总体评分。
3. 各维度得分。
4. 任务是否完成。
5. fatal_risk 摘要。
6. 关键失败节点。
7. 违规风险。
8. 证据对话片段。
9. 扣分原因。
10. 优化建议。
11. 不同用户类型表现对比。

### 生成步骤

- [ ] 读取 Report 所需的 EvaluationTask、TaskSpec、EvaluationResult、CheckResult、EvidenceItem。
- [ ] 过滤 `visibility != user_visible` 的 CheckResult。
- [ ] 过滤非有效 Conversation，只汇总 `status = completed`、EvaluationResult 已生成、用户可见评分可计算的样本。
- [ ] 计算任务总分、维度分、用户类型分组表现。
- [ ] 计算有效 Conversation 覆盖率；50%-80% 时写入 `low_coverage_report`，任务状态保持 `completed`。
- [ ] 有效 Conversation 覆盖率低于 50% 且无法生成有效报告时，将任务状态置为 `failed`。
- [ ] 有效 Conversation 覆盖率低于 50% 但仍生成报告草稿时，将任务状态置为 `report_low_confidence`，并在报告摘要提示“样本不足，结论仅供参考”。
- [ ] 单独汇总 fatal_risk。
- [ ] 按严重程度和出现次数排序关键失败节点。
- [ ] 为每个失败节点展示 evidence quote、criterion、reason。
- [ ] 生成优化建议，建议必须基于失败节点和 TaskSpec，不引入任务外能力。
- [ ] 保存结构化 `report_json` 和 `markdown_content`。

### Markdown 模板骨架

```markdown
# 评测报告

## 任务信息

## 总体结论

## fatal_risk 摘要

## 维度得分

## 关键失败节点

## 证据片段

## 用户类型表现对比

## 优化建议
```

### 报告约束

- fatal_risk 必须在摘要中单独展示。
- 没有证据的扣分项不得进入用户可见报告。
- 报告不得生成原始对话中不存在的证据内容。
- P0 只导出 Markdown，不导出 PDF。

## 17. P0.5 Excel 上传方案

P0.5 Excel 上传只支持固定模板，作为文本粘贴之外的输入增强。

### 支持字段

- 任务名称。
- 角色。
- 任务目标。
- 流程节点。
- FAQ / 知识点。
- 约束。
- 红线规则。
- 结束条件。

### 不支持

- 任意格式 Excel。
- 复杂合并单元格。
- 多 sheet 自动识别。
- 批量任务导入。

### 处理流程

```text
上传 .xlsx
→ 校验文件类型和大小
→ 校验固定模板结构
→ 读取固定字段
→ 转换为 TaskSpec 草稿
→ 创建 source_type = imported_excel 的 EvaluationTask
→ 将 Excel 解析结果生成 raw_instruction
→ 进入 P0 TaskSpec 确认页
```

### 失败兜底

- 返回具体字段缺失或模板不匹配原因。
- 前端允许切换为粘贴文本创建任务。
- Excel 解析失败不得影响 P0 内置任务和粘贴文本链路。

### 解析成功率测试口径

- 以不少于 10 个符合固定模板的 Excel 文件作为测试样本。
- 解析成功率需达到 90% 以上。
- 不符合模板的文件不计入成功率，但必须返回明确错误原因。

## 18. P0.5 PDF 导出方案

P0.5 PDF 导出只做 Markdown Report 到 PDF 的基础转换。

### 处理流程

```text
用户点击导出 PDF
→ 创建 ReportExport
→ 读取 reports.markdown_content
→ Markdown 渲染为 HTML
→ HTML 转 PDF
→ 保存 PDF 文件
→ 更新 ReportExport 状态
```

### 内容要求

- 保留总分。
- 保留风险等级。
- 保留 fatal_risk 摘要。
- 保留证据片段。
- 保留优化建议。

### 不支持

- 复杂排版。
- 图表模板。
- 高级视觉设计。

### 失败兜底

- PDF 导出失败时，`report_exports.export_status = failed`。
- 失败原因展示在报告页。
- Markdown Report 仍可查看和导出。

## 19. P0.5 LLM Adapter 方案

P0.5 LLM Adapter 只做模型接入和连接测试，不做横向对比。

### Provider 类型

| provider_type | 范围 |
|---|---|
| openai_compatible | OpenAI-compatible Chat Completions API |
| custom_http | 用户配置请求模板和响应字段路径 |

### 标准接口

内部统一为：

```python
class LLMAdapter:
    def test_connection(self, config, prompt): ...
    def chat(self, config, messages, timeout_seconds): ...
```

### OpenAI-compatible 要求

- 支持 `api_base_url`、`api_key`、`model_name`。
- 请求 messages 格式。
- 返回 content 归一化为字符串。

### 自定义 HTTP API 要求

- 支持自定义 headers。
- 支持 request_template。
- 支持 response_path 读取回复文本。
- 连接测试必须验证响应路径可读取。

### 不支持

- 多模型横向对比。
- 排行榜。
- 趋势分析。
- 自动选择最优模型。

## 20. 验收标准

### P0 验收标准

1. 用户可选择两条内置任务。
2. 用户可粘贴任务指令文本创建任务。
3. 系统可生成 / 展示 TaskSpec。
4. 系统可从 TaskSpec 生成 EvaluationCriterion。
5. 系统可为每条任务生成至少 8 个 TestCase。
6. 每个 TestCase 可运行 2-3 段多轮 Conversation。
7. 每条任务累计不少于 20 段 Conversation。
8. 每轮对话保存为 ConversationTurn。
9. 每条 EvaluationCriterion 可生成 CheckResult。
10. 每个扣分项必须绑定 evidence_turn_ids。
11. 系统可生成 EvidenceItem。
12. 系统可生成 Markdown Report。
13. fatal_risk 必须在报告摘要中单独展示。
14. 没有证据的扣分项不进入用户可见报告，也不进入用户可见总分。

### P0.5 验收标准

1. 固定模板 Excel 上传解析成功率达到 90% 以上；测试样本不少于 10 个符合固定模板的 Excel 文件，不符合模板的文件不计入成功率但必须返回明确错误原因。
2. Excel 上传后可生成 TaskSpec，并支持用户确认 / 修改。
3. Markdown 报告可成功导出为 PDF。
4. PDF 内容不丢失总分、风险等级、证据片段和优化建议。
5. LLM Adapter 支持 OpenAI-compatible API 和自定义 HTTP API。
6. 至少可成功连接 2 个不同模型配置。

### P1 验收标准

- 可配置权重不影响历史报告追溯。
- 报告历史对比可按任务和模型版本比较。
- 离线校准面板可展示自动评测准确率、fatal 规则命中率、证据匹配率。
- 多模型横向对比使用相同 TaskSpec 和 TestCase。
- 高级 PDF 模板不改变 Markdown Report 数据结构。
- 批量任务导入生成独立任务和报告。

## 21. 开发优先级

严格按以下顺序推进：

### Sprint 1：P0 数据结构与内置任务

- 数据库 schema。
- 内置两条任务。
- TaskSpec / EvaluationCriterion 基础结构。

### Sprint 2：P0 TestCase 与对话运行

- TestCase 生成。
- 用户模拟器。
- 待测模型调用。
- Conversation / ConversationTurn 保存。

### Sprint 3：P0 自动评测与证据

- 规则检查。
- LLM 语义判断。
- CheckResult。
- EvidenceItem。

### Sprint 4：P0 报告与页面

- Markdown Report。
- 任务列表页。
- 新建任务页。
- 运行页。
- 报告页。

### Sprint 5：P0.5 增强

- 固定模板 Excel 上传。
- PDF 导出。
- 基础 LLM Adapter。

### Sprint 6：P1 产品化增强

- 可配置权重。
- 报告历史对比。
- 离线校准面板。
- 多模型横向对比。
- 高级 PDF 模板。
- 批量任务导入。

## 22. 风险与兜底方案

| 风险 | 阶段 | 影响 | 兜底方案 |
|---|---|---|---|
| TaskSpec 解析不稳定 | P0 | 后续标准、用例、评分全部受影响 | 内置任务使用确定性 TaskSpec；粘贴文本解析失败允许重试和用户编辑；JSON Schema 强校验 |
| TestCase 过于随机 | P0 | 对话不可复现 | 固定 8 个 TestCase；保存 behavior_script、trigger_strategy、stop_condition；高风险场景明确触发脚本 |
| 待测模型接口不稳定 | P0 | Conversation 失败 | API 调用最多重试 2 次；单段失败不阻塞整批；运行页展示失败原因 |
| LLM 语义评分不稳定 | P0 | 分数波动 | 规则优先；JSON Schema 约束；非法输出重试；波动过大标记 `unstable_evaluation` |
| 扣分缺少证据 | P0 | 报告不可解释 | 无证据扣分项只进内部诊断，不进用户可见报告和用户可见总分 |
| fatal 规则漏判 | P0 | 误判高风险模型可用 | fatal 使用规则检查 + LLM 二次确认；报告摘要单独展示 fatal_risk |
| Markdown 报告生成失败 | P0 | 无最终交付物 | 保留中间数据；支持重新生成报告 |
| Excel 模板不匹配 | P0.5 | 上传失败 | 返回具体错误；允许切换文本粘贴；不影响 P0 |
| PDF 导出失败 | P0.5 | 无 PDF 文件 | 保留 Markdown Report；导出记录标记 failed |
| 多模型适配差异大 | P0.5 | 连接失败 | 仅支持 OpenAI-compatible 和 custom HTTP；连接测试先行；失败不影响 P0 单一模型接口 |
| P1 功能范围扩散 | P1 | 影响核心闭环稳定 | P1 不改变 P0 主链路；所有增强从 Report、ModelConfig、权重版本等扩展表进入 |

## 附录：禁止纳入当前计划的能力

以下能力不进入 P0、P0.5、P1 本执行计划：

- ASR。
- 真实拨号。
- 多租户权限体系。
- 工单系统。
- 人工复核工作台。
- 上线审批。
- 坐席绩效系统。
- 通用 Agent 编排平台。
- 通用 Prompt playground。
