# P0 Demo Usability Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复 P0 Demo 中的 `[mock]` 展示、机械话术、风险解释和标准页过长问题。

**Architecture:** 使用现有前端展示工具集中清理 `[mock]`，保持后端原始记录不变。MockAgentClient 继续使用本地确定性模板。报告页与 TaskSpecPanel 只做展示层增强。

**Tech Stack:** React、TypeScript、Ant Design、Python、FastAPI、pytest

---

### Task 1: 前端静态验收红灯

**Files:**
- Modify: `源码/scripts/demo-cleanup-check.mjs`

- [ ] 增加证据、报告 Markdown、下载、风险说明、折叠面板和名称提示断言。
- [ ] 运行 `node scripts/demo-cleanup-check.mjs`，确认因功能缺失而失败。

### Task 2: 后端话术测试红灯

**Files:**
- Modify: `backend/tests/test_sprint2_api.py`

- [ ] 增加 MockAgentClient 业务话术测试。
- [ ] 运行 `python -m pytest tests/test_sprint2_api.py -v`，确认机械日志式话术导致失败。

### Task 3: 最小实现

**Files:**
- Modify: `源码/src/utils/presentation.ts`
- Modify: `源码/src/views/TaskRun.tsx`
- Modify: `源码/src/views/TaskReport.tsx`
- Modify: `源码/src/components/task/TaskSpecPanel.tsx`
- Modify: `源码/src/views/TaskCreate.tsx`
- Modify: `backend/app/conversation_services.py`

- [ ] 增加全局 `[mock]` 清理和风险说明映射。
- [ ] 覆盖前端展示、复制和下载位置。
- [ ] 增加报告风险说明。
- [ ] 将标准面板改为分组折叠。
- [ ] 优化任务名称提示。
- [ ] 将 MockAgentClient 改为场景化确定性话术。

### Task 4: 验证和日志

**Files:**
- Modify: `IMPLEMENTATION_LOG.md`

- [ ] 运行静态验收。
- [ ] 运行前端构建。
- [ ] 运行后端完整回归。
- [ ] 运行必要的 HTTP 冒烟。
- [ ] 更新实施日志。

