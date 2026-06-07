# 项目长期规则

## 项目信息

- 项目名称：复杂指令多轮外呼对话评测系统
- 当前阶段：MVP Custom Task Instruction Parser Completed / MVP Acceptance
- 详细需求来源：`FULL_EXECUTION_PLAN.md` 与 `复杂指令多轮外呼对话评测系统_PRD.md`
- 本文件只保存长期规则和当前开发边界，不替代详细需求文档。

## 每次任务的必做动作

1. 开始任何新任务前，先读取根目录下的 `AGENTS.md` 和 `IMPLEMENTATION_LOG.md`。
2. 开始开发前，对照 `FULL_EXECUTION_PLAN.md` 与 PRD 确认本次任务属于当前 Sprint 范围。
3. 完成任何代码修改后，必须同步更新 `IMPLEMENTATION_LOG.md`。
4. 日志至少记录：任务目标、实际完成内容、修改文件列表、新增接口或表结构、测试命令与结果、未完成事项、下一步建议。
5. 不得用后续 Sprint 功能阻塞当前 Sprint 交付。

## Sprint 1 已完成内容

- 新增独立 `backend/` FastAPI 服务。
- 使用 SQLAlchemy ORM、Alembic migration、pytest。
- 默认数据库为 SQLite：`sqlite:///./dev.db`，通过 `DATABASE_URL` 支持环境变量覆盖，并保留未来迁移 PostgreSQL 的能力。
- 已实现三个核心表：`evaluation_tasks`、`task_specs`、`evaluation_criteria`。
- 已内置两条任务：
  - 飞毛腿骑手合同生效通知
  - 课程直播产品升级通知
- 已实现内置任务的 TaskSpec 生成、EvaluationCriterion 生成、持久化与 TaskSpec 确认。
- `pasted_text` 可创建任务并保存原始文本；当前已支持使用后端内部模型解析为 TaskSpec 和 EvaluationCriterion。
- 前端已接入真实 REST API：任务列表、新建任务、TaskSpec 展示、Criteria 展示与确认流程。
- `/tasks/:id/report` 为 Sprint 4 占位页。
- Sprint 1 验收结果：后端测试 `6 passed`，前端生产构建成功，Alembic 初始化、真实 HTTP 冒烟测试和 Vite API 代理验证通过。

## Sprint 2 已完成内容

- 已新增 `test_cases`、`conversations`、`conversation_turns` 三张表。
- 已实现 `TestCaseGenerator`，每条任务固定生成 8 类 TestCase，并保证每个 TestCase 至少绑定一个 `target_criteria_ids`。
- 已实现规则版 `UserSimulator`、明确标记 `agent_source = mock` 的 `MockAgentClient` 和 `ConversationRunner`。
- 每个 TestCase 默认运行 3 段 Conversation，每条任务默认生成 24 段 Conversation，并保存完整 ConversationTurn。
- 已支持 pytest / dev 专用 `fail_test_case_key`，指定 `TC08` 时仅第一段 Conversation 可控失败，其余 Conversation 继续完成。
- 前端 `/tasks/:id/run` 已展示真实任务、TestCase、Conversation 状态和完整轮次详情。
- Sprint 2 验收结果：后端测试 `11 passed`，前端生产构建成功，Alembic 升级、真实 HTTP 正常链路和可控失败链路验证通过。

## Sprint 3 已完成内容

- 已新增 `check_results`、`evidence_items`、`evaluation_results` 三张表。
- 已实现 `RuleChecker`、基础规则 / 模板版 `SemanticJudge`、`CheckResultService`、`EvidenceExtractor`、`EvaluationResultAggregator` 和 `EvaluationRunner`。
- 已实现任务状态流：`conversations_completed → evaluating → evaluation_completed`。
- 已为每段 completed Conversation 的每条 EvaluationCriterion 生成 CheckResult。
- FAQ 未触发时按可见通过处理：`triggered = false`、`passed = true`、`score_delta = 0`。
- 已为用户可见扣分项绑定 EvidenceItem；缺少证据时标记 `internal_only` 和 `evidence_missing`，不进入用户可见评分。
- fatal 规则命中时标记 `fatal_risk`，但不直接把总分归零。
- 前端 `/tasks/:id/run` 已展示 EvaluationResult、CheckResult 和 EvidenceItem。
- Sprint 3 验收结果：后端测试 `18 passed`，前端生产构建成功，Alembic 升级、真实 HTTP 主链路、fatal_risk、CheckResult、EvidenceItem 验证通过。

## Sprint 4 已完成内容

- 已新增 `reports` 表。
- 已实现 `MarkdownReportGenerator`。
- 已从 EvaluationResult、CheckResult、EvidenceItem 生成结构化 `report_json`。
- 已由后端从 `report_json` 生成并持久化 `markdown_content`。
- 已实现 `ReportService`，保存 reports，并在报告生成失败时保留 Conversation、CheckResult、EvidenceItem、EvaluationResult。
- 已增加 Sprint 4 报告 API：生成报告、获取报告、获取 Markdown 内容。
- 前端 `/tasks/:id/report` 已从占位页改为真实报告页。
- 报告页已展示总体评分、维度分、`risk_level`、`fatal_risk` 摘要、关键失败节点、证据片段、扣分原因、优化建议和 Markdown 内容。
- 已支持 Markdown 下载。
- Sprint 4 验收结果：后端完整回归 `25 passed`，Alembic 空库升级到 `20260601_0004` 成功，前端生产构建成功，HTTP 冒烟完整生成 Markdown Report。

## P0 当前目标

P0 主链路已完成并通过验收。当前已进入 P0.5-1：真实模型 API 最小接入验收。

## P0.5-1 已完成内容

- 已保留 `MockAgentClient` 作为默认本地模拟 Agent。
- 已新增 `SingleModelClient`，仅支持 OpenAI-compatible Chat Completions API。
- 模型配置仅从后端环境变量读取：
  - `MODEL_PROVIDER`
  - `MODEL_BASE_URL`
  - `MODEL_API_KEY`
  - `MODEL_NAME`
- API Key 不写入数据库、不返回前端、不允许前端输入。
- 已新增模型状态接口：`GET /api/v1/model-config/status`。
- 已新增模型连接测试接口：`POST /api/v1/model-config/test`。
- `POST /api/v1/evaluation-tasks/{task_id}/conversations:run` 已支持 `agent_source = mock | real_model`。
- 真实模型调用失败时，当前 Conversation 标记为 `failed` 并写入 `failure_reason`，整批其余 Conversation 继续运行。
- 前端运行页已支持选择：
  - 本地模拟 Agent
  - 真实模型 Agent
- 后端未配置模型 API 时，前端真实模型选项置灰并提示“后端未配置模型 API”。
- P0.5-1 验收结果：后端完整回归 `50 passed`，前端生产构建成功，Demo 静态验收通过，Git 空白检查通过。

## P0.5-2 已完成内容

- 已新增 `LLMTestCaseGenerator`，根据 TaskSpec 和 EvaluationCriterion 生成至少 8 个业务相关 TestCase。
- AI TestCase 输出经过 JSON Schema 校验，`target_criteria_ids` 仅允许引用当前任务规则，并强制覆盖 FAQ 和 fatal 规则。
- AI TestCase 非法输出最多重试 1 次；仍失败时明确降级为规则基准测试。
- 已新增 `LLMUserSimulator`，根据场景、用户画像、隐藏信息和对话上下文生成自然用户回复。
- AI 用户模拟输出经过 JSON Schema 校验，并禁止在未自然触发时泄露隐藏信息。
- AI 用户模拟失败时明确记录 `fallback_reason` 并降级为规则版用户模拟，不中断批次。
- 运行页默认展示“AI 智能测试”，同时保留“规则基准测试”对照模式。
- 两种产品模式的被测 Agent 都是 `real_model`；`MockAgentClient` 只保留给内部测试和回归，不在用户页面展示。
- 未新增数据库表或 migration；新增展示字段复用现有 JSON 字段，并由 schema 层整理后返回前端。
- 未改评分、证据、报告主链路或 `report_json` 结构。

## MVP Agent Target Configuration 已完成内容

- 已新增 `agent_configs` 表和 migration，用于保存可选择的被测 Agent。
- 评测系统内部模型继续使用后端 `MODEL_*` 环境变量，用于生成测试场景和模拟用户。
- 被测 Agent 可以由用户在前端创建并在运行页单次选择，不做多 Agent 横向对比或排行榜。
- 被测 Agent API Key 只在创建或更新时提交，后端加密保存；响应、日志、错误和报告中不返回明文。
- 运行页默认快速测试：每个场景运行 1 次，约 8 段 Conversation。
- 已完成运行页自动对话测试双栏展示、局部降级提示和前端导航收口。

## MVP Custom Task Instruction Parser 已完成内容

- 已新增 `AITaskSpecParser`，支持从 `pasted_text` 的 `raw_instruction` 中解析 Agent 角色、任务目标、流程要求、FAQ / 知识点、话术约束、高风险规则和结束条件。
- 已新增 `AIEvaluationCriterionGenerator`，基于已校验 TaskSpec 生成 EvaluationCriterion。
- 两步 AI 输出均使用结构化 JSON，并经过 JSON Schema 校验、中文内容检查和最多 1 次重试。
- 任务指令过短或信息不足时返回 `NEED_MORE_TASK_INFORMATION`。
- AI 连续输出非法时返回 `TASK_INSTRUCTION_PARSE_FAILED`，不落库伪 TaskSpec 或 Criteria。
- 内置任务仍使用确定性模板逻辑，不受 AI 解析器影响。
- 未新增数据库表或 migration；继续复用 `evaluation_tasks`、`task_specs`、`evaluation_criteria`。
- 未改评分、证据、报告主链路或 `report_json`。

## 技术栈

- 前端：React、TypeScript、Vite、Ant Design、Axios
- 后端：Python、FastAPI、SQLAlchemy、Alembic、Pydantic、pytest
- 当前默认数据库：SQLite
- 数据库演进方向：ORM 保持 PostgreSQL 可迁移性
- 当前架构：模块化单体，前端工作台调用后端 REST API

## 当前允许开发的范围

- P0.5-2 验收文档、README 与实施日志更新。
- P0.5-2 AI TestCase 与 AI UserSimulator 的缺陷修复。
- MVP Agent Target Configuration 与前端导航体验缺陷修复。
- MVP Custom Task Instruction Parser 的缺陷修复和验收文档更新。
- 不得把 P0.5 后续能力或 P1 功能回填到 P0.5-2。

## 当前禁止开发的范围

- 当前 P0.5-2 阶段不实现 PDF 导出。
- 当前 P0.5-2 阶段不实现 Excel 上传。
- 当前 P0.5-2 阶段不新增 ModelConfig 表。
- 当前 P0.5-2 阶段不实现多模型管理、多模型列表、多模型排行榜或多模型横向对比。
- 评测系统内部模型的 `MODEL_API_KEY` 不允许前端输入或保存；被测 Agent API Key 仅允许通过被测 Agent 配置页提交并由后端加密保存。
- 当前 P0.5-2 阶段不实现 `evaluation_jobs`。
- P0.5 后续候选：Excel 上传、PDF 导出、可复用 ModelConfig、多模型适配。
- P1：可配置权重、报告历史对比、离线校准面板、多模型横向对比、高级 PDF 模板、批量任务导入。
- 全阶段禁止：ASR、真实拨号、多租户、工单系统、人工复核工作台、上线审批、坐席绩效系统。
- 不得使用 mock 数据伪装已经实现的真实运行结果。

## 下一阶段

- 下一阶段可继续 P0.5 后续能力，但必须在 P0.5-2 验收完成并明确确认后再开始。
- P0.5 后续候选范围：固定模板 Excel 上传、Markdown Report 转 PDF、可复用 ModelConfig。
- 不得把 P0.5 后续或 P1 功能回填为 P0.5-1 任务。
