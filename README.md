# 复杂指令多轮外呼对话评测系统

## 项目简介

本项目用于评测 AI 外呼模型在复杂任务指令下的多轮文本对话指令遵循能力。MVP 已跑通核心闭环：选择内置任务、粘贴自定义任务指令或上传固定 Excel 创建评测任务，生成 TaskSpec 和 EvaluationCriterion，生成 TestCase，运行多轮 Conversation，自动评测并绑定 EvidenceItem，最终生成可解释 Markdown Report。

当前阶段：`MVP Agent Config Management Polish` 已完成。被测 Agent 配置页支持编辑、停用 / 恢复，以及安全删除未被历史评测使用过的 Agent。

## P0 已完成能力

- 两条内置任务：
  - 飞毛腿骑手合同生效通知
  - 课程直播产品升级通知
- 任务创建：支持内置任务和 `pasted_text` 自定义任务指令。
- TaskSpec：支持内置任务确定性生成，也支持使用 AI 从粘贴任务指令解析生成。
- EvaluationCriterion：支持内置任务确定性生成，也支持使用 AI 根据自定义 TaskSpec 生成评测规则。
- TestCase：每条任务固定生成 8 类测试用户。
- Conversation：每个 TestCase 默认运行 3 段对话，每条任务默认 24 段 Conversation。
- ConversationTurn：保存完整多轮对话轮次。
- 自动评测：生成 EvaluationResult、CheckResult。
- 证据绑定：为用户可见扣分项生成 EvidenceItem。
- Markdown Report：保存结构化 `report_json` 和后端生成的 `markdown_content`。
- 真实报告页：支持结构化报告展示、Markdown 查看和 `.md` 下载。
- P0.5-1 真实模型 Agent：在保留本地模拟 Agent 的基础上，支持通过后端环境变量配置一个 OpenAI-compatible Chat Completions API 作为被测 Agent。
- P0.5-2 AI 智能测试：根据当前 TaskSpec 和 EvaluationCriterion 动态生成业务相关 TestCase，并用 AI 模拟不同类型用户与真实模型 Agent 对话。
- MVP Agent Config Management Polish：被测 Agent 支持编辑、停用 / 恢复和安全删除；停用 Agent 不进入新的评测执行选择，已被历史评测使用过的 Agent 不能物理删除。
- MVP 自定义任务解析：粘贴外呼 / 客服任务指令后，系统使用内部模型解析 TaskSpec 并生成 EvaluationCriterion，解析结果通过 JSON Schema 和中文内容校验。
- MVP Excel Task Import：支持上传包含“任务指令示例”列的 `.xlsx`，批量创建 `imported_excel` 评测任务；导入后不会自动调用模型，仍需逐个生成并确认评测标准。官方 Excel 样例 id=1 / id=2 在用户手动生成评测标准时会同时校验 id 与关键词，并复用对应内置模板以提升稳定性；其他 Excel 行仍走 AI Parser，并对常见 category / severity / score_dimension 同义词和可推断缺失字段做安全归一化。

## 技术栈

- 前端：React、TypeScript、Vite、Ant Design、Axios
- 后端：Python、FastAPI、SQLAlchemy、Alembic、Pydantic、pytest
- 当前默认数据库：SQLite
- 数据库演进方向：ORM 保持 PostgreSQL 可迁移性
- 当前架构：模块化单体，前端工作台调用后端 REST API

## 后端启动步骤

```powershell
cd backend
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

后端 API 文档：

```text
http://127.0.0.1:8001/docs
```

## 前端启动步骤

```powershell
cd 源码
npm install
npm.cmd run dev -- --host 127.0.0.1 --port 3000
```

前端访问地址：

```text
http://127.0.0.1:3000/
```

## 数据库初始化命令

默认使用 `backend/dev.db`：

```powershell
cd backend
python -m alembic upgrade head
```

如需指定数据库：

```powershell
$env:DATABASE_URL = 'sqlite:///./dev.db'
python -m alembic upgrade head
```

## 完整 Demo 流程

1. 启动后端：`python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001`。
2. 启动前端：`npm.cmd run dev -- --host 127.0.0.1 --port 3000`。
3. 打开 `http://127.0.0.1:3000/tasks`。
4. 点击新建任务，选择一条内置任务、粘贴完整自定义任务指令，或上传包含“任务指令示例”列的 `.xlsx` 批量导入任务池。
5. 创建任务后生成评测标准；自定义任务和普通 Excel 导入任务会先解析任务指令，再生成 TaskSpec 和 EvaluationCriterion。官方 Excel 样例 id=1 / id=2 在匹配指定关键词时复用内置模板。Excel 导入只创建任务，不会自动调用模型生成评测标准。
6. 在 TaskSpec 页面确认结构化任务。
7. 进入运行页，默认选择“AI 智能测试”；也可以切换到“规则基准测试”做回归验证。
8. 生成 TestCase，确认至少 8 个贴合当前业务的测试场景已生成。
9. 运行 Conversation，默认快速测试生成约 8 段对话。
10. 点击自动评测，生成 EvaluationResult、CheckResult、EvidenceItem。
11. 进入报告页，点击生成报告。
12. 查看结构化报告和 Markdown 报告。
13. 点击下载 Markdown，导出 `.md` 文件。

也可以用 HTTP API 完成同样流程，核心接口顺序如下：

```text
POST /api/v1/evaluation-tasks
POST /api/v1/evaluation-tasks/import-excel
POST /api/v1/evaluation-tasks/{task_id}/task-spec
POST /api/v1/evaluation-tasks/{task_id}/task-spec/confirm
POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate
GET  /api/v1/model-config/status
POST /api/v1/model-config/test
POST /api/v1/evaluation-tasks/{task_id}/conversations:run
POST /api/v1/evaluation-tasks/{task_id}/evaluate
POST /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report/markdown
```

## 测试命令

后端完整回归：

```powershell
cd backend
python -m pytest -v
```

Alembic 升级验证：

```powershell
cd backend
python -m alembic upgrade head
```

前端生产构建：

```powershell
cd 源码
npm.cmd run build
```

## 当前不支持的功能

当前仍不支持以下能力：

- PDF 导出
- Excel 上传后的批量自动评测
- Excel 上传后的批量报告
- 内部评测模型 API Key 前端输入
- API Key 明文入库
- 多模型配置、多模型管理、多模型横向对比
- `evaluation_jobs`
- 可配置权重
- 报告历史对比
- 离线校准面板
- 多模型横向对比
- 高级 PDF 模板
- 批量任务队列和批量进度监控
- ASR、真实拨号、多租户、工单系统、人工复核工作台、上线审批、坐席绩效系统

后续能力必须在 P0.5-2 人工验收完成并明确确认后再开始，不得回填到当前阶段。

## P0.5-2 AI 智能测试

运行页提供两个最小模式：

- `AI 智能测试`：使用 `LLMTestCaseGenerator` 根据当前任务生成场景，使用 `LLMUserSimulator` 模拟用户，被测 Agent 为真实模型。
- `规则基准测试`：使用规则版测试用例和规则版用户模拟器，被测 Agent 仍为真实模型。该模式用于开发验证和回归。

三个角色职责严格分离：

- `LLMTestCaseGenerator`：生成测试场景。
- `LLMUserSimulator`：模拟用户。
- `SingleModelClient`：作为待测真实 Agent 回复。被测 Agent 由前端创建并在运行页选择，不再固定依赖内部模型环境变量。

所有 AI 结构化输出均经过 JSON Schema 校验。TestCase 输出非法时最多重试 1 次，仍失败则明确提示“AI 生成失败，已降级为规则基准测试。”；AI 用户模拟失败时也会记录可见的 `fallback_reason`，并继续执行批次。

## MVP Agent Target Configuration

评测系统内部模型仍使用后端 `MODEL_*` 环境变量，用于 AI 测试用例生成、AI 用户模拟和辅助语义判断。被测 Agent 是产品内可配置对象，用于接受自动对话测试；当前阶段每次运行只选择一个被测 Agent，不做多 Agent 对比或排行榜。

前端入口：

```text
http://127.0.0.1:3000/agent-configs
```

用户可以配置：

- 名称
- Base URL
- Model Name
- API Key
- System Prompt
- Temperature
- Timeout Seconds

API Key 只在创建或更新时提交到后端，列表、详情、连接测试、错误提示和报告中不会返回明文。编辑 Agent 时，API Key 留空会保留原密钥，填写新值才会更新加密密钥。运行页会要求先选择“被测 Agent”，然后以“AI 模拟用户自动对话测试”的方式运行。

无效或连接失败的 Agent 推荐先停用：停用后默认列表和新的评测执行选择中不再展示，但历史对话、评测结果和报告不会被删除。只有从未被历史 Conversation 使用过的 Agent 才允许物理删除；已使用过的 Agent 删除时会返回 `AGENT_CONFIG_IN_USE`，应改用停用。

新增核心 API：

```text
POST /api/v1/agent-configs
GET  /api/v1/agent-configs
GET  /api/v1/agent-configs?include_archived=true
GET  /api/v1/agent-configs/{agent_id}
PATCH /api/v1/agent-configs/{agent_id}
PATCH /api/v1/agent-configs/{agent_id}/archive
PATCH /api/v1/agent-configs/{agent_id}/unarchive
DELETE /api/v1/agent-configs/{agent_id}
POST /api/v1/agent-configs/{agent_id}/test
POST /api/v1/evaluation-tasks/{task_id}/conversations:run
```

`conversations:run` 在真实产品评测中需要传入 `agent_config_id`。

## MVP Custom Task Instruction Parser

`/tasks/new` 的“粘贴自定义任务指令”已接入 AI 解析，不再只是保存原始文本。生成评测标准时，后端会使用内部 `MODEL_*` 环境变量配置的 OpenAI-compatible 模型完成两步结构化生成：

1. `AITaskSpecParser`：从 `raw_instruction` 中提取 Agent 角色、任务目标、流程要求、FAQ / 知识点、话术约束、高风险规则和结束条件。
2. `AIEvaluationCriterionGenerator`：基于已校验 TaskSpec 生成 EvaluationCriterion。

两步输出都必须是 JSON，并经过 JSON Schema 校验、中文内容检查和最多 1 次重试。连续失败时返回明确错误，不写入伪 TaskSpec 或伪 Criteria。普通 `imported_excel` 任务与 `pasted_text` 共用该路径；解析前会明确要求中文字段和系统允许的枚举值，校验前会归一化常见枚举同义词，但不会为完全缺失的规则文案落库伪数据。

产品化错误码：

- `NEED_MORE_TASK_INFORMATION`：任务指令信息不足，请补充任务目标、关键流程、FAQ 或风险约束。
- `TASK_INSTRUCTION_PARSE_FAILED`：任务解析失败，请检查任务指令是否完整。

约束：

- 不新增数据库表或 migration，继续复用 `evaluation_tasks`、`task_specs`、`evaluation_criteria`。
- 内置任务仍使用确定性模板，不受 AI 解析器影响。
- 内部模型 API Key 只从后端环境变量读取，不进入前端和数据库。

## MVP History & Data Isolation Polish

任务列表已增加历史记录收口能力：

- 任务支持归档和取消归档。归档只写入 `archived_at`，不会物理删除 TaskSpec、Criteria、Conversation、EvaluationResult 或 Report。
- `/tasks` 默认隐藏已归档任务和明显测试任务，例如 `z`、`zdy`、`test`、`debug`、`smoke`。
- 任务列表提供“显示测试任务”和“显示归档任务”开关，方便验收时临时查看历史测试数据。
- 每个任务提供“查看报告 / 继续评测 / 运行详情 / 归档任务”操作；归档前会提示“归档后任务将从默认列表隐藏，但不会删除历史报告和评测数据。”
- `evaluation_tasks` 和 `agent_configs` 已预留 `workspace_id`，当前默认值为 `default`，后端查询默认只返回当前 workspace 数据。前端暂不展示 workspace 概念。

新增或调整 API：

```text
GET   /api/v1/evaluation-tasks?include_archived=false&include_test_tasks=false
PATCH /api/v1/evaluation-tasks/{task_id}/archive
PATCH /api/v1/evaluation-tasks/{task_id}/unarchive
```
