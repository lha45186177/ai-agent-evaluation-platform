# P0 Demo Checklist

本清单用于 P0 总验收演示。当前只演示 Markdown Report 主链路，不演示 PDF、Excel、真实模型 API、多模型配置或 P1 功能。

## 1. 启动后端

```powershell
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

验收点：

- 后端启动成功。
- `http://127.0.0.1:8000/docs` 可访问。

## 2. 启动前端

```powershell
cd 源码
npm.cmd run dev -- --host 127.0.0.1 --port 3000
```

验收点：

- 前端启动成功。
- `http://127.0.0.1:3000/tasks` 可访问。

## 3. 创建内置任务

操作：

- 打开任务列表页。
- 点击新建任务。
- 选择内置任务：
  - 飞毛腿骑手合同生效通知；或
  - 课程直播产品升级通知。
- 提交创建。

验收点：

- 任务创建成功。
- 任务状态为 `created`。

## 4. 生成 TaskSpec

操作：

- 在新建任务流程中点击生成 TaskSpec。

验收点：

- 页面展示角色、任务目标、流程节点、FAQ、约束、fatal 规则和结束条件。
- 后端保存 `task_specs`。
- 后端生成 EvaluationCriterion。

## 5. 确认 TaskSpec

操作：

- 点击确认 TaskSpec。

验收点：

- TaskSpec 状态变为 `confirmed`。
- 任务可进入 TestCase 生成步骤。

## 6. 生成 TestCase

操作：

- 点击生成 TestCase。

验收点：

- 固定生成 8 类 TestCase。
- 每个 TestCase 至少绑定一个 `target_criteria_ids`。
- 页面可查看 TestCase 用户类型、行为脚本和目标标准。

## 7. 运行 Conversation

操作：

- 进入 `/tasks/:id/run`。
- 点击运行对话。

验收点：

- 默认生成 24 段 Conversation。
- 每段完成的 Conversation 保存完整 ConversationTurn。
- 页面可查看单段完整对话。

## 8. 执行自动评测

操作：

- 在运行页点击开始自动评测。

验收点：

- 任务状态进入并完成自动评测。
- 生成 EvaluationResult。
- 每段 completed Conversation 的每条 EvaluationCriterion 生成 CheckResult。
- 用户可见扣分项绑定 EvidenceItem。
- 缺少证据的扣分项只进入内部诊断，不进入用户可见评分。

## 9. 生成 Markdown Report

操作：

- 进入 `/tasks/:id/report`。
- 点击生成报告。

验收点：

- 生成 `reports` 记录。
- `Report.status = generated`。
- 任务状态更新为 `completed`。
- 报告包含总体评分、维度分、risk_level、fatal_risk 摘要、关键失败节点、证据片段、扣分原因、用户类型表现和优化建议。
- Markdown 内容由后端从 `report_json` 生成。

## 10. 打开报告页

操作：

- 在报告页查看结构化报告。
- 切换到 Markdown 标签页。

验收点：

- 结构化报告展示真实后端数据。
- Markdown 标签页展示后端保存的 `markdown_content`。
- 页面不展示 mock 报告数据。

## 11. 下载 Markdown

操作：

- 点击下载 Markdown。

验收点：

- 下载 `.md` 文件。
- 文件内容来自 `GET /api/v1/evaluation-tasks/{task_id}/report/markdown`。
- 前端不重新计算分数、不拼装证据、不伪造报告内容。

## 12. 演示边界说明

演示时明确说明当前 P0 不支持：

- Excel 上传。
- PDF 导出。
- 真实模型 API。
- 多模型配置。
- 权重配置。
- 报告历史对比。
- 离线校准。
- P1 功能。
