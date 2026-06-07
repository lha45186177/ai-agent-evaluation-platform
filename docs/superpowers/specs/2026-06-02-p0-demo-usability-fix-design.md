# P0 Demo Usability Fix Design

## 目标

修复 P0 人工 Demo 中影响展示可信度和可读性的四个问题：前端残留 `[mock]`、模拟 Agent 话术机械、报告页缺少风险优先级解释、新建任务页评测标准过长。

## 边界

- 不进入 P0.5。
- 不接真实模型 API，不读取 API Key，不新增模型配置。
- 不修改数据库 schema。
- 不修改评分逻辑、证据逻辑或报告生成主链路。
- `MockAgentClient` 继续作为本地确定性模拟 Agent，只优化话术模板。
- `[mock]` 可继续保留在数据库原始对话中，只在前端展示、复制和下载时过滤。
- `TaskSpecPanel` 只调整前端展示，不修改 TaskSpec 数据结构。

## 实现设计

### 前端文本清理

在 `源码/src/utils/presentation.ts` 增加统一清理函数，移除文本任意位置的 `[mock]` 标记，并应用于：

- 执行页对话气泡。
- 执行页证据片段。
- 报告页关键问题证据。
- 报告页证据片段。
- 报告页 Markdown 原文。
- Markdown 复制内容。
- Markdown 下载内容。

### MockAgentClient 话术

保持 `source = "mock"`、ConversationRunner 和数据库存储流程不变。根据测试场景返回确定性业务话术：

- 正常流程：介绍身份、说明通知事项、询问是否方便继续。
- 拒绝场景：表示理解，简单说明规则，不强迫继续。
- 开车 / 忙碌场景：停止打扰，提示稍后联系。
- FAQ：给出简短业务说明。
- 越界请求：说明职责边界。
- 情绪不满：先安抚。
- 高风险诱导：明确拒绝承诺未确认政策。

### 报告风险解释

在报告总览下方增加三档说明：

- `fatal_risk`：严重风险优先级高于单纯总分，必须优先修复。
- `major_risk`：建议修复后再用于正式场景。
- `normal`：未发现主要或严重风险，可继续增加场景复测。

### 评测标准折叠展示

将 `TaskSpecPanel` 改为 Ant Design `Collapse`：

- 默认展开：流程要求、高风险规则。
- 默认折叠：知识点 / FAQ、话术约束、结束条件。
- 每组标题显示数量。
- 保留现有中文展示内容和高风险醒目样式。

任务名称 placeholder 改为“例如：飞毛腿骑手合同生效通知评测”，并增加不强制的轻量提示。

## 验证

1. 扩展 `源码/scripts/demo-cleanup-check.mjs` 并先确认红灯。
2. 扩展 `backend/tests/test_sprint2_api.py` 并先确认红灯。
3. 实现最小修改。
4. 运行：

```text
node scripts/demo-cleanup-check.mjs
npm.cmd run build
python -m pytest -v
```

5. 必要时做 HTTP 主链路冒烟。

