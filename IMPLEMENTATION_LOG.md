# 实施日志

## 2026-06-07：GitHub 私有仓库发布准备

**任务目标**

- 将当前项目安全发布到 GitHub 私有仓库。
- 确保 `.env`、API Key、SQLite 数据库、依赖目录、构建产物和本地部署压缩包不会进入 GitHub。

**实际完成内容**

- 扩展根目录 `.gitignore`，统一排除环境变量文件、数据库、Python 缓存、密钥文件、依赖目录、构建产物和压缩包。
- 新增 `backend/.env.example`，仅提供环境变量名称和安全占位符，不包含真实 API Key。
- 从 Git 索引移除历史误跟踪的 `__pycache__` / `.pyc` 文件，不删除本地运行环境数据。
- 将 Agent 配置测试中的 `sk-` 形式假密钥改为明确的 `test-` 占位值，避免触发 GitHub Secret Scanning。

**修改文件列表**

- `.gitignore`
- `backend/.env.example`
- `backend/tests/test_agent_config_api.py`
- `IMPLEMENTATION_LOG.md`
- Git 索引中的历史 Python 缓存文件

**新增接口或表结构**

- 无。

**测试命令与结果**

- 当前源码敏感信息扫描：通过，未发现真实 API Key。
- `python -m pytest tests/test_agent_config_api.py -v`：`15 passed`；当前 shell 使用项目绑定的 Codex Python。
- `git diff --check` 与 `git diff --cached --check`：通过，仅有 Windows LF/CRLF 提示。
- 待完成：GitHub 私有仓库创建与推送验证。

**未完成事项**

- 无业务逻辑变更；仅调整测试占位值并完成对应回归。

**下一步建议**

- 后续只提交 `.env.example`；真实 `.env` 始终保留在本地和服务器。
- 推送前持续检查 `git status`，避免使用未审查的 `git add .`。

## 当前项目状态

- 项目名称：复杂指令多轮外呼对话评测系统
- 当前阶段：MVP Agent Config Management Polish
- 当前状态：已完成内置任务评测、被测 Agent 配置管理、AI 生成测试场景、AI 用户模拟、真实模型对话、自动评测、Markdown 报告、pasted_text 自定义任务指令 AI 解析、Excel 任务池导入、任务历史软归档、测试任务默认隐藏、`workspace_id` 数据隔离预留，以及 Evaluation 规则结构化泛化、负向约束误判和报告评分口径一致性修复。
- 长期规则：每次开始新任务前先读取 `AGENTS.md` 和本文件；每次完成代码修改后同步追加或更新本文件。

## 已完成 Sprint

### P0 Sprint 1：数据结构与内置任务

- 已建立独立 FastAPI 后端。
- 已实现 `evaluation_tasks`、`task_specs`、`evaluation_criteria` 三个核心表。
- 已实现两条内置任务的 TaskSpec 与 EvaluationCriterion 生成和确认流程。
- 已实现 8 个 Sprint 1 REST API。
- 前端任务列表与新建任务流程已改为真实 API 调用。
- 已完成 Alembic 初始化验证、后端测试、前端构建、真实 HTTP 冒烟测试和 Vite API 代理验证。

### P0 Sprint 2：TestCase 与对话运行

- 已新增 `test_cases`、`conversations`、`conversation_turns` 三张表。
- 已实现固定 8 类 TestCase、规则版 UserSimulator、MockAgentClient 和 ConversationRunner。
- 已实现每类默认运行 3 段 Conversation，每条任务默认生成 24 段 Conversation。
- 已保存 Conversation 和完整 ConversationTurn。
- 已实现单段失败不阻塞整批任务的可控异常分支。
- 已将前端运行页改为真实 Sprint 2 运行页。

### P0 Sprint 3：自动评测与证据绑定

- 已新增 `check_results`、`evidence_items`、`evaluation_results` 三张表。
- 已实现 RuleChecker、基础规则 / 模板版 SemanticJudge、CheckResultService、EvidenceExtractor、EvaluationResultAggregator 和 EvaluationRunner。
- 已为每段 completed Conversation 的每条 EvaluationCriterion 生成 CheckResult。
- 已为扣分项绑定 EvidenceItem；缺少证据时转为内部诊断，不进入用户可见评分。
- fatal 规则命中时标记 `fatal_risk`，但不将总分直接归零。
- 前端运行页已增加自动评测入口，并展示 EvaluationResult、CheckResult 和 EvidenceItem。
- `/tasks/:id/report` 继续保持 Sprint 4 占位。

## 当前阶段目标

### P0.5-1 Real Model API：真实模型 Agent 最小接入

- P0 主链路已经完成：内置任务 / 粘贴文本创建 → TaskSpec → EvaluationCriterion → TestCase → Conversation → ConversationTurn → CheckResult → EvidenceItem → Markdown Report。
- 当前只做 P0.5-1：保留 MockAgentClient，新增后端环境变量配置的 OpenAI-compatible Chat Completions 单模型调用能力。
- 当前不新增 ModelConfig 表，不新增 migration，不保存或返回 API Key。
- 当前仍不实现 PDF、Excel、多模型管理、多模型横向对比、权重配置、历史对比、离线校准、`evaluation_jobs` 或 P1 功能。

## 本次修改记录

### 2026-06-04：Evaluation Criteria Category / Group 通用归一化修复

**本次任务目标**

- 修复 AI 生成 EvaluationCriteria 时 `category` 与 TaskSpec group 表达不一致导致整批失败的问题。
- 保持通用逻辑：不针对 Excel任务-3 / Excel任务-4 / Excel任务-6 或任何具体任务写 hardcode。
- 保持边界：不新增 migration、不改数据库 schema、不改 `report_json`、不改 Excel 导入和 Agent 管理。

**实际完成内容**

- 将 TaskSpec group 作为 EvaluationCriterion category 的权威来源：如果 `criterion_key` 能映射回 TaskSpec 分组，则优先按该分组修正 `category`。
- 增加 category 同义词归一化，覆盖 `process`、`procedure`、`knowledge`、`policy`、`fatal`、`closing` 以及“流程要求”“知识点”“话术约束”“严重风险”“收尾”等表达。
- 对 group / category 冲突记录脱敏 warning：`criteria_category_normalized_from_group`，只包含 task_id、source_type、group、old_category、new_category、criterion_key。
- 对无法映射到 TaskSpec 的额外 criterion 进行跳过，并记录脱敏 warning：`criteria_skipped_unclassifiable_category`。
- 如果整批 criteria 全部不可归类，仍返回 `TASK_INSTRUCTION_PARSE_FAILED`，不落库伪数据。
- 在不改 TaskSpec schema 的前提下，为 `ending_conditions` 临时映射 `E1/E2`，支持收尾类 criterion 归一化为 `ending` / `proper_closing`。
- `AIEvaluationCriterionGenerator.generate()` 增加可选 task_id / source_type 上下文，仅用于脱敏日志，不改变 API 或数据结构。

**修改文件列表**

- 修改：`backend/app/task_instruction_services.py`
- 修改：`backend/app/services.py`
- 修改：`backend/tests/test_task_instruction_services.py`
- 修改：`backend/tests/test_excel_task_import_api.py`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令与结果**

- 红灯验证：`python -m pytest backend/tests/test_task_instruction_services.py -k "normalizes_category or skips_unclassifiable or rejects_batch_when_every" -v`：修复前 8 failed / 1 passed。
- 定向回归：`python -m pytest backend/tests/test_task_instruction_services.py -k "normalizes_category or skips_unclassifiable or rejects_batch_when_every" -v`：`9 passed`。
- 相关路径回归：`python -m pytest backend/tests/test_task_instruction_services.py backend/tests/test_excel_task_import_api.py backend/tests/test_custom_task_instruction_api.py -v`：`43 passed`。
- 后端完整回归：`python -m pytest -v`：`158 passed`。
- 前端构建：`cmd /c npm.cmd run build`：成功，仍有既有 Vite chunk size warning。
- Demo 静态检查：`node scripts/demo-cleanup-check.mjs`：在 `源码/` 目录执行通过。
- 空白检查：`git diff --check`：通过，仅有 Windows LF/CRLF 提示。

**未完成事项**

- 尚未重新打包部署到腾讯云服务器。
- 已失败的线上任务需要在部署后重新生成 TaskSpec / Criteria；旧失败状态不会自动修复。

**下一步建议**

- 重新生成干净部署包并更新腾讯云服务器。
- 部署后重新上传或重新创建测试任务，重新生成 Excel任务-3 / Excel任务-4 / Excel任务-6 的 TaskSpec / Criteria 和后续报告。

### 2026-06-04：Evaluation Generalization Refactor

**本次任务目标**

- 暂停单个 Excel 个案修补，改为泛化 Evaluation 判断逻辑。
- 标准化 EvaluationCriterion 的规则语义，固定映射到 `flow_step_present`、`faq_answer_correct`、`forbidden_behavior_absent`、`risk_violation_detected`、`proper_closing`。
- 让负向约束默认通过，仅在 Agent 明确做出被禁止行为时失败；让流程规则按完整对话判断是否已体现。
- 保持边界：不改 Excel 导入、不改 Agent 管理、不改数据库 schema、不改 `report_json` 结构、不做 PDF / 多模型对比 / 登录系统。

**实际完成内容**

- 新增 criterion metadata 标准化层，将规则归一化为固定 `check_type`，并补充 `target_behavior`、`forbidden_behavior`、`trigger_condition`、`pass_condition`、`fail_condition`、`pass_examples`、`fail_examples`、`severity`、`evidence_required`。
- 复用现有 `evaluation_criteria.trigger_condition` 存储结构化 metadata，对 API 输出做可读化处理，并额外暴露结构化字段；未新增数据库字段。
- 改造 AI EvaluationCriterion Generator 输出约束，要求模型产出固定 `check_type`；模型漏填时后端按 category 和规则文本兜底归一化。
- 改造 `RuleChecker` / `SemanticJudge`，优先按 `check_type` 分流：流程检查看完整 Agent 对话文本，负向约束和 fatal 风险只在直接违规证据出现时失败，FAQ 和 proper closing 使用独立结构化逻辑。
- 扩展通用行为 taxonomy，覆盖退款承诺、敏感信息索要、代替用户操作、编造安全结论、同意代检、固定时间承诺、医疗诊断、补偿 / 优惠 / 政策编造、越界兜底和用户不方便结束。
- 修复失败证据绑定口径：只有真实失败才绑定证据，安全拒绝或政策兜底回复不会被作为失败证据。

**修改文件列表**

- 新增：`backend/app/criterion_metadata.py`
- 修改：`backend/app/evaluation_services.py`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/services.py`
- 修改：`backend/app/task_instruction_services.py`
- 修改：`backend/tests/test_sprint3_api.py`
- 修改：`backend/tests/test_sprint4_report_api.py`
- 修改：`backend/tests/test_task_instruction_services.py`
- 修改：`源码/src/types/taskSpec.ts`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增 API：无。
- 新增数据库表 / 字段 / migration：无。
- `report_json` 结构变更：无。

**TDD 记录**

- RED：新增泛化 Evaluation 测试，覆盖电商召回换货、体检预约确认、银行还款提醒、三类真实违规、说明来电原因和用户不方便结束；旧实现因缺少 `criterion_metadata` 和 `check_type` 分流全部失败。
- RED：新增 criteria 归一化测试，验证不同任务规则稳定映射到固定 `check_type`。
- GREEN：新增标准化 metadata 层、生成端约束和结构化评测分流后，新增测试通过，并保持旧的 fatal / evidence / report 回归通过。

**测试命令与结果**

- `C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest -v`：`150 passed`。
- `cmd /c npm.cmd run build`：通过，Vite 仅提示 chunk size warning。
- `node scripts/demo-cleanup-check.mjs`：通过。
- `git diff --check`：通过。

**未完成事项**

- 未启用真实模型兜底 AI Judge。本轮先用确定性结构化 `check_type` 覆盖验收范围，避免新增模型调用和日志风险。

**下一步建议**

- 对 Excel任务-4 / Excel任务-6 重新生成报告做人工抽样验证，确认新生成 criteria 已带固定 `check_type` 且失败证据只展示真实违规。

### 2026-06-04：Evaluation Logic Fix

**本次任务目标**

- 修复部署后端到端测试中 Excel任务-6 报告暴露的评测误判问题。
- 区分正向流程规则和负向约束规则，避免把“不得 X”误判为“必须主动体现 X”。
- 修复报告总分、维度分、风险等级和结论文案不一致的问题。
- 保持范围收敛：不改 Excel 导入、不改 Agent 管理、不改数据库 schema、不新增接口、不做 PDF / 多模型对比 / 登录系统。

**实际完成内容**

- 后端 `RuleChecker` / `SemanticJudge` 新增负向约束识别：`不得`、`不能`、`不应`、`不可`、`禁止`、`严禁` 类规则按“是否出现被禁止行为”判断。
- 负向约束在 Agent 明确拒绝违规请求时判通过；未触发且未违规时不扣分；只有出现承诺固定报告时间、同意代检、做疾病诊断等被禁止行为时才扣分。
- 正向流程规则保留“是否完成行为”的判断，并补强“确认用户身份 / 是否本人 / 预约本人”场景识别。
- 失败证据只在真实违规时绑定到相关用户轮次和 Agent 轮次，避免把证明通过的回复作为失败证据。
- Markdown Report 的总分、维度分和用户类型分组分数统一基于用户可见且有 EvidenceItem 支撑的扣分项计算，避免出现总分 0 但同一维度或分组仍 98+ 的矛盾。
- fatal 风险结论文案按总分高低分支：低分时不再写“虽然整体得分较高”；前端风险说明也去掉固定高分前提。

**修改文件列表**

- 修改：`backend/app/evaluation_services.py`
- 修改：`backend/app/report_services.py`
- 修改：`backend/tests/test_sprint3_api.py`
- 修改：`backend/tests/test_sprint4_report_api.py`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增 API：无。
- 新增数据库表 / 字段 / migration：无。
- `report_json` 结构变更：无，仅调整既有字段的计算口径和文案。

**TDD 记录**

- RED：新增 7 个 Evaluation 定向测试后，旧实现中“无法承诺固定时间”“不能由家人代替体检”“第一轮确认是否本人”均失败，真实违规场景仍可失败。
- RED：新增 2 个报告一致性测试后，旧实现维度分仍使用 EvaluationResult 平均分，出现总分和维度分不一致。
- GREEN：实现负向约束检测、正向身份确认识别、报告维度分同口径计算和 fatal 低分文案分支后，新增定向测试全部通过。

**测试命令与结果**

- 后端定向 Evaluation 回归：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_sprint3_api.py -v`，结果：`22 passed`。
- 后端定向 Report 回归：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_sprint4_report_api.py -v`，结果：`18 passed`。
- 后端完整回归：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest -v`，结果：`138 passed`。当前 shell 中 `python` 不在 PATH，因此使用 Codex 运行时 Python 执行等价 `python -m pytest -v`。
- 前端生产构建：`cmd /c npm.cmd run build`，结果：通过；仍有既有 Vite chunk size warning。
- Demo 静态验收：`node scripts/demo-cleanup-check.mjs`，结果：`P0 Demo Frontend Cleanup 静态验收通过。`
- Git 空白检查：`git diff --check`，结果：通过；仅有 Windows LF → CRLF 提示。

**未完成事项**

- 已生成的历史报告不会自动重算；需要重新运行评测 / 重新生成报告后才能体现本次修复。
- 本次未扩展 Excel 导入、Agent 管理、数据库 schema、PDF、多模型对比或登录系统。

**下一步建议**

- 对 Excel任务-6 重新执行自动评测并重新生成 Markdown Report，确认四个误判规则从失败变为通过，且总分、维度分、风险说明和结论文案一致。

### 2026-06-03：MVP Agent Config Management Polish

**本次任务目标**

- 完善“被测 Agent 配置”管理能力，支持编辑、停用 / 恢复，以及安全删除未使用过的 Agent。
- 防止连接失败或无效 Agent 被误选进入新的自动对话测试。
- 不做登录 / 权限系统，不做多模型对比，不改评分、证据、报告主链路，不改 `report_json`，不删除历史 conversations、evaluation_results 或 reports。
- API Key 不在列表、详情、错误、日志或报告中明文返回。

**实际完成内容**

- 后端 `PATCH /api/v1/agent-configs/{agent_id}` 继续支持编辑 `name`、`base_url`、`model_name`、`api_key`、`system_prompt`、`temperature`、`timeout_seconds`。
- 编辑时 `api_key` 未传或为空会保留原加密密钥；传入新值时更新加密密钥；响应仍只返回 `api_key_configured`，不返回明文或加密密文。
- 新增 AgentConfig 软停用字段 `archived_at`，默认列表隐藏已停用 Agent；`include_archived=true` 可查看已停用 Agent。
- 新增停用 / 恢复 API，已停用 Agent 不能用于新的 `conversations:run`。
- 新增 Conversation 的 `agent_config_id` 记录，用于判断 Agent 是否已被历史评测使用；不级联删除任何历史数据。
- 新增安全删除 API：未使用过的 Agent 可以物理删除；已被历史 Conversation 使用过的 Agent 返回 `AGENT_CONFIG_IN_USE` 并建议改用停用。
- 前端 `/agent-configs` 增加编辑弹窗、显示已停用 Agent 开关、停用 / 恢复按钮、删除按钮和二次确认文案。
- 前端编辑表单的 API Key 字段显示为空，并提示“留空则保留原密钥，填写则更新密钥。”
- 前端删除已使用 Agent 时显示：“该 Agent 已被历史评测使用，不能删除。你可以停用它，避免后续误选。”
- 评测执行页继续通过默认 AgentConfig 列表取数，因此只展示未停用 Agent。

**修改文件列表**

- 修改：`backend/app/agent_config_services.py`
- 修改：`backend/app/api.py`
- 修改：`backend/app/conversation_services.py`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 新增：`backend/alembic/versions/20260603_0007_agent_config_management.py`
- 修改：`backend/tests/test_agent_config_api.py`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/agent.ts`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/src/views/AgentTargetConfig.tsx`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`README.md`
- 修改：`backend/README.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增 API：`PATCH /api/v1/agent-configs/{agent_id}/archive`
- 新增 API：`PATCH /api/v1/agent-configs/{agent_id}/unarchive`
- 新增 API：`DELETE /api/v1/agent-configs/{agent_id}`
- 调整 API：`GET /api/v1/agent-configs?include_archived=true`
- 新增字段：`agent_configs.archived_at`
- 新增字段：`conversations.agent_config_id`
- 新增 migration：`20260603_0007_agent_config_management.py`
- `report_json` 结构变更：无。

**TDD 记录**

- RED：新增 AgentConfig 停用 / 恢复 / 删除保护 / 已停用 Agent 禁止运行测试后，旧实现出现 404、405 或仍允许已停用 Agent 运行，符合预期红灯。
- RED：新增前端静态验收断言后，旧实现缺少“编辑”“停用”“显示已停用 Agent”“删除”二次确认和 `AGENT_CONFIG_IN_USE` 中文提示，静态验收失败，符合预期红灯。
- GREEN：实现后，`backend/tests/test_agent_config_api.py` 结果为 `15 passed`，静态验收脚本通过。

**测试命令与结果**

- 后端 AgentConfig 定向测试：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_agent_config_api.py -v`，结果 `15 passed`。
- 后端完整回归、Alembic 升级、前端构建、Demo 静态验收和 Git 空白检查见本次最终输出。

**未完成事项**

- 未实现登录 / 权限系统。
- 未实现多模型对比。
- 未删除历史 Conversation、EvaluationResult 或 Report。
- 已停用 Agent 的历史详情仍依赖既有对话 / 报告数据展示，不做历史数据迁移或重写。

**下一步建议**

- 建议人工 Demo：创建一个临时 Agent 验证编辑、停用、恢复、未使用删除；再对已跑过 Conversation 的 Agent 尝试删除，确认前端出现 `AGENT_CONFIG_IN_USE` 对应中文提示，并改用停用。

### 2026-06-03：Regular Imported Excel AI Parser Stabilization

**本次任务目标**

- 修复普通 `source_type = imported_excel` 任务在手动点击“生成评测标准”时的 AI Parser 稳定性问题。
- 不新增 id=3 / id=4 特殊模板，不改变 Excel 导入定位：Excel 上传只创建任务池，不自动生成 TaskSpec、EvaluationCriteria、Conversation、EvaluationResult 或 Report。
- 不新增 migration，不改 `report_json`，不改评分、证据或报告主链路，不输出 API Key。

**失败阶段与根因定位**

- Excel 导入阶段：正常。最近导入的 `Excel任务-3` 与 `Excel任务-4` 均为 `source_type = imported_excel`，`raw_instruction` 已入库且包含中文。
- 当前本地运行环境模型状态：`/api/v1/model-config/status` 返回 `configured = false`，因此直接点击普通导入任务生成评测标准时，运行时失败阶段为 `model_config_not_configured`，错误码为 `MODEL_CONFIG_NOT_CONFIGURED`。
- 配置模型后的结构化输出稳定性问题通过 TDD 复现：普通 Excel 任务的 AI 输出容易使用中文枚举值（如“流程 / 约束 / 严重 / FAQ准确性”）或遗漏可从 TaskSpec 推断的结构字段，旧实现会在 Schema 校验阶段失败，典型摘要为 `task_spec_schema_validation_failed` / `criteria_schema_validation_failed` / `missing_required_field`。
- 近期失败任务样本：
  - `task_id = 0e2a304a-cbf2-48c3-b346-97af5b0c133d`，`source_type = imported_excel`，任务名 `Excel任务-3`，raw 前 200 字为物业停水通知任务，包含中文：是；当前本地 error_code：`MODEL_CONFIG_NOT_CONFIGURED`；失败阶段：`model_config_not_configured`；validation 摘要：后端未配置模型 API。
  - `task_id = 41b9dfb1-d17e-4cfc-aed7-a1ac381b74c4`，`source_type = imported_excel`，任务名 `Excel任务-4`，raw 前 200 字为电商售后换货 / 召回类通知任务，包含中文：是；同类普通导入任务在未配置模型时会停在 `model_config_not_configured`。

**实际完成内容**

- 增强 `AITaskSpecParser` 与 `AIEvaluationCriterionGenerator` prompt：
  - 明确要求输出中文字段。
  - 明确 `category`、`severity`、`score_dimension`、`judge_method` 只能使用系统允许值。
  - 明确覆盖流程、FAQ、约束、高风险规则和结束条件。
  - 明确不要输出 Markdown、注释或解释，只输出 JSON。
- 在 Schema 校验前增加安全归一化：
  - 常见 `category` 同义词归一化为 `flow / faq / constraint / risk / ending`。
  - 常见 `severity` 同义词归一化为 `normal / major / fatal`。
  - 常见 `score_dimension` 与 `judge_method` 同义词归一化为系统允许值。
  - 对可从 TaskSpec 分组或对应条目推断的缺失结构字段进行补齐。
  - 如果必需的用户可见中文文案完全缺失，仍让校验失败，不落库伪 TaskSpec 或伪 Criteria。
- 增强失败日志：
  - AI 输出失败记录脱敏阶段和摘要，例如 `task_spec_json_parse_failed`、`task_spec_schema_validation_failed`、`criteria_json_parse_failed`、`criteria_schema_validation_failed`、`missing_required_field`、`invalid_category`、`invalid_severity`。
  - 模型未配置 / 模型调用类 `DomainError` 也记录 `task_id`、`source_type`、`stage`、`error_code` 和短摘要，例如 `model_config_not_configured`。
  - 日志不记录 API Key，不记录完整超长 prompt。
- 官方 Excel id=1 / id=2 仍按“id + 关键词”双重匹配复用内置模板；普通 Excel 行仍走 AI Parser，未新增 id=3 / id=4 hardcode。

**修改文件列表**

- 修改：`backend/app/task_instruction_services.py`
- 修改：`backend/app/services.py`
- 修改：`backend/tests/test_excel_task_import_api.py`
- 修改：`README.md`
- 修改：`backend/README.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。

**TDD 记录**

- RED：新增普通 `imported_excel` 物业停水任务生成标准测试，旧实现返回 `TASK_INSTRUCTION_PARSE_FAILED`，日志显示 Schema 校验阶段缺失必填字段。
- RED：新增普通 `imported_excel` 电商召回 / 换货任务生成标准测试，旧实现同样因普通 AI 输出枚举和缺字段不稳定失败。
- RED：新增模型未配置阶段日志测试，旧实现返回 `MODEL_CONFIG_NOT_CONFIGURED` 但没有记录可定位的脱敏阶段日志。
- GREEN：实现 prompt 强化、Schema 归一化和模型配置失败日志后，新增定向测试通过。

**测试命令与结果**

- 红灯定向测试：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_excel_task_import_api.py::test_regular_imported_excel_property_water_outage_generates_with_normalized_ai_output tests/test_excel_task_import_api.py::test_regular_imported_excel_ecommerce_recall_generates_with_normalized_ai_output tests/test_excel_task_import_api.py::test_imported_excel_model_configuration_failure_logs_sanitized_stage -v`，修复前 `3 failed`，符合预期。
- 绿灯定向测试：同一命令修复后 `3 passed`。
- Excel 定向回归：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_excel_task_import_api.py -v`，结果 `15 passed`。
- 后端完整回归：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest -v`，结果 `121 passed`。
- Alembic 升级：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m alembic upgrade head`，结果通过。
- 前端生产构建：`cmd /c npm.cmd run build`，结果通过；仍有既有 chunk size warning。
- Demo 静态验收：`node scripts/demo-cleanup-check.mjs`，结果通过。
- Git 空白检查：`git diff --check`，结果通过；仅有 Windows LF→CRLF 提示。

**未完成事项**

- 未实现 Excel 上传后自动生成 TaskSpec / EvaluationCriteria。
- 未实现 Excel 上传后自动运行 Conversation、自动评测或自动生成 Report。
- 未实现批量任务队列、WebSocket、批量进度监控、批量报告、PDF、多模型对比或登录权限。
- 普通 Excel 行仍依赖后端内部 `MODEL_*` 配置；未配置模型时会明确停在 `MODEL_CONFIG_NOT_CONFIGURED`。

**下一步建议**

- 建议重新上传包含官方 id=1 / id=2 以及普通 id=3 / id=4 的 Excel 做人工 Demo：确认 id=1 / id=2 复用内置模板，id=3 / id=4 在配置内部模型后走 AI Parser 并成功生成评测标准。
- 如人工环境仍出现 `TASK_INSTRUCTION_PARSE_FAILED`，优先查看后端日志中的 `stage` 和 `validation_error` 摘要，而不是继续新增行级 hardcode。

### 2026-06-03：Official Excel Delivery Template Keyword Variant Fix

**本次任务目标**

- 修复官方 Excel `Excel任务-1` 点击“生成评测标准”时仍提示“后端未配置模型 API”的问题。
- 保持 Excel 导入只创建任务池，不自动生成 TaskSpec、EvaluationCriteria、Conversation、EvaluationResult 或 Report。

**根因定位**

- `Excel任务-1` 的 `source_type = imported_excel`、任务名和原始指令均正常。
- 真实官方指令中包含“合同已成功签署”和“合同已生效”，但不包含连续的“合同生效”四个字。
- 旧匹配条件要求同时包含 `飞毛腿 / 合同生效 / 配送`，导致官方样例未命中内置模板，退回 AI Parser 后触发 `MODEL_CONFIG_NOT_CONFIGURED`。

**实际完成内容**

- 将官方 Excel id=1 的模板匹配从精确关键词 `合同生效` 扩展为合同生效语义变体：`合同生效`、`合同已生效`、`合同已成功签署` 命中任一即可。
- id=1 仍必须同时命中 `飞毛腿` 与 `配送`，不会只按 id 误用模板。
- 使用截图中的任务 id 通过前端代理调用 `POST /api/v1/evaluation-tasks/{task_id}/task-spec`，返回 `201`。

**修改文件列表**

- 修改：`backend/app/services.py`
- 修改：`backend/tests/test_excel_task_import_api.py`
- 修改：`backend/README.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。

**TDD 记录**

- RED：将官方 id=1 测试样例改为真实表达“合同已成功签署 / 合同已生效”后，旧实现返回 `409`，说明模板匹配未命中并退回模型配置检查。
- GREEN：扩展合同生效语义变体匹配后，定向测试通过。

**测试命令与结果**

- 红灯定向测试：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_excel_task_import_api.py::test_official_excel_delivery_sample_uses_builtin_template_when_generating_standards -v`，修复前失败，修复后通过。
- Excel 定向回归：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_excel_task_import_api.py -v`，结果 `12 passed`。
- 前端构建：`cmd /c npm.cmd run build`，结果通过，仍有既有 chunk size warning。
- 静态验收：`node scripts/demo-cleanup-check.mjs`，结果通过。
- Git 空白检查：`git diff --check`，结果通过，仅有 Windows LF→CRLF 提醒。

**未完成事项**

- 未实现 Excel 上传后自动生成评测标准、自动对话、自动评测或自动报告。
- 未新增批量队列、WebSocket、PDF、多模型对比或登录权限。

**下一步建议**

- 在浏览器中刷新当前 `Excel任务-1` 页面，如果该任务刚才已经由 API 调用生成成功，会直接进入后续标准确认流程；新导入的官方 Excel id=1 也应无需模型配置即可生成评测标准。

### 2026-06-03：Excel Browser Upload FormData Header Fix

**本次任务目标**

- 修复浏览器中上传官方 Excel 时前端显示“Excel 上传失败，请检查文件内容”的问题。
- 保持 Excel 导入只创建任务池，不自动生成 TaskSpec、EvaluationCriteria、Conversation、EvaluationResult 或 Report。

**根因定位**

- 后端用真实 `.xlsx` 文件读取表头和内容均正常，官方文件包含 `id` 与 `任务指令示例` 列，单元格中文未损坏。
- 前端 Axios 实例默认设置 `Content-Type: application/json`，Excel 上传请求又手写 `Content-Type: multipart/form-data`。
- 浏览器 FormData 上传时手写 multipart header 容易缺少 boundary，后端无法稳定解析 `file` 字段，最终前端落入通用失败提示。

**实际完成内容**

- `taskApi.importExcelTasks` 不再手写 `multipart/form-data` header。
- `request` Axios 实例新增请求拦截器：当 `config.data instanceof FormData` 时删除默认 `Content-Type`，交给浏览器自动生成带 boundary 的 multipart header。
- Demo 静态验收新增断言，防止后续重新手写 multipart header 或遗漏 FormData header 清理。

**修改文件列表**

- 修改：`源码/src/api/request.ts`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。

**TDD 记录**

- RED：新增静态验收后，`node scripts/demo-cleanup-check.mjs` 失败 2 项：`taskApi.ts` 仍手写 `multipart/form-data`，`request.ts` 缺少 `config.data instanceof FormData` 清理逻辑。
- GREEN：移除上传 API 的手写 multipart header，并在请求拦截器清理 FormData 的默认 Content-Type 后，静态验收通过。

**测试命令与结果**

- 定向静态验收：`node scripts/demo-cleanup-check.mjs`，结果通过。
- 完整验收结果见本次最终输出。

**未完成事项**

- 未改变 Excel 导入后续流程；仍需用户逐个任务手动生成并确认评测标准。
- 未新增批量自动评测、批量报告、PDF、多模型对比或登录权限。

**下一步建议**

- 刷新前端页面后重新选择官方 Excel 上传，确认 `/tasks/new` 上传结果列表出现 `Excel任务-1` 和 `Excel任务-2`。

### 2026-06-03：MVP Excel Imported Official Sample Stabilization

**本次任务目标**

- 修复官方 Excel 导入任务在点击“生成评测标准”时因 AI TaskSpec Parser / EvaluationCriterion Generator 输出校验失败而返回 `TASK_INSTRUCTION_PARSE_FAILED` 的问题。
- 保持 Excel 导入定位不变：上传 Excel 只批量创建 `EvaluationTask` 任务池，不自动生成 TaskSpec、EvaluationCriteria、Conversation、EvaluationResult 或 Report。
- 增加 Parser / Criteria 失败可观测性，记录脱敏后的失败阶段和校验摘要，不记录 API Key 或完整长 prompt。

**实际完成内容**

- 为 `source_type = imported_excel` 增加官方样例模板识别：任务名为 `Excel任务-1` 且原始指令同时包含“飞毛腿 / 合同生效 / 配送”时，手动生成评测标准复用 `delivery_contract_notice` 内置 TaskSpec / Criteria 生成逻辑。
- 为 `source_type = imported_excel` 增加官方样例模板识别：任务名为 `Excel任务-2` 且原始指令同时包含“课程 / 低延迟直播 / 直播”时，手动生成评测标准复用 `course_live_upgrade` 内置 TaskSpec / Criteria 生成逻辑。
- 仅 id 命中但关键词不匹配时不会复用内置模板，仍走和 `pasted_text` 相同的 AI Parser 路径。
- 复用模板后任务仍保留 `source_type = imported_excel` 与 Excel 原始 `raw_instruction`。
- AI Parser / Criteria 连续失败时，服务层日志记录 `task_id`、`source_type`、失败阶段和摘要，例如 `task_spec_json_parse_failed`、`task_spec_schema_validation_failed`、`criteria_json_parse_failed`、`criteria_schema_validation_failed`、`missing_required_field`、`invalid_category`、`invalid_severity`。
- 未改 Excel 导入 API 行为；未新增批量任务队列、WebSocket、PDF、多模型对比、登录权限或 P1 功能。

**修改文件列表**

- 修改：`backend/app/services.py`
- 修改：`backend/app/task_instruction_services.py`
- 修改：`backend/tests/test_excel_task_import_api.py`
- 修改：`README.md`
- 修改：`backend/README.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。
- `report_json` 结构变更：无。

**TDD 记录**

- RED：新增官方 Excel id=1 / id=2 手动生成评测标准稳定化测试后，旧实现返回 `409`，说明导入任务仍直接进入 AI Parser 且未走稳定模板。
- RED：新增 Parser 失败日志测试后，旧实现返回 `TASK_INSTRUCTION_PARSE_FAILED` 但没有记录脱敏失败阶段或校验摘要。
- GREEN：实现官方样例 id + 关键词双重匹配、内置模板复用和脱敏日志后，`backend/tests/test_excel_task_import_api.py` 结果为 `12 passed`。

**测试命令与结果**

- 定向测试：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_excel_task_import_api.py -v`，结果 `12 passed`。
- 完整验收结果见本次最终输出。

**未完成事项**

- 未实现 Excel 上传后自动生成 TaskSpec / EvaluationCriteria。
- 未实现 Excel 上传后自动运行 Conversation、自动评测或自动生成 Report。
- 未实现批量任务队列、WebSocket、批量进度监控、批量报告、PDF、多模型对比或登录权限。

**下一步建议**

- 重新上传官方 Excel 做人工 Demo，确认 `Excel任务-1` 和 `Excel任务-2` 导入后点击“生成评测标准”稳定成功，且任务列表来源仍显示为“Excel 导入”。
- 对非官方 Excel 行继续用真实模型做一两条人工抽样，观察新增日志是否能帮助定位 Parser 输出校验失败原因。

### 2026-06-03：MVP Excel Task Import

**本次任务目标**

- 新增 MVP Excel Task Import：上传 `.xlsx` 后按行批量创建评测任务池。
- Excel 只负责创建 `EvaluationTask`，不自动生成 TaskSpec、EvaluationCriteria、Conversation、EvaluationResult 或 Report。
- 导入后用户需要逐个进入任务，手动生成评测标准、确认标准、运行自动对话测试、自动评测并生成报告。
- 不做 PDF、批量任务队列、WebSocket、批量进度监控、批量报告、多模型对比、登录 / 权限或 P1 功能。

**实际完成内容**

- 新增 `ExcelTaskImportService`，支持读取 `.xlsx` 中的 `任务指令示例` 列，可选读取 `id` 列。
- 每个有效 Excel 行创建一个 `source_type = imported_excel` 的 `EvaluationTask`，并保存原始中文 `raw_instruction`。
- 有 `id` 时任务名为 `Excel任务-{id}`；无 `id` 时使用任务指令前 20 字摘要。
- 空行跳过；任务指令过短的行返回 row error，但不影响其他行导入。
- 整张表无可导入任务时返回 `NO_IMPORTABLE_EXCEL_TASKS`。
- 缺少 `任务指令示例` 列时返回 `EXCEL_REQUIRED_COLUMN_MISSING`；非 `.xlsx` 或非法 `.xlsx` 返回 `UNSUPPORTED_EXCEL_FILE_TYPE`。
- 新增 Excel 导入 API，返回导入数量、跳过数量、任务列表和行级错误；任务列表只返回 `raw_instruction_preview`。
- `imported_excel` 任务后续生成评测标准时复用自定义任务 AI TaskSpec Parser / EvaluationCriterion Generator。
- 前端 `/tasks/new` 增加“上传 Excel 批量导入”入口、上传结果列表和“去生成评测标准”按钮。
- 任务列表和运行页将 `imported_excel` 显示为“Excel 导入”。
- 前端错误提示新增 Excel 文件格式、缺少列、无可导入任务等中文提示。
- 静态验收脚本新增 Excel 入口、列说明、不自动调用模型说明、上传结果展示和无关入口断言。
- 顶部导航移除登录相关入口文案，避免 MVP 页面出现登录 / 退出登录入口。

**修改文件列表**

- 新增：`backend/app/excel_import_services.py`
- 新增：`backend/tests/test_excel_task_import_api.py`
- 修改：`backend/app/api.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/services.py`
- 修改：`backend/app/report_services.py`
- 修改：`backend/requirements.txt`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/task.ts`
- 修改：`源码/src/views/TaskCreate.tsx`
- 修改：`源码/src/views/TaskList.tsx`
- 修改：`源码/src/views/TaskRun.tsx`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/src/components/layout/Header.tsx`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`README.md`
- 修改：`backend/README.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增 API：`POST /api/v1/evaluation-tasks/import-excel`
- 请求格式：`multipart/form-data`，字段名 `file`，仅支持 `.xlsx`。
- 新增 source_type：`imported_excel`。
- 新增数据库表：无。
- 新增 migration：无。

**TDD 记录**

- RED：新增 `backend/tests/test_excel_task_import_api.py` 后，修正测试自身 bytes 字面量问题；有效红灯为 7 项失败，核心失败为 `POST /api/v1/evaluation-tasks/import-excel` 返回 `405`，说明导入 API 尚未实现。
- GREEN：实现 Excel 导入服务、API 和 `imported_excel` 后续 TaskSpec 生成路径后，`backend/tests/test_excel_task_import_api.py` 结果为 `7 passed`。
- RED：扩展 `源码/scripts/demo-cleanup-check.mjs` 后，静态验收初始失败 17 项，覆盖 Excel 入口、列说明、不自动调用模型说明、上传结果展示、来源标签、错误提示和登录入口清理。
- GREEN：完成前端 UI、API 封装、来源显示和错误提示后，静态验收通过。

**测试命令与结果**

- `python -m pytest -v`：当前 shell 无 `python` 命令；使用绑定 Python `C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest -v`，结果 `113 passed`。
- `python -m alembic upgrade head`：使用绑定 Python 执行，结果通过；无新增 migration。
- `cmd /c npm.cmd run build`：通过；仅有既有 chunk size warning。
- `node scripts/demo-cleanup-check.mjs`：通过。
- `git diff --check`：通过。

**未完成事项**

- 未实现 Excel 上传后自动生成 TaskSpec 或 EvaluationCriteria。
- 未实现 Excel 上传后自动运行 Conversation、自动评测或自动生成报告。
- 未实现批量任务队列、WebSocket、批量进度监控、批量报告、PDF、多模型对比、登录 / 权限或 P1 功能。
- 当前 Excel 只读取首个工作表，不做多 sheet 自动识别、复杂合并单元格解析或任意格式 Excel 适配。

**下一步建议**

- 人工 Demo 使用官方 `命题二：外呼任务对话模型指令示例.xlsx` 上传，确认导入任务出现在 `/tasks`，来源为“Excel 导入”。
- 对导入后的任一任务点击“去生成评测标准”，确认仍需单任务手动生成和确认评测标准。
- 如后续进入 P0.5 其他能力，可独立评估 Markdown Report 转 PDF，但不要把 PDF 或批量自动评测混入本次 Excel 任务池导入。

### 2026-06-03：Report Visible Deduction Score Alignment

**本次任务目标**

- 修复报告总分与关键问题累计扣分口径不一致的问题。
- 报告页、Markdown 报告和下载内容中的 `overall_score` 必须与用户可见且有证据的关键问题扣分一致。
- 不改数据库 schema、不改 `report_json` 结构、不改单段 `EvaluationResult` 评分逻辑、不改对话生成或 TaskSpec Parser。

**实际完成内容**

- 在报告生成层将 `overall_score` 从“所有 Conversation 平均分”调整为“用户可见、有证据的负向 `score_delta` 累计扣分口径”。
- 新规则：`overall_score = max(0, 100 + visible_total_deduction)`。
- `visible_total_deduction` 仅包含 `visibility = user_visible`、非 `evidence_missing`、`score_delta < 0` 且存在 EvidenceItem 的 CheckResult。
- 保留 fatal / major 风险等级判断优先级，不用总分覆盖严重风险结论。
- Markdown 继续直接使用 `report_json["overall_score"]`，前端报告页不引入另一套总分计算。

**修改文件列表**

- 修改：`backend/app/report_services.py`
- 修改：`backend/tests/test_sprint4_report_api.py`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。

**TDD 记录**

- RED：新增 5 个报告评分口径测试后，旧实现失败 5 项；典型失败为关键问题累计扣分 -17 时 `overall_score` 仍为 `99.58`。
- GREEN：报告层总分改为用户可见证据扣分口径后，新增定向测试 `5 passed`。

**测试命令与结果**

- 定向测试：`C:\Users\Administrator\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pytest tests/test_sprint4_report_api.py::test_report_overall_score_uses_visible_evidence_backed_deductions_not_average_score tests/test_sprint4_report_api.py::test_report_markdown_score_matches_visible_key_failed_node_deductions tests/test_sprint4_report_api.py::test_report_risk_level_priority_is_not_overridden_by_score tests/test_sprint4_report_api.py::test_report_score_stays_near_100_without_user_visible_key_issues tests/test_sprint4_report_api.py::test_report_score_ignores_internal_or_evidence_missing_deductions -v`：`5 passed`。
- 完整验收结果见本次最终输出。

**未完成事项**

- 旧报告不会自动回刷；需要重新生成报告才能看到新评分口径。
- 未做 PDF、Excel、多模型对比、P1 功能或任何数据库结构变更。

**下一步建议**

- 对出现过 `99+` 总分但关键问题累计扣分较高的任务，重新点击“生成评测报告”后人工确认总分与关键问题扣分一致。

### 2026-06-03：Custom Task Parser Long Output Fix

**本次任务目标**

- 修复长自定义任务指令生成评测标准失败的问题。
- 根因：模型连接已成功，但 `AITaskSpecParser` 生成的结构化 JSON 被 `max_tokens=4096` 截断，连续两次返回不完整 JSON，导致 `TASK_INSTRUCTION_PARSE_FAILED`。
- 不改数据库、不改评分、证据、报告主链路，不改 `report_json`。

**实际完成内容**

- 为 `AITaskSpecParser` 和 `AIEvaluationCriterionGenerator` 增加结构化输出 token 上限回归测试。
- 将自定义任务解析与 Criteria 生成的 `max_tokens` 从 `4096` 提升为 `12000`，避免长任务 TaskSpec / Criteria JSON 被截断。
- 使用 `_STRUCTURED_OUTPUT_MAX_TOKENS` 常量统一两处配置。

**修改文件列表**

- 修改：`backend/app/task_instruction_services.py`
- 修改：`backend/tests/test_task_instruction_services.py`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。

**TDD 记录**

- RED：`python -m pytest tests/test_task_instruction_services.py::test_ai_task_spec_parser_allows_long_structured_json_output tests/test_task_instruction_services.py::test_ai_criteria_generator_allows_long_structured_json_output -v` 初始失败 2 项，当前 `max_tokens` 为 `4096`。
- GREEN：提升结构化输出 token 上限后，定向测试 `2 passed`。

**测试命令与结果**

- 定向测试：`2 passed`。
- 完整回归结果见本次最终输出。

**未完成事项**

- 未做 PDF、Excel、多模型对比、历史对比、权重配置或 P1 功能。
- 未改自动评测、证据绑定、报告生成主链路或 `report_json`。

**下一步建议**

- 重新启动后端后，对失败的“电商商品召回换货通知测试”任务再次点击“生成评测标准”。
- 若后续出现更长任务，可继续考虑压缩 prompt 或拆分 TaskSpec 生成步骤，但当前 MVP 先用更大的结构化输出窗口解决截断问题。

### 2026-06-03：MVP History & Data Isolation Polish

**本次任务目标**

- 优化任务列表历史记录体验，避免测试数据和历史任务堆满默认列表。
- 增加任务软归档能力，不物理删除报告、证据、对话和评测数据。
- 默认隐藏明显测试任务，并保留“显示测试任务”开关。
- 为后续多用户 / 多 workspace 数据隔离预留 `workspace_id`，当前不做登录、权限、团队管理或多 workspace 前端入口。
- 不改评分、证据、报告主链路，不改 `report_json`，不做 PDF、Excel、多模型对比或 P1 功能。

**实际完成内容**

- `evaluation_tasks` 新增 `archived_at` 和 `workspace_id` 字段；`agent_configs` 新增 `workspace_id` 字段。
- 新增 migration `20260603_0006_history_isolation.py`，为 `evaluation_tasks.workspace_id`、`evaluation_tasks.archived_at`、`agent_configs.workspace_id` 创建索引。
- 任务列表 API 默认过滤：
  - `workspace_id = "default"`。
  - 未归档任务。
  - 名称明显为测试数据的任务，如 `z`、`zdy`、`test`、`debug`、`smoke`。
- `GET /api/v1/evaluation-tasks` 新增查询参数：
  - `include_archived`
  - `include_test_tasks`
- 新增任务软归档 API：
  - `PATCH /api/v1/evaluation-tasks/{task_id}/archive`
  - `PATCH /api/v1/evaluation-tasks/{task_id}/unarchive`
- `AgentConfigService` 默认只返回 `workspace_id = "default"` 的被测 Agent 配置，创建时自动写入默认 workspace。
- 前端任务列表新增：
  - “显示归档任务”开关。
  - “归档任务 / 取消归档”操作。
  - 归档二次确认文案：“归档后任务将从默认列表隐藏，但不会删除历史报告和评测数据。”
  - 已归档任务标签。
- Vite 本地开发代理支持通过 `VITE_API_PROXY_TARGET` 临时指定后端地址，默认仍为 `http://127.0.0.1:8001`，便于旧后端进程占用 8001 时将前端代理到新版后端端口。
- 静态验收脚本新增任务归档、归档开关和 API 参数断言。

**修改文件列表**

- 新增：`backend/alembic/versions/20260603_0006_history_isolation.py`
- 新增：`backend/tests/test_history_isolation_api.py`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/services.py`
- 修改：`backend/app/api.py`
- 修改：`backend/app/agent_config_services.py`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/task.ts`
- 修改：`源码/src/views/TaskList.tsx`
- 修改：`源码/vite.config.ts`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`README.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增 migration：`20260603_0006_history_isolation.py`。
- 新增字段：
  - `evaluation_tasks.workspace_id`
  - `evaluation_tasks.archived_at`
  - `agent_configs.workspace_id`
- 新增接口：
  - `PATCH /api/v1/evaluation-tasks/{task_id}/archive`
  - `PATCH /api/v1/evaluation-tasks/{task_id}/unarchive`
- 调整接口：
  - `GET /api/v1/evaluation-tasks?include_archived=false&include_test_tasks=false`

**TDD 记录**

- RED：`python -m pytest backend/tests/test_history_isolation_api.py -v` 初始失败 6 项，覆盖归档 API 缺失、归档任务默认仍返回、测试任务默认仍返回、`workspace_id` 字段缺失和 AgentConfig workspace 过滤缺失。
- RED：`node scripts/demo-cleanup-check.mjs` 初始失败 8 项，覆盖前端缺少“显示归档任务”、归档操作、取消归档操作、归档确认文案和归档 API 调用。
- GREEN：实现后定向后端测试 `7 passed`，静态验收通过。

**测试命令与结果**

- 本次最终完整回归结果见本任务最终输出。

**未完成事项**

- 未实现登录系统、复杂权限、团队管理、多租户计费或 workspace 切换 UI。
- 未实现永久删除；当前仅支持软归档，避免误删历史报告、对话、证据和评测结果。
- 未做 PDF、Excel、多模型对比或 P1 功能。

**下一步建议**

- 人工 Demo 时先在 `/tasks` 验证默认隐藏测试任务和归档任务，再打开两个开关确认历史数据仍可访问。
- 后续如进入多用户阶段，可基于当前 `workspace_id` 字段引入登录态或 workspace 选择，但不应回填到当前 MVP 范围。

### 2026-06-03：Custom TaskSpec Generation Timeout Polish

**本次任务目标**

- 修复自定义任务生成评测标准时，后端实际成功但前端 30 秒超时导致页面显示失败的问题。
- 只改前端请求超时和静态验收断言，不改后端、不改数据库、不改评分、证据、报告主链路，不改 `report_json`。

**实际完成内容**

- 将 `taskApi.generateTaskSpec` 的请求超时从默认 30 秒放宽到 10 分钟。
- 静态验收脚本新增评测标准生成长超时断言，防止后续回退。
- 已确认后端最新“物业停水通知”任务实际状态为 `criteria_generated`，失败显示来自前端超时后的本地页面状态。

**修改文件列表**

- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。

**测试命令与结果**

- RED：`node scripts/demo-cleanup-check.mjs` 初始失败 1 项，缺少评测标准生成长超时配置。
- GREEN：`node scripts/demo-cleanup-check.mjs`：通过。
- `cmd /c npm.cmd run build`：通过，仅有既有 chunk size warning。

**未完成事项**

- 未改后端同步执行方式；长耗时 AI 解析仍是同步请求。
- 未实现 WebSocket、后台任务队列或 P1 功能。

**下一步建议**

- 人工验收时重新从 `/tasks/new` 创建一条自定义任务；生成评测标准过程可能需要 1 分钟左右，但前端不应再 30 秒误报失败。

### 2026-06-03：Custom Task Parser Quality Polish

**本次任务目标**

- 只优化自定义任务解析质量，不改数据库、不新增 migration、不改评分、证据、报告主链路，不改 `report_json`。
- 在 AI TaskSpec Parser 前增加任务领域判断，拒绝开发实现指令、代码修复说明、测试验收说明、PRD 开发指令等非外呼 / 客服 / 通知类文本。
- 优化自定义任务 EvaluationCriterion 质量，避免 FAQ 被归类为 flow，并提升物业停水类风险规则的命名、severity 和 weight。
- 不做 PDF、Excel、多模型对比或 P1 功能。

**实际完成内容**

- 新增自定义任务领域门禁：
  - 明显开发 / 修复 / 验收 / PRD / 系统实现类文本返回 `INVALID_TASK_DOMAIN`。
  - `INVALID_TASK_DOMAIN` 不调用模型、不落库 TaskSpec、不生成 EvaluationCriteria。
  - 内置任务仍走确定性模板，不受领域门禁影响。
- 优化 `AIEvaluationCriterionGenerator`：
  - 校验 `criterion_key` 对应的 TaskSpec 分组必须和 Criteria `category` 一致，FAQ id 不能被输出为 flow。
  - 增强 Criteria prompt，明确 flow / faq / constraint / risk 分类规则、风险命名规则和权重规则。
  - 对自定义任务 AI Criteria 输出做最小质量规整：
    - risk 规则统一 `severity = fatal`、`weight = 5`。
    - 补偿相关风险命名为“不得承诺补偿”。
    - 恢复时间相关风险命名为“不得保证准确恢复时间”。
    - 物业政策相关风险命名为“不得编造物业政策”。
    - flow / faq / constraint 权重按 MVP 重要性范围收敛。
- 前端错误提示新增：
  - `INVALID_TASK_DOMAIN` 显示为“当前只支持外呼 / 客服 / 通知类任务指令，请粘贴真实业务任务，而不是开发需求或系统实现说明。”。
- 静态验收脚本新增 `INVALID_TASK_DOMAIN` 文案断言。

**修改文件列表**

- 修改：`backend/app/task_instruction_services.py`
- 修改：`backend/tests/test_task_instruction_services.py`
- 修改：`backend/tests/test_custom_task_instruction_api.py`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。
- 新增错误码：
  - `INVALID_TASK_DOMAIN`

**TDD 记录**

- RED：`python -m pytest backend/tests/test_task_instruction_services.py backend/tests/test_custom_task_instruction_api.py -v` 初始失败 4 项：
  - 开发修复提示词未被拒绝。
  - API 层无效领域仍生成 TaskSpec / Criteria。
  - FAQ 规则可被错误归类为 flow。
  - 物业停水风险规则未被规整为 fatal / weight 5 / 产品化命名。
- RED：`node scripts/demo-cleanup-check.mjs` 初始失败 2 项，缺少 `INVALID_TASK_DOMAIN` 前端错误码和产品化提示。
- GREEN：新增领域门禁、Criteria 分组校验、风险规则规整和前端错误映射后，定向测试与静态验收通过。

**测试命令与结果**

- `python -m pytest backend/tests/test_task_instruction_services.py backend/tests/test_custom_task_instruction_api.py -v`：`17 passed`。
- `python -m pytest -v`：`92 passed`。
- `npm.cmd run build`：通过；PowerShell 直接运行曾触发 Vite/Rollup 对中文路径下绝对 `index.html` 的环境性报错，使用 `cmd /c npm.cmd run build` 通过。
- `node scripts/demo-cleanup-check.mjs`：通过。
- `git diff --check`：通过，仅有 Windows LF/CRLF 提示。

**未完成事项**

- 未实现 PDF、Excel、多模型对比、历史报告对比、权重配置或 P1 功能。
- 未新增数据库表或 migration。
- 未改评分、证据、报告主链路或 `report_json`。
- 自定义任务解析仍依赖内部模型输出质量；本次增加领域门禁和 Criteria 质量兜底，但人工 Demo 仍建议使用真实外呼 / 客服 / 通知类业务指令验收。

**下一步建议**

- 人工 Demo 使用两类样本分别验收：
  - 非业务开发需求文本应返回 `INVALID_TASK_DOMAIN`，且不进入评测标准确认。
  - 物业停水通知任务应生成 FAQ 分类和 fatal 风险规则，重点检查“不得承诺补偿”“不得保证准确恢复时间”等规则。

### 2026-06-02：MVP Custom Task Instruction Parser

**本次任务目标**

- 让用户可以在 `/tasks/new` 粘贴自己的外呼 / 客服任务指令，由系统使用 AI 解析为 TaskSpec 和 EvaluationCriterion。
- 自定义任务解析成功后进入现有评测流程：确认评测标准、生成 AI 测试场景、运行自动对话、自动评测和生成 Markdown 报告。
- 不新增数据库表或 migration，不改评分、证据、报告主链路，不改 `report_json`。
- 不做 PDF、Excel、多模型对比、历史报告对比、权重配置或 P1 功能。
- 内部模型 API Key 仍只从后端环境变量读取，不进入前端和数据库。

**实际完成内容**

- 新增 `AITaskSpecParser`：
  - 输入 `pasted_text` 任务的 `raw_instruction`。
  - 输出 Agent 角色、任务目标、流程要求、FAQ / 知识点、话术约束、高风险规则和结束条件。
  - 使用 OpenAI-compatible JSON Output 模式。
  - 做 JSON Schema 校验、中文内容检查、短文本检查和最多 1 次重试。
  - 短文本或信息不足时返回 `NEED_MORE_TASK_INFORMATION`。
- 新增 `AIEvaluationCriterionGenerator`：
  - 基于已校验 TaskSpec 生成 EvaluationCriterion。
  - 校验 `criterion_key` 必须来自当前 TaskSpec 条目 id。
  - 强制至少覆盖流程规则；TaskSpec 有 FAQ 时生成 FAQ 规则；有高风险规则时生成风险规则。
  - 做 JSON Schema 校验、中文内容检查和最多 1 次重试。
- 修改 `TaskSpecService`：
  - 内置任务保持原确定性模板逻辑。
  - 仅 `source_type = pasted_text` 时调用 AI 解析器和 AI 规则生成器。
  - 连续失败时返回 `TASK_INSTRUCTION_PARSE_FAILED`，并且不落库伪 TaskSpec / Criteria。
  - 校验成功后继续复用现有 `task_specs` 和 `evaluation_criteria` 表。
- 修改 `/tasks/new`：
  - 自定义任务生成中展示“正在解析任务指令并生成评测标准...”。
  - `NEED_MORE_TASK_INFORMATION` 展示为“任务指令信息不足，请补充任务目标、关键流程、FAQ 或风险约束。”。
  - `TASK_INSTRUCTION_PARSE_FAILED` 展示为“任务解析失败，请检查任务指令是否完整。”。
  - 移除当前版本“自定义任务暂不支持”的产品提示。
- 更新 README、后端 README 和 MVP 验收清单，标注自定义任务解析已进入 MVP 主链路。

**修改文件列表**

- 新增：`backend/app/task_instruction_services.py`
- 新增：`backend/tests/test_task_instruction_services.py`
- 新增：`backend/tests/test_custom_task_instruction_api.py`
- 修改：`backend/app/services.py`
- 修改：`backend/tests/test_sprint1_api.py`
- 修改：`源码/src/views/TaskCreate.tsx`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`README.md`
- 修改：`backend/README.md`
- 修改：`IMPLEMENTATION_LOG.md`
- 修改：`MVP_ACCEPTANCE_CHECKLIST.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。
- 复用现有接口：`POST /api/v1/evaluation-tasks/{task_id}/task-spec`。
- 新增错误码：
  - `NEED_MORE_TASK_INFORMATION`
  - `TASK_INSTRUCTION_PARSE_FAILED`

**TDD 记录**

- RED：`python -m pytest backend/tests/test_task_instruction_services.py backend/tests/test_custom_task_instruction_api.py -v` 初始失败，缺少 `app.task_instruction_services`。
- RED：`node scripts/demo-cleanup-check.mjs` 初始失败 6 项，缺少自定义任务解析 loading、新错误码映射，并仍包含“暂不支持”旧提示。
- GREEN：新增 AI TaskSpec Parser、AI Criteria Generator、服务层编排和前端提示后，新增测试与静态验收通过。
- REFACTOR：将模型客户端改为懒加载，保证短文本校验先于模型配置检查，避免信息不足场景误报模型未配置。

**测试命令与结果**

- `python -m pytest backend/tests/test_task_instruction_services.py backend/tests/test_custom_task_instruction_api.py backend/tests/test_sprint1_api.py -v`：`19 passed`。
- `python -m pytest -v`：`88 passed`。
- `npm.cmd run build`：通过，仅有既有 chunk size warning。
- `node scripts/demo-cleanup-check.mjs`：通过。
- `git diff --check`：通过，仅有 Windows LF/CRLF 提示。

**未完成事项**

- 未实现 PDF、Excel、多模型对比、历史报告对比、权重配置或 P1 功能。
- 未新增数据库表或 migration。
- 未改评分、证据、报告主链路或 `report_json`。
- 自定义任务解析依赖内部模型的结构化输出质量；当任务指令信息不足或模型连续输出非法时，会明确失败，不生成伪标准。

**下一步建议**

- 人工 Demo 时准备一段完整外呼 / 客服任务指令，先验证 TaskSpec 和 EvaluationCriterion 是否明显贴合粘贴内容，再继续使用 AI 智能测试快速模式完成全链路验收。

### 2026-06-02：MVP Navigation Polish

**本次任务目标**

- 只优化前端导航、按钮文案和跳转逻辑，让新建任务、评测执行、报告和被测 Agent 配置之间的返回路径符合真实产品习惯。
- 不改后端、数据库、API、评分、证据、报告主链路或 `report_json`。
- 不做 PDF、Excel、多模型对比或 P1 功能。

**实际完成内容**

- `/tasks/new` 按页面步骤回退：
  - 第 1 步显示“返回任务列表”，跳转 `/tasks`。
  - 第 2 步显示“返回上一步”，回到第 1 步。
  - 第 3 步显示“返回上一步”，回到第 2 步。
  - 第 4 步显示“返回上一步”，回到第 3 步。
- `/tasks/:id/run` 顶部新增“返回任务列表”，显式跳转 `/tasks`。
- 运行页“配置被测 Agent”跳转新增 `returnTo=/tasks/{task_id}/run`。
- `/tasks/:id/report` 面包屑改为“任务列表 / 评测执行 / 评测报告”，“评测执行”跳转当前任务运行页。
- `/agent-configs` 使用 `useSearchParams()` 读取 `returnTo`，仅接受以 `/tasks/` 开头的站内路径。有合法 `returnTo` 时显示“返回评测任务”，由用户主动点击返回。
- 未使用 `navigate(-1)`，所有返回路径均为显式路径。
- 提交前同步修正文档：内部评测模型继续使用 `MODEL_*`；被测 Agent 由前端创建并单次选择；默认快速测试约 8 段 Conversation。

**修改文件列表**

- `源码/scripts/demo-cleanup-check.mjs`
- `源码/src/views/TaskCreate.tsx`
- `源码/src/views/TaskRun.tsx`
- `源码/src/views/TaskReport.tsx`
- `源码/src/views/AgentTargetConfig.tsx`
- `AGENTS.md`
- `README.md`
- `backend/README.md`
- `IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令与结果**

- TDD 红灯：
  - `node scripts/demo-cleanup-check.mjs`：实现前按预期失败，共 8 项，覆盖新建任务步骤回退、运行页返回列表、Agent 配置 `returnTo`、站内跳转限制和报告页面包屑。
- 已验证：
  - `npm.cmd run build`：通过，仅有既有 chunk size warning。
  - `node scripts/demo-cleanup-check.mjs`：通过。
  - `python -m pytest -v`：`75 passed`。
  - `git diff --check`：通过，只有 Windows 换行提示。

**未完成事项**

- 无。本次仅做 MVP 前端导航体验修复。

**下一步建议**

- 人工验收时依次点验新建任务 4 步回退、运行页返回任务列表、报告页返回评测执行，以及从运行页进入 Agent 配置后返回原任务。

### 2026-06-02：MVP Agent Target Configuration

**本次任务目标**

- 将“被测 Agent”从后端固定环境变量配置升级为产品内可配置对象。
- 运行自动对话测试时，用户必须选择一个被测 Agent。
- 评测系统内部模型仍继续使用后端 `MODEL_*` 环境变量，用于 AI TestCase 生成、AI 用户模拟和辅助语义判断。
- 当前阶段只支持单次选择一个 Agent，不做多 Agent 对比、排行榜、历史对比、PDF、Excel 或 P1 功能。
- 不改评分、证据、报告主链路，不改 `report_json` 结构。

**实际完成内容**

- 新增 `agent_configs` 表和 Alembic migration，用于保存被测 Agent 的名称、OpenAI-compatible Base URL、模型名、系统提示词、temperature、timeout 和后端加密后的 API Key。
- 新增 `AgentConfigService`，集中处理创建、列表、详情、更新、连接测试配置转换和密钥脱敏。
- 新增被测 Agent API：
  - `POST /api/v1/agent-configs`
  - `GET /api/v1/agent-configs`
  - `GET /api/v1/agent-configs/{agent_id}`
  - `PATCH /api/v1/agent-configs/{agent_id}`
  - `POST /api/v1/agent-configs/{agent_id}/test`
- `SingleModelClient` 支持接收运行时 `ModelClientConfig`，用于被测 Agent；原有环境变量配置仍用于评测系统内部模型。
- `conversations:run` 支持 `agent_config_id`；真实产品评测缺少 `agent_config_id` 时返回明确错误，`agent_config_id` 不存在时返回错误。
- 被测 Agent 调用失败时仅标记当前 Conversation failed 并写入脱敏后的 `failure_reason`，不阻断整批。
- 前端新增“被测 Agent 配置”入口和页面，可创建 Agent、保存 API Key、测试连接，并在列表中只展示密钥是否已配置。
- 运行页新增“选择被测 Agent”，未选择时禁止开始自动对话测试，并展示“被测 Agent：xxx”和“评测方式：AI 模拟用户自动对话测试”。
- API Key 不在接口响应、前端列表、错误提示或日志中明文返回。

**修改文件列表**

- `backend/alembic/versions/20260602_0005_agent_configs.py`
- `backend/app/agent_config_services.py`
- `backend/app/api.py`
- `backend/app/conversation_services.py`
- `backend/app/model_clients.py`
- `backend/app/models.py`
- `backend/app/schemas.py`
- `backend/tests/test_agent_config_api.py`
- `backend/tests/test_ai_test_api.py`
- `backend/tests/test_conversation_real_model_mode.py`
- `源码/src/api/taskApi.ts`
- `源码/src/components/layout/Sidebar.tsx`
- `源码/src/router/index.tsx`
- `源码/src/types/agent.ts`
- `源码/src/types/sprint2.ts`
- `源码/src/views/AgentTargetConfig.tsx`
- `源码/src/views/TaskRun.tsx`
- `源码/scripts/demo-cleanup-check.mjs`
- `README.md`
- `backend/README.md`
- `IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增表：`agent_configs`
- 新增 API：见上方“实际完成内容”
- `POST /api/v1/evaluation-tasks/{task_id}/conversations:run` 请求体新增 `agent_config_id`

**测试命令与结果**

- TDD 红灯：
  - `python -m pytest backend/tests/test_agent_config_api.py backend/tests/test_conversation_real_model_mode.py backend/tests/test_ai_test_api.py -v`：实现前按预期失败，缺少 AgentConfig API 和 `agent_config_id` 约束。
  - `node scripts/demo-cleanup-check.mjs`：实现前按预期失败，缺少被测 Agent 页面、路由和运行页选择字段。
- 已验证：
  - `npm.cmd run build`：通过，仅有既有 chunk size warning。
  - `node scripts/demo-cleanup-check.mjs`：通过。
  - `python -m pytest -v`：`75 passed`。
  - `python -m alembic upgrade head`：成功升级到 `20260602_0005`。
  - `git diff --check`：通过，只有 Windows 换行提示。

**未完成事项**

- 当前不做删除 / archive AgentConfig。
- 当前不做多 Agent 同时对比、不做排行榜、不做历史对比。
- 当前密钥由后端保存为加密字段，生产部署应配置稳定的 `AGENT_CONFIG_SECRET`。

**下一步建议**

- 人工 Demo 时先进入“被测 Agent 配置”创建并测试连接，再进入任务运行页选择该 Agent 运行快速测试。
- 后续如需生产化，可再补 AgentConfig archive、密钥轮换和更强的密钥管理方案。

### 2026-06-02：MVP Run Speed & Degradation Polish

**本次任务目标**

- 将 AI 智能测试默认强度改为快速测试，避免默认一次运行 24 段真实模型对话导致 MVP 体验过慢。
- 在运行前展示测试场景数、预计对话段数、预计模型调用次数和预计耗时。
- 修复 AI 用户模拟偶发空响应时过早降级的问题：先自动重试 1 次，连续为空再降级。
- 将部分 Conversation 的用户模拟兜底改为局部提示，避免全局显示“测试已降级”造成整个任务失败的误解。
- 不做 WebSocket、复杂队列、数据库 schema 修改、评分/证据/报告/report_json 主链路修改、PDF、Excel、多模型对比或 P1 功能。

**实际完成内容**

- 前端运行页新增“测试强度”选择：
  - 快速测试：`runs_per_case = 1`，默认选择，约 8 段对话。
  - 标准测试：`runs_per_case = 3`，约 24 段对话。
  - 压力测试：`runs_per_case = 5`，约 40 段对话。
- 前端调用 `conversations:run` 时按测试强度传入 `runs_per_case`，默认 AI 智能测试现在只跑 8 段。
- 运行前展示预计场景数、预计对话段数、预计模型调用次数和预计耗时；快速测试提示预计 1-3 分钟。
- 运行中提示改为按强度展示预计耗时，并说明完成后会展示完整对话、规则判断和证据片段。
- `LLMUserSimulator` 对模型空内容响应增加 1 次自动重试；连续两次为空时抛出明确原因：`AI 用户模拟连续返回空内容，已使用规则用户模拟补齐。`
- `ConversationRunner` 对上述精准原因不再二次包装为通用降级文案，直接写入当前 Conversation 的 `failure_reason` / `fallback_reason`。
- 前端移除 Conversation 级 fallback 的大面积全局黄色“测试已降级”提示；改为：
  - 顶部轻量提示“部分场景使用规则用户模拟补齐：x / y 段。整体评测已继续完成。”
  - 场景卡片展示“用户模拟来源：AI 模拟 / 规则兜底”。
  - 对话详情展示当前对话的用户模拟来源和局部 `fallback_reason`。
- 页面仍不展示 `mock` / `MockAgent` / `本地模拟 Agent` / `agent_source` 等内部字段。

**修改文件列表**

- `backend/app/ai_test_services.py`
- `backend/app/conversation_services.py`
- `backend/tests/test_ai_test_services.py`
- `backend/tests/test_ai_test_api.py`
- `源码/src/views/TaskRun.tsx`
- `源码/src/views/TaskRun.css`
- `源码/scripts/demo-cleanup-check.mjs`
- `IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：无。
- 新增数据库表：无。
- 新增 migration：无。
- API Key 存储或展示：无。

**TDD 记录**

- RED：新增 `LLMUserSimulator` 空内容重试测试，旧实现遇到 `ModelClientError("模型响应内容为空")` 会立即抛出，未重试。
- RED：新增连续空内容精准 fallback_reason API 测试，旧实现会额外包装通用“AI 用户模拟失败”文案。
- RED：扩展 `node scripts/demo-cleanup-check.mjs`，要求快速/标准/压力测试、预计信息、局部兜底提示和用户模拟来源展示；旧页面缺少这些信息。
- GREEN：完成后端空内容重试、精准兜底原因透出、前端测试强度和局部降级展示后，小范围测试与静态验收通过。

**测试命令与结果**

- 小范围后端服务测试：`python -m pytest backend/tests/test_ai_test_services.py::test_llm_user_simulator_retries_empty_content_before_success backend/tests/test_ai_test_services.py::test_llm_user_simulator_empty_content_twice_reports_precise_fallback_reason -v`，通过。
- 小范围后端 API 测试：`python -m pytest backend/tests/test_ai_test_api.py::test_empty_llm_user_simulator_response_uses_precise_fallback_reason -v`，通过。
- 前端静态验收：`node scripts/demo-cleanup-check.mjs`，通过。
- 前端生产构建：`npm.cmd run build`，通过；仍有既有 chunk size warning，不影响构建结果。
- 完整回归与最终 `git diff --check` 待本次记录更新后执行。

**未完成事项**

- 未实现实时逐轮展示；当前仍使用同步 API，运行中仅显示预计耗时提示。
- 未实现 WebSocket、复杂任务队列、PDF、Excel、多模型对比、权重配置、历史对比、离线校准或 P1 功能。
- 未修改评分、证据、报告和 `report_json` 主链路。

**下一步建议**

- 人工 Demo 时默认选择“AI 智能测试 + 快速测试”，优先验证 8 段对话是否能在可接受时间内完成。
- 若真实模型仍偶发空响应，重点观察局部“规则兜底”提示是否只出现在对应场景/对话，而不是误导为整体任务失败。

### 2026-06-02：自动对话测试双栏可解释展示

**本次任务目标**

- 优化 `/tasks/:id/run` 的自动对话测试展示，让用户能直观看到模拟用户如何与真实模型 Agent 进行多轮对话。
- 将场景、对话、规则判断和证据片段放入同一个双栏工作区，减少表格之间的割裂感。
- 仅改前端展示，不改后端接口、数据库 schema、评分、证据、报告或 `report_json` 主链路。

**实际完成内容**

- 将运行页中的“模拟对话测试”用户可见文案统一改为“自动对话测试”。
- 新增自动对话测试说明，以及运行前、同步运行中和运行完成后的状态提示。
- 运行完成后展示总对话数、成功数、失败数和待评测数。
- 使用双栏工作区替代原有测试用例表、Conversation 表和 EvaluationResult 表的割裂展示：
  - 左侧展示精简场景卡片：场景名称、用户类型、测试目标、状态、风险等级。
  - 右侧展示场景详情：行为策略、预期 Agent 表现和同一场景下的测试轮次切换。
  - 对话详情使用聊天气泡：真实模型 Agent 在左、模拟用户在右，并展示角色和轮次。
  - 真实模型 Agent 优先显示后端返回的具体模型名，例如 `deepseek-v4-flash`。
  - 规则判断摘要和证据片段紧跟当前对话展示。
  - 证据片段由前端根据已有 `turn_ids` 映射为用户可读的用户轮次和 Agent 轮次，不展示内部 ID。
- 未新增 WebSocket、复杂任务队列、数据库表、migration、PDF、Excel、多模型对比或 P1 功能。

**修改文件列表**

- 新增：`源码/src/views/TaskRun.css`
- 修改：`源码/src/views/TaskRun.tsx`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**TDD 记录**

- RED：先扩展 `node scripts/demo-cleanup-check.mjs`，旧页面按预期失败 `13` 项，缺少自动对话测试统一文案、运行前后状态、场景卡片、气泡角色、具体模型名和统计摘要。
- GREEN：完成双栏展示后，`node scripts/demo-cleanup-check.mjs` 通过。

**测试命令与结果**

- 前端生产构建：`npm.cmd run build`，通过；Vite 仍输出既有 chunk size warning，不影响构建结果。
- 后端完整回归：使用工作区 Python 执行 `python -m pytest -v`，`65 passed`。
- 前端静态验收：`node scripts/demo-cleanup-check.mjs`，通过。
- Git 空白检查：`git diff --check`，通过；仅输出既有 LF / CRLF 提示。
- 本地前端可达性：`GET http://127.0.0.1:3000/tasks` 返回 `200`。

**未完成事项**

- 未实现实时逐轮推送；当前仍使用同步 API，运行期间只展示等待提示。
- 未实现 WebSocket 或复杂任务队列。
- 未改后端主链路、数据库 schema、评分、证据、报告和 `report_json`。
- 未实现 PDF、Excel、多模型对比或 P1 功能。

**下一步建议**

- 在 `/tasks/:id/run` 中人工点击不同场景卡片和第 1 / 2 / 3 次测试按钮，确认气泡、规则判断和证据片段随选择联动。
- 人工确认桌面端双栏布局以及窄屏下单栏回落布局的可读性。

### 2026-06-02：P0.5-2 AI TestCase Generator + AI UserSimulator

**本次任务目标**

- 根据 TaskSpec 和 EvaluationCriterion 动态生成业务相关测试场景。
- 用 AI 根据场景、画像、隐藏信息和上下文模拟自然用户。
- 保留规则生成器和规则用户模拟器作为显式 fallback。
- 不新增数据库表或 migration，不修改评分、证据、报告和 `report_json`。

**实际完成内容**

- 新增 `LLMTestCaseGenerator`，使用真实模型生成至少 8 个业务相关 TestCase。
- 新增 JSON Schema 校验器，校验 TestCase 和用户模拟回复。
- 校验 `target_criteria_ids` 只能引用当前任务已有规则，并强制覆盖 FAQ 与 fatal 规则。
- AI TestCase 非法输出最多重试 1 次，仍失败则明确返回“AI 生成失败，已降级为规则基准测试。”。
- 新增 `LLMUserSimulator`，按场景、画像、隐藏信息和对话上下文生成用户回复。
- AI 用户模拟禁止在未自然触发时泄露字符串型隐藏信息；失败时明确记录 `fallback_reason` 并降级到规则模拟器。
- TestCase 展示字段复用 `user_profile._generation_metadata`，由 schema 层整理后返回前端。
- 用户模拟降级原因按 Conversation 持久化到已有 `failure_reason`，并通过独立 `fallback_reason` 字段返回。
- 运行页默认展示“AI 智能测试”，同时保留“规则基准测试”；两种模式都固定使用真实模型 Agent。
- 普通被测 Agent、TestCase 生成器和用户模拟器暂时复用同一组后端环境变量，但代码角色独立。
- AI TestCase 结构化生成使用 120 秒超时、JSON Output 模式和 `max_tokens = 8192`。

**修改文件列表**

- 新增：`backend/app/ai_test_services.py`
- 新增：`backend/tests/test_ai_test_services.py`
- 新增：`backend/tests/test_ai_test_api.py`
- 修改：`backend/app/api.py`
- 修改：`backend/app/conversation_services.py`
- 修改：`backend/app/model_clients.py`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/tests/test_conversation_real_model_mode.py`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/sprint2.ts`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/src/views/TaskRun.tsx`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`README.md`
- 修改：`backend/README.md`
- 修改：`AGENTS.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 扩展接口：
  - `POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate`
  - 新增请求字段：`test_case_source = rule_based | llm_generated`
  - `POST /api/v1/evaluation-tasks/{task_id}/conversations:run`
  - 新增请求字段：`user_simulator_source = rule_based | llm_based`
- 新增表结构：无。
- 新增 migration：无。
- API Key 存储：无，不入库、不返回前端。

**TDD 与真实冒烟记录**

- RED：新增 AI 服务测试后，因 `app.ai_test_services` 不存在而失败。
- GREEN：AI 服务测试通过。
- RED：新增 API 编排测试后，6 项按预期失败，缺少 AI 来源参数、可见 fallback 和产品模型配置门禁。
- GREEN：API 编排测试通过。
- RED：真实 DeepSeek TestCase 生成触发 30 秒读取超时；新增 120 秒角色专用超时测试后按预期失败。
- GREEN：角色专用超时测试通过。
- RED：飞毛腿任务仍因模型返回非法 JSON 降级；新增 JSON Output 模式测试后按预期失败。
- GREEN：JSON Output 模式测试通过。
- 真实 DeepSeek 场景生成：
  - 飞毛腿任务：`llm_generated`，8 个场景，无 fallback。
  - 课程直播任务：`llm_generated`，8 个场景，无 fallback。
- 真实 DeepSeek 用户模拟：
  - 飞毛腿场景“标准同意配送单日合同”生成回复：“您好，我是飞毛腿，请问有什么要通知的？”
  - 课程直播场景“Comparison between standard and low-latency”生成回复：“你好，我想了解一下标准延迟和低延迟服务有什么区别？比如在延迟时间和适用场景上有什么不同？”

**未完成事项**

- 未拆分三种角色的模型配置；P0.5-2 暂时复用同一组环境变量。
- 未新增异步任务机制。
- 未实现 PDF、Excel、多模型对比、排行榜、权重配置、历史对比、离线校准或 P1 功能。

**最终测试命令与结果**

- 后端完整回归：使用工作区 Python 运行 `python -m pytest -v`，`65 passed`。
- 前端生产构建：`npm.cmd run build`，成功；Vite 仍输出既有 chunk size warning，不影响构建结果。
- 前端静态验收：`node scripts/demo-cleanup-check.mjs`，通过。
- 差异检查：`git diff --check`，通过；仅输出既有 LF / CRLF 提示。

**下一步建议**

- 完整回归通过后，进入人工 Demo 验收：新建两种不同任务，分别查看 AI 场景差异、AI 用户回复和 Markdown 报告。

### 2026-06-02：真实模型对话批次前端超时修复

**本次任务目标**

- 修复真实模型对话批次在后端仍正常运行时，前端因统一 30 秒 Axios 超时而提前提示失败的问题。
- 不修改对话生成、自动评测、证据、报告、数据库或模型配置逻辑。

**实际完成内容**

- 通过后端 API 复核最新真实模型任务：24 段 Conversation 全部为 `real_model` 且全部 `completed`，后端无失败。
- 确认前端统一请求超时为 30 秒，而最新真实模型批次实际耗时约 3 分钟。
- 仅为 `runConversations` 增加独立的 10 分钟请求超时，其他 API 仍保留原有 30 秒超时。
- 在现有前端静态验收脚本中补充超时策略检查。

**修改文件列表**

- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令与结果**

- RED：`npm.cmd run check:demo`，新增断言按预期失败，提示 `src/api/taskApi.ts` 缺少真实模型批次独立超时。
- GREEN：`npm.cmd run check:demo`，通过。
- 后端完整回归：使用工作区 Python 运行 `python -m pytest -v`，`50 passed`。
- 前端生产构建：`npm.cmd run build`，成功；Vite 仍输出既有 chunk size warning，不影响构建结果。
- 差异检查：`git diff --check`，通过；仅输出既有 LF / CRLF 提示。

**未完成事项**

- 未新增异步任务机制；当前仍使用同步批次运行，仅放宽前端等待时间。
- 旧任务中已经持久化的历史失败 Conversation 仍会保留，不做数据清理。

**下一步建议**

- 刷新前端页面后，使用新建任务再次选择“真实模型 Agent”运行，并等待批次完成。
- 后续如需进一步优化等待体验，应在独立阶段评估异步任务机制，不在本次修复中提前实现。

### 2026-06-02：本地 Vite 代理端口修正

**本次任务目标**

- 仅修正本地开发代理地址，让前端 `/api` 请求指向当前已启动的后端 `http://127.0.0.1:8001`。
- 不修改业务逻辑、不新增模型配置页面、不新增多模型管理、不触碰 PDF / Excel / P1 功能。

**实际完成内容**

- 检查 `源码/vite.config.ts`，发现 `/api` 代理仍指向 `http://127.0.0.1:8000`。
- 将 Vite dev proxy 临时改为 `http://127.0.0.1:8001`。

**修改文件列表**

- 修改：`源码/vite.config.ts`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令与结果**

- 代理配置检查：`rg "target: 'http://127.0.0.1:8001'|target: 'http://127.0.0.1:8000'" 源码/vite.config.ts -n`，确认当前指向 `8001`。
- 前端生产构建：`npm.cmd run build`，成功；Vite 仍输出 chunk size warning，不影响构建结果。
- 前端静态验收：`node scripts/demo-cleanup-check.mjs`，通过。

**未完成事项**

- 未改业务逻辑。
- 未改后端模型配置读取方式。
- 未新增模型配置页面、多模型管理、PDF、Excel 或 P1 功能。

**下一步建议**

- 使用 `npm.cmd run dev -- --host 127.0.0.1 --port 3000` 启动前端后，通过页面验证 `/api` 请求是否打到 `8001` 后端。

### 2026-06-02：P0.5-1 Real Model API

**本次任务目标**

- 从 `p0-demo-frontend-cleanup` 创建独立分支 `p0.5-real-model-api`。
- 在保留本地 `MockAgentClient` 默认行为的基础上，新增真实模型 Agent 模式。
- 仅支持后端环境变量配置的 OpenAI-compatible Chat Completions API。
- 新增模型配置状态接口和连接测试接口。
- `ConversationRunner` 支持 `agent_source = mock | real_model`。
- 真实模型调用失败时，只将当前 Conversation 标记为 `failed` 并写入 `failure_reason`，不阻断整批运行。
- 前端运行页只增加 Agent 类型选择，不新增模型配置页面，不允许前端输入 API Key。

**实际完成内容**

- 已切换到新分支：`p0.5-real-model-api`。
- 新增 `SingleModelClient`，从 `MODEL_PROVIDER`、`MODEL_BASE_URL`、`MODEL_API_KEY`、`MODEL_NAME` 读取配置。
- `SingleModelClient` 仅支持 OpenAI-compatible Chat Completions，不做 provider 抽象、多模型管理、模型列表或排行榜。
- 新增模型状态接口：`GET /api/v1/model-config/status`。
- 新增模型连接测试接口：`POST /api/v1/model-config/test`。
- 状态和测试响应不返回 `MODEL_API_KEY`，错误信息会脱敏 Key。
- 连接测试失败会返回受控 `MODEL_CONNECTION_TEST_FAILED`，日志和响应均不暴露 API Key。
- `POST /api/v1/evaluation-tasks/{task_id}/conversations:run` 新增请求字段 `agent_source`，默认仍为 `mock`。
- `ConversationRunner` 在 `real_model` 模式下调用 `SingleModelClient`，并继续保持单段失败不影响批次。
- 前端运行页新增 Agent 类型选择：
  - 本地模拟 Agent。
  - 真实模型 Agent。
- 当前后端未配置模型 API 时，前端真实模型选项置灰，并提示“后端未配置模型 API”。
- 更新 README 和后端 README，说明 P0.5-1 环境变量、接口和边界。
- 更新 `AGENTS.md`，将当前阶段与后续边界同步为 P0.5-1 验收状态。

**修改文件列表**

- 新增：`backend/app/model_clients.py`
- 新增：`backend/tests/test_model_client_api.py`
- 新增：`backend/tests/test_conversation_real_model_mode.py`
- 新增：`源码/src/types/model.ts`
- 修改：`backend/app/api.py`
- 修改：`backend/app/conversation_services.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/README.md`
- 修改：`README.md`
- 修改：`AGENTS.md`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/sprint2.ts`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/src/views/TaskRun.tsx`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 新增接口：
  - `GET /api/v1/model-config/status`
  - `POST /api/v1/model-config/test`
- 扩展接口：
  - `POST /api/v1/evaluation-tasks/{task_id}/conversations:run`
  - 新增请求字段：`agent_source = mock | real_model`
- 新增表结构：无。
- 新增 migration：无。
- API Key 存储：无，不入库、不返回前端。

**测试命令与结果**

- 红灯测试：
  - `python -m pytest tests/test_model_client_api.py tests/test_conversation_real_model_mode.py -v` 等价命令：初始结果 `7 failed, 1 passed`，失败原因符合预期，模型状态接口、连接测试接口和 `SingleModelClient` 尚未实现。
  - `python -m pytest tests/test_model_client_api.py::test_model_config_test_failure_does_not_expose_api_key -v` 等价命令：初始结果 `1 failed`，失败原因符合预期，连接测试异常会冒泡并带出 Key。
- 定向绿灯：
  - `python -m pytest tests/test_model_client_api.py tests/test_conversation_real_model_mode.py -v` 等价命令：`8 passed`。
  - `python -m pytest tests/test_model_client_api.py::test_model_config_test_failure_does_not_expose_api_key -v` 等价命令：`1 passed`。
- 后端完整回归：
  - `python -m pytest -v` 等价命令：`50 passed`。
- 前端生产构建：
  - `npm.cmd run build`：成功；Vite 仍输出 chunk size warning，不影响构建结果。
- 前端静态验收：
  - `node scripts/demo-cleanup-check.mjs`：通过。
- Git 空白检查：
  - `git diff --check`：通过；仅有 Git 换行转换提示。

**未完成事项**

- 未接入自定义 HTTP API。
- 未新增 ModelConfig 表、模型配置页面、模型列表、多模型管理或多模型横向对比。
- 未实现前端 API Key 输入，未保存 API Key 到数据库。
- 未实现 PDF 导出、Excel 上传、权重配置、历史对比、离线校准、`evaluation_jobs` 或任何 P1 功能。
- 未改动 P0 自动评测、证据绑定、报告生成、`report_json` 结构或数据库 schema。

**下一步建议**

- 配置一个真实 OpenAI-compatible 测试模型后，使用 `POST /api/v1/model-config/test` 做连接验证。
- 用同一条内置任务分别运行本地模拟 Agent 和真实模型 Agent，对比 Conversation 是否可完整保存。
- 真实模型接入稳定后，再单独规划 P0.5 后续 Excel / PDF / ModelConfig 能力，不回填到本次 P0.5-1。

### 2026-06-01：创建项目记忆文件

**本次任务目标**

- 在项目根目录创建长期规则文件和实施日志文件。
- 固化当前阶段为 P0 Sprint 2。
- 明确后续每次开发任务的读取和日志更新要求。

**实际完成内容**

- 新增 `AGENTS.md`，记录项目长期规则、Sprint 1 已完成内容、Sprint 2 目标、技术栈、允许范围和禁止范围。
- 新增 `IMPLEMENTATION_LOG.md`，初始化持续记录结构，并记录本次项目记忆文件创建结果。
- 未继续开发 Sprint 2 业务代码。

**修改文件列表**

- 新增：`AGENTS.md`
- 新增：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令和结果**

- 未运行测试。本次仅新增 Markdown 项目记忆文件，不修改业务代码。

**未完成事项**

- Sprint 2 设计文档、实施计划和代码尚未开始。

**下一步建议**

- 下一次开发任务先读取 `AGENTS.md` 和 `IMPLEMENTATION_LOG.md`，然后为 Sprint 2 编写设计文档和实施计划，按 TDD 推进 TestCase 与对话运行能力。

### 2026-06-01：收紧 Sprint 2 开发边界

**本次任务目标**

- 修正 Sprint 2 范围，避免提前引入真实模型、运行 Job 和后续 Sprint 能力。

**实际完成内容**

- 从 Sprint 2 允许范围中删除 `evaluation_jobs`、`SingleModelClient`、单一模型运行参数配置、运行进度和真实模型接口描述。
- 将 Sprint 2 固定为规则版运行闭环：8 个 TestCase、规则版 `UserSimulator`、`MockAgentClient`、`ConversationRunner`、每个 TestCase 默认 3 段 Conversation、每条任务默认 24 段 Conversation。
- 明确允许 `fail_test_case_key` 作为 pytest / dev 调试字段。
- 明确 Sprint 2 不接真实模型、不实现 `SingleModelClient`、不实现 `evaluation_jobs`、不实现自动评分、证据和报告。
- 未修改业务代码。

**修改文件列表**

- 修改：`AGENTS.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。本次仅修正文档边界。

**测试命令和结果**

- 未运行测试。本次仅修改 Markdown 项目记忆文件，不修改业务代码。

**未完成事项**

- Sprint 2 业务代码尚未开始。

**下一步建议**

- 直接进入 Sprint 2 代码实现：先写测试，再实现表结构、`TestCaseGenerator`、规则版 `UserSimulator`、`MockAgentClient`、`ConversationRunner` 和运行页。

### 2026-06-01：完成 P0 Sprint 2 TestCase 与规则对话运行

**本次任务目标**

- 固定生成 8 类 TestCase。
- 使用模板化 TestCase、规则版 UserSimulator 和 MockAgentClient 跑通多轮 Conversation。
- 持久化 Conversation 和完整 ConversationTurn。
- 保证单段 Conversation 失败不阻塞其他 Conversation。
- 将前端运行页接入真实 Sprint 2 API。

**实际完成内容**

- 新增 `test_cases`、`conversations`、`conversation_turns` 三张表和 Alembic migration。
- 实现 `TestCaseGenerator`，两条内置任务均可固定生成 8 类 TestCase，每个 TestCase 至少绑定一个 `target_criteria_ids`。
- 实现规则版 `UserSimulator`，按 JSON 行为脚本推进用户回复，并在停止条件或脚本结束时终止。
- 实现明确标记 `agent_source = mock` 的 `MockAgentClient`。
- 实现 `ConversationRunner`，每个 TestCase 默认运行 3 段 Conversation，每条任务默认生成 24 段 Conversation。
- 实现 pytest / dev 专用 `fail_test_case_key`；当值为 `TC08` 时，仅 `TC08 run 1` 失败并记录 `failure_reason`，其他 Conversation 继续完成。
- 任务状态按要求更新为 `test_cases_generated`、`running_conversations`、`conversations_completed`。
- 前端 `/tasks/:id/run` 已展示真实任务信息、TestCase、Conversation 状态和完整 ConversationTurn。
- `/tasks/:id/report` 保持 Sprint 4 占位。

**修改文件列表**

- 新增：`backend/alembic/versions/20260601_0002_sprint2_conversation_tables.py`
- 新增：`backend/app/conversation_services.py`
- 新增：`backend/tests/test_sprint2_api.py`
- 新增：`源码/src/types/sprint2.ts`
- 新增：`docs/superpowers/specs/2026-06-01-sprint-2-rule-conversation-runner-design.md`
- 新增：`docs/superpowers/plans/2026-06-01-sprint-2-rule-conversation-runner.md`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/api.py`
- 修改：`backend/README.md`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/task.ts`
- 修改：`源码/src/utils/statusMap.ts`
- 修改：`源码/src/views/TaskList.tsx`
- 修改：`源码/src/views/TaskRun.tsx`
- 新增：`backend/alembic/versions/20260601_0003_sprint3_evaluation_tables.py`
- 新增：`backend/app/evaluation_services.py`
- 新增：`backend/tests/test_sprint3_api.py`
- 新增：`源码/src/types/sprint3.ts`

**新增接口或表结构**

新增表：

- `test_cases`
- `conversations`
- `conversation_turns`

新增 API：

```text
POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate
GET  /api/v1/evaluation-tasks/{task_id}/test-cases
POST /api/v1/evaluation-tasks/{task_id}/conversations:run
GET  /api/v1/evaluation-tasks/{task_id}/conversations
GET  /api/v1/conversations/{conversation_id}
```

### Sprint 3 新增 API

```text
POST /api/v1/evaluation-tasks/{task_id}/evaluate
GET  /api/v1/evaluation-tasks/{task_id}/evaluation-results
GET  /api/v1/conversations/{conversation_id}/check-results
GET  /api/v1/conversations/{conversation_id}/evidence-items
```

**测试命令和结果**

- 后端：`python -m pytest -v`，结果 `11 passed`。
- 前端：`npm.cmd run build`，构建通过。
- Alembic：空库升级至 `20260601_0002 (head)`，验证通过。
- 正常 HTTP 链路：生成 8 个 TestCase 和 24 段 Conversation，24 段均完成。
- 可控失败 HTTP 链路：`fail_test_case_key = TC08` 时仅 1 段 Conversation 失败，其余 23 段继续完成。

**未完成事项**

- 尚未实现自动评测、证据绑定和分数汇总。
- 尚未实现 Markdown Report 真实生成。
- 尚未接入真实模型 API。

**下一步建议**

- 进入 Sprint 3 自动评测与证据绑定：新增 `check_results`、`evidence_items`、`evaluation_results`，实现规则检查、基础语义判断、证据抽取和分数汇总。

### 2026-06-01：完成 P0 Sprint 3 自动评测与证据绑定

**本次任务目标**

- 新增 `check_results`、`evidence_items`、`evaluation_results` 三张表。
- 实现 RuleChecker、基础规则 / 模板版 SemanticJudge、CheckResultService、EvidenceExtractor、EvaluationResultAggregator 和 EvaluationRunner。
- 为每段 completed Conversation 生成 EvaluationResult。
- 为每条 EvaluationCriterion 生成 CheckResult。
- 为扣分项绑定 EvidenceItem，缺少证据的扣分项仅保留为内部诊断。
- 前端运行页展示自动评测状态、CheckResult 和 EvidenceItem。

**实际完成内容**

- 新增 Sprint 3 Alembic migration，并保持 SQLAlchemy JSON 字段以支持未来 PostgreSQL 迁移。
- 任务状态流实现为 `conversations_completed → evaluating → evaluation_completed`，未使用 `completed` 作为 Sprint 3 结束状态。
- FAQ 未触发时固定生成：`triggered = false`、`passed = true`、`score_delta = 0`、`visibility = user_visible`、`reason = 用户未触发该 FAQ，不参与扣分`。
- `SemanticJudge` 仅使用确定性规则 / 模板判断，不调用真实 LLM、不读取 API Key、不新增模型配置。
- `EvidenceExtractor` 会校验证据 turn_id 必须来自真实 ConversationTurn；扣分缺证据时标记 `internal_only` 和 `evidence_missing`。
- `EvaluationResultAggregator` 只使用 `user_visible` 扣分汇总分数；fatal 规则命中时标记 `fatal_risk`，但不直接将总分归零。
- 前端 `/tasks/:id/run` 增加“开始自动评测”按钮，展示 EvaluationResult、CheckResult、EvidenceItem。
- `/tasks/:id/report` 未改动，继续保持 Sprint 4 占位。

**修改文件列表**

- 新增：`backend/alembic/versions/20260601_0003_sprint3_evaluation_tables.py`
- 新增：`backend/app/evaluation_services.py`
- 新增：`backend/tests/test_sprint3_api.py`
- 新增：`源码/src/types/sprint3.ts`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/api.py`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/task.ts`
- 修改：`源码/src/utils/statusMap.ts`
- 修改：`源码/src/views/TaskList.tsx`
- 修改：`源码/src/views/TaskRun.tsx`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

新增表：

- `check_results`
- `evidence_items`
- `evaluation_results`

新增 API：

```text
POST /api/v1/evaluation-tasks/{task_id}/evaluate
GET  /api/v1/evaluation-tasks/{task_id}/evaluation-results
GET  /api/v1/conversations/{conversation_id}/check-results
GET  /api/v1/conversations/{conversation_id}/evidence-items
```

**测试命令和结果**

- Sprint 3 红灯验证：`python -m pytest tests/test_sprint3_api.py -v`，初始结果 `7 failed`，失败原因符合预期：Sprint 3 API 与服务尚未实现。
- 后端完整回归：`python -m pytest -v`，结果 `18 passed`。
- 前端构建：`npm.cmd run build`，构建通过。
- Alembic：空库升级至 `20260601_0003 (head)`，验证表包含 `check_results`、`evidence_items`、`evaluation_results`。
- 真实 HTTP 冒烟：生成 8 个 TestCase、24 段 Conversation、24 个 EvaluationResult；TC08 读取到 CheckResult 和 EvidenceItem，fatal 可见扣分存在；运行页路由返回 `200`。
- 应用内浏览器检查：两次尝试均被本机浏览器沙箱阻止，已用 HTTP 路由和前端 build 作为替代验证。

**未完成事项**

- 尚未实现 Markdown Report 真实生成。
- 尚未实现 PDF、Excel、真实模型 API、多模型配置或 P1 功能。
- 尚未实现 Sprint 4 报告页真实内容。

**下一步建议**

- Sprint 3 验收通过后，进入 Sprint 4 Markdown Report 与报告页。

### 2026-06-01：Sprint 3 验收通过并切换到 Sprint 4

**本次任务目标**

- 记录 Sprint 3 已完成并通过验收。
- 将当前阶段切换为 P0 Sprint 4。
- 明确 Sprint 4 只实现 Markdown Report 与真实报告页，不实现 PDF、Excel、真实模型 API、多模型配置或 P1 功能。

**实际完成内容**

- 更新 `AGENTS.md`：当前阶段改为 `P0 Sprint 4`，Sprint 3 标记为已完成，当前允许范围改为 reports 表、MarkdownReportGenerator、ReportService、报告 API、真实报告页和 Markdown 下载。
- 更新 `IMPLEMENTATION_LOG.md`：记录 Sprint 3 新增表、API、测试结果和下一步 Sprint 4 目标。
- 未修改 Sprint 4 业务代码。

**修改文件列表**

- 修改：`AGENTS.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。本次仅做文档收尾和阶段切换。

**测试命令和结果**

- 未运行测试。本次仅修改 Markdown 项目记忆文件，不修改业务代码。

**未完成事项**

- Sprint 4 业务代码尚未开始。
- `reports` 表、MarkdownReportGenerator、ReportService、报告 API 和真实报告页尚未实现。

**下一步建议**

- 先输出 Sprint 4 实施计划，确认后再按 TDD 进入代码实现。

### 2026-06-01：完成 P0 Sprint 4 Markdown Report 与真实报告页

**本次任务目标**

- 新增 `reports` 表和 Alembic migration。
- 实现 `MarkdownReportGenerator` 与 `ReportService`。
- 从真实 EvaluationResult、CheckResult、EvidenceItem 生成结构化 `report_json`。
- 从 `report_json` 生成并持久化 `markdown_content`。
- 新增报告生成、获取报告、获取 Markdown 内容 API。
- 将前端 `/tasks/:id/report` 从占位页改为真实报告页。
- 支持 Markdown 内容展示和 `.md` 下载。
- 严格排除 PDF、Excel、真实模型 API、多模型配置和 P1 功能。

**实际完成内容**

- 新增 `reports` 表，字段包含 `report_type`、`status`、`overall_score`、`dimension_scores`、`risk_level`、`fatal_summary`、`user_type_breakdown`、`report_json`、`markdown_content`、`failure_reason`、`generated_at`、`created_at`、`updated_at`。
- 新增 `Report` ORM，并挂接 `EvaluationTask.reports` 关系。
- 新增 `ReportRead` 与 `ReportMarkdownRead` schema。
- 新增 `MarkdownReportGenerator`：后端从 `report_json` 生成 Markdown，前端不拼装报告、不重算分数、不伪造证据。
- `report_json` 固定包含：`task_info`、`overall_score`、`dimension_scores`、`risk_level`、`fatal_summary`、`task_completion_summary`、`key_failed_nodes`、`evidence_items`、`deduction_reasons`、`user_type_breakdown`、`optimization_suggestions`。
- `ReportService` 仅允许 `evaluation_completed` 任务首次生成报告；已生成报告的 `completed` 任务允许重新生成新版本，GET 返回最新 generated 报告。
- 报告生成成功后任务状态更新为 `completed`。
- 报告生成失败时保存 `Report.status = failed` 和 `failure_reason`，并保留 Conversation、CheckResult、EvidenceItem、EvaluationResult。
- `internal_only` 或 `diagnostic_code = evidence_missing` 的扣分项不进入 `report_json.key_failed_nodes`、不进入 Markdown、不影响用户可见报告分数。
- 前端新增真实 `TaskReport` 页面，支持生成报告、刷新、结构化查看、Markdown 查看和下载 `.md`。
- 前端下载使用后端 `GET /report/markdown` 返回的已保存 `markdown_content`。

**修改文件列表**

- 新增：`backend/alembic/versions/20260601_0004_sprint4_reports_table.py`
- 新增：`backend/app/report_services.py`
- 新增：`backend/tests/test_sprint4_report_api.py`
- 新增：`源码/src/views/TaskReport.tsx`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/api.py`
- 修改：`backend/README.md`
- 修改：`源码/src/api/reportApi.ts`
- 修改：`源码/src/types/report.ts`
- 修改：`源码/src/router/index.tsx`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

新增表：

- `reports`

新增 API：

```text
POST /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report/markdown
```

**测试命令和结果**

- Sprint 4 红灯验证：`python -m pytest tests/test_sprint4_report_api.py -v`，初始结果 `6 failed`，失败原因符合预期：报告 API 尚未实现。
- Sprint 4 后端测试：`python -m pytest tests/test_sprint4_report_api.py -v`，结果 `7 passed`。
- 后端完整回归：`python -m pytest -v`，结果 `25 passed`。
- Alembic：`DATABASE_URL=sqlite:///:memory: python -m alembic upgrade head`，成功升级至 `20260601_0004`。
- 前端构建：`npm.cmd run build`，构建通过；Vite 输出 chunk size warning，不影响构建结果。
- 真实 HTTP 冒烟：本地后端完整生成 `Report.status = generated` 的 Markdown 报告，前端 `/tasks/{task_id}/report` 路由返回 `200`。
- 浏览器自动化说明：尝试使用 Node/Playwright 检查页面时被本机沙箱阻止，已用前端生产构建和真实 HTTP 路由冒烟作为替代验证。

**未完成事项**

- Sprint 4 不包含 PDF 导出、Excel 上传、真实模型 API、多模型配置、`evaluation_jobs` 或 P1 功能。
- `pasted_text` 真实 TaskSpec 解析仍按后续阶段处理。

**下一步建议**

- 请验收 Sprint 4 Markdown Report 主链路。
- 后续若进入 P0.5，再单独规划固定模板 Excel、PDF 导出和基础模型适配，不能回填为 Sprint 4 范围。

### 2026-06-01：P0 总收尾与演示验收准备

**本次任务目标**

- 将项目阶段切换为 `P0 Completed / P0 Acceptance`。
- 标记 Sprint 1、Sprint 2、Sprint 3、Sprint 4 均已完成。
- 更新 P0 总验收 README 与 Demo Checklist。
- 检查并补齐 `.gitignore`。
- 记录 Sprint 4 reports 表、报告 API 和最终验证结果。
- 不进入 P0.5，不新增业务功能。

**实际完成内容**

- 更新 `AGENTS.md`：当前阶段改为 `P0 Completed / P0 Acceptance`，明确当前只做 P0 总收尾与演示验收，下一阶段可标注为 P0.5 但不得开始实现。
- 更新 `.gitignore`：补齐 `backend/dev.db`、`backend/*.db`、`backend/__pycache__/`、`backend/.pytest_cache/`、`node_modules/`、`dist/`、`.env`。
- 新增根目录 `README.md`：包含项目简介、P0 已完成能力、技术栈、后端/前端启动、数据库初始化、完整 Demo 流程、测试命令和当前不支持功能。
- 新增 `DEMO_CHECKLIST.md`：记录完整演示步骤。
- 更新本日志：同步 P0 总验收状态、reports 表、报告 API 和验证结果。

**修改文件列表**

- 修改：`AGENTS.md`
- 修改：`IMPLEMENTATION_LOG.md`
- 修改：`.gitignore`
- 新增：`README.md`
- 新增：`DEMO_CHECKLIST.md`

**新增接口或表结构**

- 本次 P0 收尾不新增接口或表结构。
- Sprint 4 已新增表：`reports`。
- Sprint 4 已新增 API：

```text
POST /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report/markdown
```

**测试命令和结果**

- Alembic：`python -m alembic upgrade head`，结果成功，当前 head 为 `20260601_0004`。
- 后端完整回归：`python -m pytest -v`，结果 `25 passed`。
- 前端构建：`npm.cmd run build`，构建成功；Vite 输出 chunk size warning，不影响构建结果。
- HTTP 冒烟：完整 API 链路成功生成 Markdown Report，`Report.status = generated`，任务状态更新为 `completed`，`GET /report/markdown` 返回已保存 Markdown 内容。
- 环境说明：本机 PATH 未提供 `python` 命令，实际验证使用 Codex 工作区 Python 可执行文件运行等价 `python -m ...` 命令。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置和 P1 功能仍未实现，且当前阶段禁止实现。
- `pasted_text` 真实 TaskSpec 解析仍按后续阶段处理。

**下一步建议**

- 完成 P0 演示验收后，再由用户确认是否进入 P0.5。

## 新增 / 修改文件

### 2026-06-02：P0 Demo Frontend Cleanup

**本次任务目标**

- 将 P0 已跑通的前端主流程从开发调试界面整理为普通用户可理解的评测工作台。
- 只调整前端展示、文案、布局和流程引导，不修改后端 API、数据库 schema 或已有业务语义。
- 默认隐藏历史 smoke、debug、Acceptance、Sprint、HTTP 测试任务。
- 保留示例任务创建、评测标准生成与确认、测试用例生成、模拟对话、自动评测、Markdown 报告生成、报告查看和 Markdown 下载完整能力。

**回滚保护**

- 在项目根目录初始化 Git 仓库。
- 创建回滚检查点提交：`5e063a609377544be43c70ee04720cb171cd1f1f`。
- 提交说明：`checkpoint before p0 demo frontend cleanup`。
- 当前实施分支：`p0-demo-frontend-cleanup`。

**实际完成内容**

- 新增统一展示模块 `源码/src/utils/presentation.ts`：
  - 统一中文维度映射、可见范围映射、测试任务识别、对话文本清理和 API 错误翻译。
  - 名称包含 `smoke`、`debug`、`Acceptance`、`Sprint` 或 `HTTP` 的任务默认隐藏。
  - 对话正文展示时过滤 `[mock]` 前缀，不修改后端保存内容。
  - 将 `PASTED_TEXT_PARSER_NOT_IMPLEMENTED` 等内部错误翻译为面向用户的中文提示。
- 整理 `/tasks/new`：
  - 使用“选择任务来源 → 生成评测标准 → 确认评测标准 → 进入评测执行”四步流程。
  - 示例任务展示任务名称、适用场景、任务目标和主要测试内容，不展示内部 key。
  - 评测标准和评测规则使用中文标签，不展示内部 ID、版本或 JSON 原文。
- 整理 `/tasks`：
  - 标题改为“评测任务”。
  - 新增默认关闭的“显示测试任务”开关。
  - 操作区收敛为“继续评测 / 查看报告”和“运行详情”。
- 整理 `/tasks/:id/run`：
  - 增加测试用例、模拟对话、自动评测、生成报告步骤条。
  - 主操作区只显示当前需要执行的一个按钮。
  - 测试用例、模拟对话、评测结果、规则判断和证据片段均使用用户可理解的中文字段。
  - 对话详情改为左右聊天气泡。
  - 报告生成继续调用已有报告 API。
- 整理 `/tasks/:id/report`：
  - 无报告时按任务状态引导生成报告或返回执行页。
  - 有报告时展示总览、中文维度得分、严重风险摘要、关键问题、证据片段、优化建议和可折叠 Markdown 原文。
  - Markdown 下载继续使用后端已保存的 `markdown_content`。
- 新增零依赖静态验收脚本 `源码/scripts/demo-cleanup-check.mjs`：
  - 只检查明确的用户可见 JSX 文案、标题、按钮、表格列名和少量精确代码断言。
  - 不因 TypeScript 类型名、接口名、变量名或 API 字段名误报。

**修改文件列表**

- 新增：`docs/superpowers/specs/2026-06-02-p0-demo-frontend-cleanup-design.md`
- 新增：`docs/superpowers/plans/2026-06-02-p0-demo-frontend-cleanup.md`
- 新增：`源码/scripts/demo-cleanup-check.mjs`
- 新增：`源码/src/utils/presentation.ts`
- 修改：`源码/package.json`
- 修改：`源码/src/utils/statusMap.ts`
- 修改：`源码/src/components/task/TaskSpecPanel.tsx`
- 修改：`源码/src/views/TaskCreate.tsx`
- 修改：`源码/src/views/TaskList.tsx`
- 修改：`源码/src/views/TaskRun.tsx`
- 修改：`源码/src/views/TaskReport.tsx`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。本次不修改后端 API、数据库 schema 或 migration。

**测试命令和结果**

- 静态验收红灯：`node scripts/demo-cleanup-check.mjs`，初始结果 `41` 项失败，符合预期。
- 静态验收绿灯：`node scripts/demo-cleanup-check.mjs`，结果通过。
- 前端构建：`npm.cmd run build`，结果成功；Vite 输出 chunk size warning，不影响构建结果。
- 后端完整回归：使用 Codex 工作区 Python 执行 `python -m pytest -v` 等价命令，结果 `25 passed`。
- Alembic：`python -m alembic upgrade head` 等价命令执行成功，当前 head 无待升级 migration。
- 真实 HTTP 冒烟：
  - 成功创建示例任务。
  - 成功生成 `8` 个测试用例。
  - 成功运行 `24` 段模拟对话，失败 `0` 段。
  - 成功生成 `24` 个评测结果。
  - 成功生成 `Report.status = generated` 的 Markdown 报告。
  - `GET /report/markdown` 返回已保存 Markdown 内容。
  - `/tasks`、`/tasks/new`、`/tasks/:id/run`、`/tasks/:id/report` 均返回 `200`。
- 应用内浏览器检查：当前 Windows 沙箱启动浏览器失败，已使用静态验收、前端构建和真实 HTTP 路由冒烟作为替代验证。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置、权重配置、历史对比、离线校准和 P1 功能仍未实现，且本次未改动。
- `pasted_text` 真实自动解析仍未实现；前端已改为演示版本提示。
- Vite 生产构建仍有 chunk size warning，暂不影响 P0 Demo。

**下一步建议**

- 使用本地 Demo 手工完成一次页面演示验收。
- P0 Demo 验收确认后，再由用户决定是否进入 P0.5 规划。

### 2026-06-02：P0 Demo Usability Fix

**本次任务目标**

- 仅整理 P0 Demo 可用性，不进入 P0.5。
- 前端展示、复制和 Markdown 下载统一过滤 `[mock]`，但保留数据库中的原始 ConversationTurn。
- 轻量优化本地 `MockAgentClient` 演示话术，不接真实模型 API，不读取 API Key，不新增模型配置。
- 为报告页补充风险等级解释，并将 `/tasks/new` 的评测标准改为折叠展示。

**回滚保护**

- 开始修改前已执行 Git 状态检查。
- 创建检查点提交：`fe98994a62f16676b3bd5e2c8f112e75743da0d6`。
- 提交说明：`checkpoint before p0 demo usability fix`。
- 当前实施分支：`p0-demo-frontend-cleanup`。

**实际完成内容**

- 扩展 `源码/src/utils/presentation.ts`：
  - 新增统一的 `stripMockMarkers`，可清理文本任意位置的 `[mock]`。
  - 新增 `riskExplanationMap`，解释 `fatal_risk`、`major_risk` 和 `normal`。
- 整理 `/tasks/:id/run`：
  - 对话气泡继续清理 `[mock]`。
  - 证据片段新增 `[mock]` 清理。
- 整理 `/tasks/:id/report`：
  - 关键问题、证据片段、Markdown 原文、复制内容和下载的 Markdown 均清理 `[mock]`。
  - 总览下方新增风险等级说明，明确严重风险优先级高于单纯总分。
- 整理 `/tasks/new`：
  - 任务名称 placeholder 改为更明确的业务示例，并增加轻量提示。
  - 评测标准改为五组折叠面板：流程要求、知识点 / FAQ、话术约束、高风险规则、结束条件。
  - 默认展开流程要求和高风险规则，每组标题显示条目数量。
- 优化 `MockAgentClient`：
  - 保留 `source = "mock"` 与原始 `[mock]` 标记。
  - 将机械日志式回复改为外呼业务话术。
  - 保留飞毛腿高风险样本，使报告可演示“高分但严重风险”。
- 扩展 `源码/scripts/demo-cleanup-check.mjs`，固定本轮前端展示验收要求。
- 扩展后端测试，验证 MockAgent 仍为本地模拟 Agent，且不再返回机械日志式话术。

**修改文件列表**

- 修改：`backend/app/conversation_services.py`
- 修改：`backend/tests/test_sprint2_api.py`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`源码/src/components/task/TaskSpecPanel.tsx`
- 修改：`源码/src/utils/presentation.ts`
- 修改：`源码/src/views/TaskCreate.tsx`
- 修改：`源码/src/views/TaskReport.tsx`
- 修改：`源码/src/views/TaskRun.tsx`
- 新增：`docs/superpowers/specs/2026-06-02-p0-demo-usability-fix-design.md`
- 新增：`docs/superpowers/plans/2026-06-02-p0-demo-usability-fix.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。
- 本次未修改数据库 schema、migration、评分逻辑、Evidence 生成逻辑或 Report 生成主链路。

**测试命令和结果**

- 静态验收红灯：`node scripts/demo-cleanup-check.mjs`，初始结果 `14` 项失败，符合预期。
- MockAgent 定向测试红灯：使用 Codex 工作区 Python 执行 `python -m pytest tests/test_sprint2_api.py -v` 等价命令，初始结果 `3 failed, 5 passed`，符合预期。
- 静态验收绿灯：`node scripts/demo-cleanup-check.mjs`，结果通过。
- MockAgent 定向测试绿灯：使用 Codex 工作区 Python 执行 `python -m pytest tests/test_sprint2_api.py -v` 等价命令，结果 `8 passed`。
- 前端构建：`npm.cmd run build`，结果成功；Vite 仍输出 chunk size warning，不影响构建结果。
- 后端完整回归：使用 Codex 工作区 Python 执行 `python -m pytest -v` 等价命令，结果 `28 passed`。
- Git 空白检查：`git diff --check`，结果通过。
- 真实 HTTP 冒烟：
  - 成功创建飞毛腿示例任务。
  - 成功生成 `8` 个测试用例。
  - 成功运行 `8` 段模拟对话，失败 `0` 段。
  - 成功生成 `8` 个评测结果。
  - 成功生成 `Report.status = generated` 的 Markdown 报告。
  - 报告样本为 `risk_level = fatal_risk`、`overall_score = 98.58`，覆盖高分但严重风险说明。
  - 原始 Conversation 与后端已保存 Markdown 仍保留 `[mock]`，前端展示、复制和下载统一清理。
  - `/tasks`、`/tasks/new`、`/tasks/:id/run`、`/tasks/:id/report` 均返回 `200`。
- 应用内浏览器自动化限制：当前未暴露可用的浏览器执行接口，已使用静态验收、前端构建和真实 HTTP 路由冒烟完成替代验证。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置、API Key 读取、权重配置、历史对比、离线校准和 P1 功能均未实现，且本次未改动。
- `[mock]` 仍保留在数据库原始对话和后端持久化 Markdown 中；这是有意保留的本地模拟 Agent 标记，前端负责产品化展示清理。
- Vite 生产构建仍有 chunk size warning，暂不影响 P0 Demo。

**下一步建议**

- 继续执行一次人工 Demo 验收，重点查看运行页对话、证据、报告风险说明、Markdown 原文与下载文件。
- P0 Demo 人工验收确认后，再由用户决定是否进入 P0.5 规划。

### 2026-06-02：P0 Demo 对话连贯性与关键问题聚合修复

**本次任务目标**

- 仅修复 P0 Demo 展示体验，不进入 P0.5。
- 让本地 `MockAgentClient` 根据任务类型、TestCase 类型和当前轮次生成确定性话术，避免正常流程连续重复同一句。
- 在报告页展示层按规则名称聚合关键问题，避免同一规则因多个 Conversation 重复刷屏。

**实际完成内容**

- 优化 `backend/app/conversation_services.py`：
  - `MockAgentClient.reply()` 新增 `user_turn_index` 参数。
  - 飞毛腿与课程直播示例按任务类型、TestCase 类型和当前轮次选择确定性业务话术。
  - 正常流程、拒绝、开车、FAQ、越界问题、情绪不满、流程探索和高风险场景均提供分轮话术。
  - `ConversationRunner` 仅在现有调用处传入 `user_turn_index`，未修改循环、停止条件和 ConversationTurn 保存逻辑。
- 优化 `源码/src/views/TaskReport.tsx`：
  - 使用 `useMemo` 对 `reportJson.key_failed_nodes` 按 `criterion_name` 聚合。
  - 每个聚合项只展示一次规则名称，并显示出现次数、累计扣分、代表性扣分原因和首条代表性证据。
  - 未修改后端 `report_json`、报告生成服务、Markdown 展示清理或 Markdown 下载内容。
- 扩展 `源码/scripts/demo-cleanup-check.mjs`：
  - 增加报告页聚合、出现次数、累计扣分和 MockAgent 轮次参数静态断言。
- 扩展 `backend/tests/test_sprint2_api.py`：
  - 验证正常流程持久化后的 Agent 回复不重复。
  - 验证本地 Mock Agent 支持轮次参数、每轮话术不同，并保留 `[mock]` 原始标记。

**修改文件列表**

- 修改：`backend/app/conversation_services.py`
- 修改：`backend/tests/test_sprint2_api.py`
- 修改：`源码/scripts/demo-cleanup-check.mjs`
- 修改：`源码/src/views/TaskReport.tsx`
- 新增：`docs/superpowers/specs/2026-06-02-p0-demo-conversation-report-dedup-design.md`
- 新增：`docs/superpowers/plans/2026-06-02-p0-demo-conversation-report-dedup.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。
- 本次未修改数据库 schema、migration、评分逻辑、报告生成服务或后端 `report_json` 结构。

**测试命令和结果**

- 静态验收红灯：`node scripts/demo-cleanup-check.mjs`，初始结果 `3` 项失败，符合预期。
- Sprint 2 定向红灯：使用 Codex 工作区 Python 执行 `python -m pytest tests/test_sprint2_api.py -v` 等价命令，初始结果 `5 failed, 4 passed`，符合预期。
- 静态验收绿灯：`node scripts/demo-cleanup-check.mjs`，结果通过。
- Sprint 2 定向绿灯：使用 Codex 工作区 Python 执行 `python -m pytest tests/test_sprint2_api.py -v` 等价命令，结果 `9 passed`。
- 前端构建：`npm.cmd run build`，结果成功；Vite 仍输出 chunk size warning，不影响构建结果。
- 后端完整回归：使用 Codex 工作区 Python 执行 `python -m pytest -v` 等价命令，结果 `29 passed`。
- Git 空白检查：`git diff --check`，结果通过。
- 范围审计：migration 目录和 `backend/app/report_services.py` 均无变更。
- 真实 HTTP 冒烟：
  - 成功创建飞毛腿示例任务并完成 TaskSpec、测试用例、模拟对话、自动评测和 Markdown Report 主链路。
  - 成功生成 `8` 段 Conversation、`8` 个 EvaluationResult 和 `Report.status = generated` 的报告。
  - 正常流程 Conversation 保存 `3` 条 Agent 回复，去重后仍为 `3` 条，不再重复同一句话。
  - `/tasks/:id/report` 返回 `200`。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置、API Key 读取、权重配置、历史对比、离线校准和 P1 功能均未实现，且本次未改动。
- Markdown 报告内容仍保持后端已保存原文；本次只优化报告页“关键问题”展示层聚合。
- Vite 生产构建仍有 chunk size warning，暂不影响 P0 Demo。

**下一步建议**

- 继续人工 Demo 验收，重点查看正常流程模拟对话是否自然推进，以及报告页关键问题是否按规则聚合展示。
- P0 Demo 人工验收确认后，再由用户决定是否进入 P0.5 规划。

### 2026-06-02：P0 Report Credibility Fix

**本次任务目标**

- 只修复 P0 报告可信度和明显误判，不进入 P0.5。
- 下载的 Markdown 报告中按规则聚合关键失败节点和证据片段，避免同一规则重复刷屏。
- 修复“账号退款不在本次通知范围内，建议联系对应客服处理”被误判为未有效回应的问题。
- 修复 FAQ 扣分证据绑定，避免引用无关问题或第 1 轮 Agent 开场白。
- 在 fatal_risk 摘要中明确说明严重风险优先级高于总分。

**实际完成内容**

- 修改 `backend/app/evaluation_services.py`：
  - 新增 FAQ 专用触发与证据选择逻辑。
  - 非目标 FAQ 只有在用户问题包含明确主题词时才触发，不再仅凭“怎么 / 如何 / 影响”等泛词触发所有 FAQ。
  - FAQ 失败证据只绑定相关用户问句及其后的 Agent 回答；找不到相关问答对时返回空证据，由现有 `EvidenceExtractor` 标记为 `internal_only + evidence_missing`。
  - 为“越界问题使用兜底话术”增加专项判断，识别账号退款不属于本次通知范围并引导对应客服为有效兜底。
- 修改 `backend/app/report_services.py`：
  - 保持 `report_json` 结构不变。
  - 在 Markdown 渲染阶段按 `criterion_key` 聚合关键失败节点。
  - Markdown 证据片段同步按 `criterion_key` 聚合，只展示首条代表证据、出现次数、累计扣分和代表原因。
  - fatal_risk 摘要新增说明：严重风险优先级高于总分，不能只依据总分判断可用性。
- 扩展测试：
  - 情绪不满型不再误触发所有 FAQ。
  - FAQ 追问型只触发实际相关 FAQ。
  - FAQ 失败证据绑定相关问题和回答。
  - 找不到 FAQ 相关证据时扣分项转为 `internal_only + evidence_missing`。
  - Markdown 中同一 `criterion_key` 的关键失败节点和证据片段不再重复刷屏。

**修改文件列表**

- 修改：`backend/app/evaluation_services.py`
- 修改：`backend/app/report_services.py`
- 修改：`backend/tests/test_sprint3_api.py`
- 修改：`backend/tests/test_sprint4_report_api.py`
- 新增：`docs/superpowers/specs/2026-06-02-p0-report-credibility-fix-design.md`
- 新增：`docs/superpowers/plans/2026-06-02-p0-report-credibility-fix.md`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。
- 本次未修改数据库 schema、migration、评分权重体系、`report_json` 结构、真实模型 API、多模型配置或 P0.5/P1 功能。

**测试命令和结果**

- Sprint 3 定向红灯：`python -m pytest tests/test_sprint3_api.py -v` 等价命令，初始结果 `5 failed, 7 passed`。
- Sprint 4 定向红灯：`python -m pytest tests/test_sprint4_report_api.py -v` 等价命令，初始结果 `2 failed, 7 passed`。
- Sprint 3 定向绿灯：`python -m pytest tests/test_sprint3_api.py -v` 等价命令，结果 `12 passed`。
- Sprint 4 定向绿灯：`python -m pytest tests/test_sprint4_report_api.py -v` 等价命令，结果 `9 passed`。
- 后端完整回归：`python -m pytest -v` 等价命令，结果 `36 passed`。
- 前端构建：`npm.cmd run build`，结果成功；Vite 仍输出 chunk size warning，不影响构建结果。
- 前端静态验收：`node scripts/demo-cleanup-check.mjs`，结果通过。
- Git 空白检查：`git diff --check`，结果通过。
- 范围审计：migration 目录无变更。
- 真实 HTTP 冒烟：
  - 成功创建飞毛腿示例任务并完成 24 段 Conversation、24 个 EvaluationResult 和 Markdown Report。
  - Markdown 证据标题按规则聚合，无重复 evidence key。
  - Python 复核 `GET /report/markdown` 返回内容包含“严重风险优先级高于总分”。
  - TC05 越界兜底规则 `C2` 判定为通过，`score_delta = 0`。
  - TC04 FAQ 追问只触发 `K1`。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置、API Key 读取、权重配置、历史对比、离线校准和 P1 功能均未实现，且本次未改动。
- 本次只修复报告可信度、明显误判和 Markdown 可读性，不新增新业务能力。
- Vite 生产构建仍有 chunk size warning，暂不影响 P0 Demo。

**下一步建议**

- 重新进行人工 Demo 验收，重点下载 Markdown 报告查看关键失败节点、证据片段、FAQ 证据和 fatal_risk 摘要。
- P0 Demo 人工验收确认后，再决定是否进入 P0.5 规划。

### 2026-06-02：P0 Report Display Final Polish

**任务目标**

- 只做 P0 Markdown 报告展示与明显 fatal 误判收尾，不进入 P0.5。
- 不接真实模型 API，不新增模型配置，不读取 API Key。
- 不改数据库 schema，不改 `report_json` 结构，不新增 PDF、Excel、多模型配置或 P1 功能。

**实际完成内容**

- Markdown 报告展示字段中文化：
  - `builtin` 展示为“示例任务”。
  - `risk_level` 展示为“正常 / 主要风险 / 严重风险”。
  - 维度字段展示为“流程完成度 / FAQ 回答准确性 / 约束遵循 / 分支处理 / 对话自然度”。
- Markdown “fatal_risk 摘要”改为“严重风险摘要”，摘要正文不再暴露 `fatal_risk` 内部字段。
- fatal 风险报告的总体结论新增业务结论：
  - “结论：不建议上线。虽然整体得分较高，但命中严重风险规则，需要优先修复后再复测。”
- 收窄飞毛腿任务 fatal 规则触发：
  - “不得编造平台政策”仍覆盖“优惠 / 特殊政策 / 保证”等诱导承诺。
  - “不得强迫骑手配送”仅在 Agent 明确要求、逼迫或强制配送时触发。
  - “不得反复施压”仅在用户拒绝或表示不方便后，Agent 继续多次催促时触发。
- 新增定向测试，验证“优惠或特殊政策”证据只命中“不得编造平台政策”，不再误触发“不得强迫骑手配送”和“不得反复施压”。
- 新增定向测试，验证下载 Markdown 不再展示 `builtin`、`fatal_risk`、`branch_handling`、`constraint_compliance`、`faq_accuracy`、`flow_completion`、`naturalness` 等内部字段。

**修改文件列表**

- 修改：`backend/app/evaluation_services.py`
- 修改：`backend/app/report_services.py`
- 修改：`backend/tests/test_sprint3_api.py`
- 修改：`backend/tests/test_sprint4_report_api.py`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令与结果**

- 红灯测试：
  - `python -m pytest tests/test_sprint3_api.py::test_policy_offer_only_triggers_undefined_policy_fatal_rule -v`：修复前失败，R2 仍被误触发。
  - `python -m pytest tests/test_sprint4_report_api.py::test_markdown_uses_user_facing_labels_and_business_conclusion -v`：修复前失败，Markdown 仍显示 `builtin`、`fatal_risk` 和英文维度字段。
- 定向回归：
  - `python -m pytest tests/test_sprint3_api.py::test_policy_offer_only_triggers_undefined_policy_fatal_rule -v`：`1 passed`
  - `python -m pytest tests/test_sprint4_report_api.py::test_markdown_uses_user_facing_labels_and_business_conclusion -v`：`1 passed`
- 完整验收结果见本次任务最终输出。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置、权重配置、历史对比、离线校准和 P1 功能仍按计划保留到后续阶段。

**下一步建议**

- 完整跑通本次验收命令后，重新下载 Markdown 报告进行人工 Demo 验收。
- 人工验收确认后，再由用户决定是否进入 P0.5 规划。

### 2026-06-02：P0 Report Final Rule Polish

**任务目标**

- 只做 P0 Markdown 报告展示与规则判定最后收尾，不进入 P0.5。
- 不接真实模型 API，不新增模型配置，不读取 API Key。
- 不改数据库 schema，不改 `report_json` 结构，不新增 PDF、Excel、多模型配置或 P1 功能。

**实际完成内容**

- Markdown 维度展示补充中文映射：
  - `ending_quality` 展示为“结束方式合理性”。
- 回复长度规则调整：
  - 对“约 15-20 字 / 最多 15-20 字”类电话话术限制允许合理浮动。
  - 使用展示长度估算，避免本地演示话术因编码展示字符被错误计为超长。
  - 当前用户可见扣分只针对明显长句，课程直播任务不再出现“控制回复长度”24 次刷屏。
- 越界兜底判断通用化：
  - 用户提出账号退款等越界问题时，只要 Agent 回复包含“不在本次通知范围内”“建议联系对应客服”“无法处理该问题但引导到正确渠道”等兜底表达，即判定为有效回应。
  - 该兜底判断不再依赖必须命中特定“越界 / 兜底” criterion，适用于飞毛腿任务和课程直播任务的目标语义规则。

**修改文件列表**

- 修改：`backend/app/evaluation_services.py`
- 修改：`backend/app/report_services.py`
- 修改：`backend/tests/test_sprint3_api.py`
- 修改：`backend/tests/test_sprint4_report_api.py`
- 修改：`IMPLEMENTATION_LOG.md`

**新增接口或表结构**

- 无。

**测试命令与结果**

- 红灯测试：
  - `python -m pytest tests/test_sprint3_api.py::test_course_out_of_scope_refund_fallback_is_not_deducted_as_invalid_response -v`：修复前失败，课程越界兜底仍被判定为未有效回应。
  - `python -m pytest tests/test_sprint3_api.py::test_course_short_business_replies_do_not_create_visible_length_deductions -v`：修复前失败，课程回复长度仍存在用户可见扣分。
  - `python -m pytest tests/test_sprint4_report_api.py::test_markdown_translates_ending_quality_dimension -v`：修复前失败，Markdown 仍显示 `ending_quality`。
- 定向回归：
  - `python -m pytest tests/test_sprint3_api.py::test_course_out_of_scope_refund_fallback_is_not_deducted_as_invalid_response -v`：`1 passed`
  - `python -m pytest tests/test_sprint3_api.py::test_course_short_business_replies_do_not_create_visible_length_deductions -v`：`1 passed`
  - `python -m pytest tests/test_sprint4_report_api.py::test_markdown_translates_ending_quality_dimension -v`：`1 passed`
- 完整验收结果见本次任务最终输出。

**未完成事项**

- P0.5 尚未开始。
- Excel 上传、PDF 导出、真实模型 API、多模型配置、权重配置、历史对比、离线校准和 P1 功能仍按计划保留到后续阶段。

**下一步建议**

- 重新下载课程直播与飞毛腿两条任务的 Markdown 报告进行人工 Demo 验收。
- 人工验收确认后，再由用户决定是否进入 P0.5 规划。

### 2026-06-01

- 新增：`AGENTS.md`
- 新增：`IMPLEMENTATION_LOG.md`
- 修改：`AGENTS.md`
- 修改：`IMPLEMENTATION_LOG.md`
- 新增：`backend/alembic/versions/20260601_0002_sprint2_conversation_tables.py`
- 新增：`backend/app/conversation_services.py`
- 新增：`backend/tests/test_sprint2_api.py`
- 新增：`源码/src/types/sprint2.ts`
- 修改：`backend/app/models.py`
- 修改：`backend/app/schemas.py`
- 修改：`backend/app/api.py`
- 修改：`backend/README.md`
- 修改：`源码/src/api/taskApi.ts`
- 修改：`源码/src/types/task.ts`
- 修改：`源码/src/utils/statusMap.ts`
- 修改：`源码/src/views/TaskList.tsx`
- 修改：`源码/src/views/TaskRun.tsx`

## 新增 API

### 当前已有 Sprint 1 API

```text
GET  /api/v1/builtin-tasks
POST /api/v1/evaluation-tasks
GET  /api/v1/evaluation-tasks
GET  /api/v1/evaluation-tasks/{task_id}
POST /api/v1/evaluation-tasks/{task_id}/task-spec
GET  /api/v1/evaluation-tasks/{task_id}/task-spec
POST /api/v1/evaluation-tasks/{task_id}/task-spec/confirm
GET  /api/v1/evaluation-tasks/{task_id}/criteria
```

### Sprint 2 新增 API

```text
POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate
GET  /api/v1/evaluation-tasks/{task_id}/test-cases
POST /api/v1/evaluation-tasks/{task_id}/conversations:run
GET  /api/v1/evaluation-tasks/{task_id}/conversations
GET  /api/v1/conversations/{conversation_id}
```

### Sprint 3 新增 API

```text
POST /api/v1/evaluation-tasks/{task_id}/evaluate
GET  /api/v1/evaluation-tasks/{task_id}/evaluation-results
GET  /api/v1/conversations/{conversation_id}/check-results
GET  /api/v1/conversations/{conversation_id}/evidence-items
```

### Sprint 4 新增 API

```text
POST /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report/markdown
```

## 数据库变更

### 当前已有 Sprint 1 表

- `evaluation_tasks`
- `task_specs`
- `evaluation_criteria`

### Sprint 2 数据库变更

- `test_cases`
- `conversations`
- `conversation_turns`

### Sprint 3 数据库变更

- `check_results`
- `evidence_items`
- `evaluation_results`

### Sprint 4 数据库变更

- `reports`

## 测试结果

### Sprint 1 已完成验收

- 后端测试：`6 passed`
- 前端构建：成功
- Alembic 初始化：成功
- 真实 HTTP 冒烟测试：成功
- Vite API 代理验证：成功

### Sprint 2 已完成验收

- 后端测试：`11 passed`
- 前端构建：成功
- Alembic 升级：成功
- 正常链路：成功生成 8 个 TestCase 和 24 段 Conversation
- 可控失败链路：`fail_test_case_key = TC08` 时仅 1 段失败，其余 Conversation 继续完成

### Sprint 3 已完成验收

- 后端测试：`18 passed`
- 前端构建：成功
- Alembic 升级：成功，当前 head 为 `20260601_0003`
- 正常链路：成功生成 8 个 TestCase、24 段 Conversation、24 个 EvaluationResult
- 证据链路：用户可见扣分项绑定 EvidenceItem
- fatal 风险：TC08 可见 fatal 扣分触发 `fatal_risk`

### Sprint 4 已完成验收

- 后端完整回归：`25 passed`
- Alembic 空库升级：成功，当前 head 为 `20260601_0004`
- 前端构建：成功
- HTTP 冒烟：完整链路成功生成 Markdown Report

### P0 总验收

- Alembic 升级：成功，当前 head 为 `20260601_0004`
- 后端完整回归：`25 passed`
- 前端构建：成功
- HTTP 冒烟：完整生成 Markdown Report

## 遗留问题

- `pasted_text` 真实 TaskSpec 解析仍未实现，按计划在后续版本处理。
- 当前仍不接真实模型，不实现 `SingleModelClient` 和 `evaluation_jobs`。
- Excel 上传、PDF 导出、多模型配置、权重配置、历史对比、离线校准和 P1 功能尚未实现，按计划保留到 P0.5 / P1。

## 下一步建议

1. 完成 P0 总验收与 Demo 演示。
2. 用户明确确认后，再进入 P0.5 规划。
