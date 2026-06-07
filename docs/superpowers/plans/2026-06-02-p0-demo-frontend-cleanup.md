# P0 Demo Frontend Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 P0 四个真实前端页面整理为面向普通用户的评测工作台，并保持已有后端 API、数据库和业务语义不变。

**Architecture:** 新增一个轻量 `presentation.ts` 模块统一承载中文展示映射、测试任务过滤、对话文本清理和错误翻译。四个真实页面继续直接调用已有 API，只调整展示结构和流程引导。新增零依赖 Node 静态验收脚本，只检查明确的用户可见文案、展示规则和路由边界。

**Tech Stack:** React 19、TypeScript、Vite、Ant Design、Axios、Node.js

---

### Task 1: 静态验收红灯

**Files:**
- Create: `源码/scripts/demo-cleanup-check.mjs`
- Modify: `源码/package.json`

- [ ] **Step 1: 编写失败验收脚本**

脚本应读取主流程页面、`presentation.ts`、`statusMap.ts` 和路由文件，并验证：

```js
checkIncludes('src/views/TaskList.tsx', 'title="评测任务"');
checkIncludes('src/views/TaskCreate.tsx', '进入评测执行');
checkIncludes('src/views/TaskRun.tsx', '模拟对话测试');
checkIncludes('src/views/TaskReport.tsx', '下载报告 Markdown');
checkIncludes('src/utils/presentation.ts', 'isDemoTestTask');
checkIncludes('src/utils/presentation.ts', 'getFriendlyApiErrorMessage');
checkExcludes('src/router/index.tsx', 'TaskReportPlaceholder');
```

禁止展示词检查只针对人工列出的 JSX 文本、`message.*` 文案、页面说明和表格列标题片段，不扫描类型名、变量名或 API 字段名。

- [ ] **Step 2: 运行脚本确认红灯**

Run: `node scripts/demo-cleanup-check.mjs`

Expected: FAIL，指出产品化页面文案和 `presentation.ts` 尚未实现。

### Task 2: 统一展示规则

**Files:**
- Create: `源码/src/utils/presentation.ts`
- Modify: `源码/src/utils/statusMap.ts`

- [ ] **Step 1: 实现展示映射**

新增以下导出：

```ts
export const dimensionLabelMap: Record<string, string>;
export const visibilityLabelMap: Record<string, string>;
export const isDemoTestTask: (name: string) => boolean;
export const stripMockPrefix: (content: string) => string;
export const getFriendlyApiErrorMessage: (error: unknown, fallback?: string) => string;
```

- [ ] **Step 2: 更新状态和风险文案**

任务状态按产品流程显示，风险文案使用“正常 / 主要风险 / 严重风险”。

- [ ] **Step 3: 运行静态脚本**

Run: `node scripts/demo-cleanup-check.mjs`

Expected: 仍 FAIL，但统一展示规则相关检查通过。

### Task 3: 整理新建评测任务页

**Files:**
- Modify: `源码/src/views/TaskCreate.tsx`
- Modify: `源码/src/components/task/TaskSpecPanel.tsx`

- [ ] **Step 1: 整理来源选择和流程文案**

将页面流程改为：

```text
选择任务来源 → 生成评测标准 → 确认评测标准 → 进入评测执行
```

示例任务以卡片或选项方式展示名称、适用场景、任务目标和主要测试内容，不展示内部 key。

- [ ] **Step 2: 整理评测标准和规则展示**

评测标准区域使用中文标签，评测规则表格展示：

```text
规则名称、类型、评分维度、判断方式、通过条件、风险级别、权重
```

- [ ] **Step 3: 翻译自定义文本错误**

调用 `getFriendlyApiErrorMessage`，将未实现解析错误转为演示版本提示。

- [ ] **Step 4: 运行静态脚本**

Run: `node scripts/demo-cleanup-check.mjs`

Expected: 新建页检查通过，其余页面仍 FAIL。

### Task 4: 整理任务列表页

**Files:**
- Modify: `源码/src/views/TaskList.tsx`

- [ ] **Step 1: 增加默认测试任务过滤**

使用 `isDemoTestTask(task.name)`，并增加默认关闭的“显示测试任务”开关。

- [ ] **Step 2: 收敛页面操作**

未完成任务显示“继续评测”，已完成任务显示“查看报告”，次按钮显示“运行详情”。

- [ ] **Step 3: 运行静态脚本**

Run: `node scripts/demo-cleanup-check.mjs`

Expected: 列表页检查通过，其余页面仍 FAIL。

### Task 5: 整理评测执行页

**Files:**
- Modify: `源码/src/views/TaskRun.tsx`

- [ ] **Step 1: 增加步骤条和单一主操作**

步骤条展示测试用例、模拟对话、自动评测、报告。根据真实 API 返回的数据和任务状态选择一个当前按钮。

- [ ] **Step 2: 产品化各模块字段**

测试用例、模拟对话、规则判断、证据片段和评测结果仅显示用户可理解字段，不展示内部 ID、原始 JSON、`agent_source` 和技术字段名。

- [ ] **Step 3: 改造聊天气泡**

使用真实 `turns` 数据；Agent 在左、用户在右；通过 `stripMockPrefix` 清理展示文本。

- [ ] **Step 4: 接入报告生成按钮**

调用已有 `reportApi.generateReport(id)`，成功后跳转 `/tasks/:id/report`。

- [ ] **Step 5: 运行静态脚本**

Run: `node scripts/demo-cleanup-check.mjs`

Expected: 执行页检查通过，报告页检查仍 FAIL。

### Task 6: 整理真实报告页

**Files:**
- Modify: `源码/src/views/TaskReport.tsx`

- [ ] **Step 1: 整理无报告状态**

已评测任务显示报告生成说明和“生成评测报告”；未评测任务显示返回执行页按钮。

- [ ] **Step 2: 整理有报告状态**

按总览、中文维度分、严重风险摘要、关键问题、证据片段、优化建议、可折叠 Markdown 原文展示真实 `report_json`。

- [ ] **Step 3: 整理下载**

保留后端 `GET /report/markdown`，按钮文案为“下载报告 Markdown”。

- [ ] **Step 4: 运行静态脚本**

Run: `node scripts/demo-cleanup-check.mjs`

Expected: PASS。

### Task 7: 验证与实施日志

**Files:**
- Modify: `IMPLEMENTATION_LOG.md`

- [ ] **Step 1: 运行前端构建**

Run: `npm.cmd run build`

Expected: PASS。

- [ ] **Step 2: 运行后端回归**

Run: `python -m pytest -v`

Expected: `25 passed`。

- [ ] **Step 3: 页面级验收**

检查本地 Demo 四个页面，并确认内置任务完整流程与 Markdown 下载入口可用。

- [ ] **Step 4: 更新日志**

记录前端整理目标、修改文件、展示优化、验证结果、遗留问题和下一步建议。

