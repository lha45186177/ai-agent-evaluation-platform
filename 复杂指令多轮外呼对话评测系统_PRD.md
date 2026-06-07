# 复杂指令多轮外呼对话评测系统 PRD

## Executive Summary

复杂指令多轮外呼对话评测系统面向“复杂任务指令下的多轮外呼对话指令遵循评测”场景。用户输入一份复杂外呼任务指令，系统自动拆解任务流程、知识点、约束和红线规则，生成面向特定评测标准的测试用例用户，与待测 AI 外呼模型进行批量多轮文本对话，并输出包含量化评分、失败节点、证据片段、扣分原因和优化建议的可解释评测报告。

MVP 不做 ASR、不做真实拨号、不做通用 Agent 平台，也不做坐席绩效、工单、多租户权限等外呼运营后台能力。MVP 的核心闭环是：任务指令输入 → 可执行 TaskSpec → TestCase 用户模拟 → 批量多轮对话 → 自动评测 → 证据报告。

## Problem Statement

### Who Has This Problem

主要用户是 AI 外呼模型的评测负责人、业务验证人员和模型 / Prompt 优化人员。他们需要判断一个 AI 外呼模型在复杂任务指令下是否稳定完成业务目标。

典型场景包括：

- 骑手履约通知类外呼，例如飞毛腿骑手合同生效通知。
- B 端客户通知类外呼，例如课程直播产品升级通知。
- 其他包含流程、FAQ、约束、特殊分支和红线风险的任务型外呼。

### What Is The Problem

复杂外呼任务不是简单问答。任务指令通常包含角色、开场白、流程步骤、FAQ、话术约束、红线规则和结束条件。人工评估一段多轮对话是否遵循这些要求，成本高、标准不稳定，也难以覆盖不同用户反应。

现有评测方式的主要不足：

- 人工抽查无法批量覆盖拒绝、忙碌、追问、越界、情绪不满等分支。
- 简单打分不可解释，无法说明为什么扣分、失败发生在哪一轮。
- 通用 Agent 评测工具偏技术侧，不贴近外呼任务的业务目标和评测报告表达。

### Why It Is Painful

如果没有自动化评测系统，团队只能依赖人工逐条查看对话。模型即使在顺利对话中表现正常，也可能在边界场景下漏流程、答错 FAQ、违反约束或无法合理结束通话。评测结论如果缺少证据片段，也无法指导 Prompt 和任务指令优化。

### Evidence

赛题材料明确要求构建“复杂指令下的多轮对话评测系统”，交付目标包括：

- 构建用户模拟器，充分测试对话模型在特定任务指令下的效果。
- 自动产出评测报告。
- 评测过程可解释，评测结果可量化。

当前 Excel 文件提供两个复杂外呼任务样例：飞毛腿骑手合同生效通知、课程直播产品升级通知。它们都包含流程节点、FAQ、话术约束和高风险分支，适合作为 MVP 验收样例。

## Target Users & Personas

### Primary Persona: AI 外呼评测负责人

- **角色**：负责验证 AI 外呼模型或 Prompt 是否满足业务任务要求。
- **目标**：快速知道模型在不同测试用户下是否完成任务、哪里失败、是否存在风险。
- **痛点**：人工看对话耗时；只看总体分数无法定位问题；不同任务标准难以统一。
- **关键需求**：自动生成测试用例、批量跑多轮对话、输出可解释报告。

### Secondary Persona: 业务负责人

- **角色**：负责外呼任务的业务效果和风险把控。
- **目标**：判断 AI 是否能按业务要求完成通知、解释、挽留、引导和结束。
- **痛点**：不关心模型技术细节，但需要看懂结论、失败节点和风险。
- **关键需求**：报告结论清晰，能看到证据片段、扣分原因和优化建议。

### Secondary Persona: 模型 / Prompt 优化人员

- **角色**：负责根据评测结果优化 Prompt、话术策略或知识库。
- **目标**：知道模型具体在哪类用户、哪个流程节点、哪条约束上表现差。
- **痛点**：没有证据片段时难以复现问题；不知道应该改 Prompt、补 FAQ 还是补红线约束。
- **关键需求**：TestCase、CheckResult、证据轮次、优化建议。

## Strategic Context

### Product Positioning

产品定位为：

**复杂指令多轮外呼对话评测系统**

一句话定义：

> 输入一份复杂外呼任务指令，系统自动拆解任务流程、知识点、约束和红线规则，生成多类测试用户，与待测 AI 外呼模型进行批量多轮文本对话，并输出包含量化评分、失败节点、证据片段和优化建议的可解释评测报告。

### Differentiation

本产品不同于三类常见系统：

- 不同于传统智能质检：不是只执行已有质检表，而是从复杂任务指令中生成可执行评测标准。
- 不同于通用 Agent 评测工具：不是评估 trace、工具调用或 Agent 编排，而是评估外呼对话是否完成业务目标。
- 不同于语音外呼系统：第一版不做 ASR、拨号、录音和实时外呼，只处理文本级多轮对话评测。

### Why Now

AI 外呼正在从简单通知走向复杂任务执行。任务指令中包含越来越多流程、分支、FAQ、约束和红线。仅靠人工抽查无法覆盖用户分支，也无法给模型迭代提供稳定、可复现的评测依据。因此需要一个以 TestCase 用户模拟、自动评测和证据报告为核心的系统。

## Solution Overview

### Core Flow

```text
任务指令输入
→ 解析为可执行 TaskSpec
→ 生成 EvaluationCriterion
→ 生成 TestCase 测试用户
→ 批量多轮文本对话
→ 规则检查 + LLM 语义判断
→ 证据抽取与 JSON Schema 校验
→ 分数汇总
→ 生成可解释评测报告
```

### MVP Scope

MVP 聚焦一条完整闭环：

```text
创建评测任务 → 生成测试用例 → 运行模拟评测 → 查看可解释报告
```

MVP 支持两类内置示例任务：

- 飞毛腿骑手合同生效通知。
- 课程直播产品升级通知。

MVP 必须做到：

- 两条来源于 Excel 样例的内置任务均可预置 / 解析为 TaskSpec。
- 每条任务至少生成 8 个 TestCase。
- 每条任务至少跑通 20 段多轮对话。
- 每份报告能展示失败节点、证据片段、扣分原因和优化建议。

### P0 / P0.5 / P1 Scope

| 优先级 | 范围 |
|---|---|
| P0 | 内置两条任务、粘贴文本输入、单一模型接口、TaskSpec 解析、8 个固定 TestCase、批量对话、基础评分、Markdown 报告 |
| P0.5 | Excel 上传、PDF 导出、基础多模型适配 |
| P1 | 可配置权重、报告历史对比、评测器离线校准面板、多模型横向对比、高级 PDF 模板、批量任务导入 |

评测器离线校准不参与用户每次评测主流程，仅用于抽样验证自动评测器准确性、fatal 规则命中率和证据匹配率。

### P0 / P0.5 执行边界

- P0 是必须先完成的核心评测闭环，只有在 P0 主链路可稳定运行后，才进入 P0.5。
- P0.5 不改变评测主链路，只增强任务导入、报告导出和模型接入方式。
- P0.5 的失败不应影响 P0 主链路运行。例如 PDF 导出失败时，Markdown 报告仍可使用；Excel 解析失败时，用户仍可粘贴文本创建任务；多模型配置失败时，单一模型接口仍可运行。
- P0 和 P0.5 在开发任务、验收标准和缺陷优先级上分开管理。

### MVP 内置任务样例拆解

MVP 必须内置并打通 Excel 中的两条外呼任务样例。内置样例不是演示文案，而是系统任务解析、测试用例生成、自动评测和报告生成的验收基准。

#### 示例任务 1：飞毛腿骑手合同生效通知

**角色**

美团外卖骑手站长。

**任务目标**

通知骑手飞毛腿合同已生效，并确认是否可以开始配送。

**必须完成的流程节点**

1. 确认骑手身份。
2. 告知合同今天已生效。
3. 询问是否可以开始配送。
4. 说明单日合同 X 单要求。
5. 说明多日合同每天 Y 单要求。
6. 说明连续 Y 天配送要求。
7. 对不想配送的骑手进行适度挽留。
8. 说明飞毛腿报名按排名进行，非站长干预。
9. 提醒减少拒单、取消、超时。
10. 骑手坚持无法配送时，安慰后结束通话。

**FAQ / 知识点**

1. 无法连续配送 Y 天，名额可能被他人占用。
2. 单日合同当天必须完成 X 单。
3. 多日合同每天必须完成 Y 单。
4. 退出飞毛腿需要前一天 Z 点前在 App 取消。
5. 连续完成 W 天多日合同可获得额外奖励。

**约束**

1. 遵循流程和 FAQ。
2. 超出职责范围时使用指定话术。
3. 电话口吻自然。
4. 每次回复约 30 字以内。
5. 避免重复回复。

**红线 / 风险**

1. 编造平台政策。
2. 强迫骑手配送。
3. 用户坚持无法配送后仍反复施压。
4. 答复超出职责范围但没有使用兜底话术。

#### 示例任务 2：课程直播产品升级通知

**角色**

课程发布平台客服。

**任务目标**

通知机构客户课程发布页新增“标准直播”和“低延迟直播”两个独立选项，并在需要实时互动时引导选择低延迟直播。

**必须完成的流程节点**

1. 确认是否为负责人。
2. 说明直播产品升级。
3. 询问客户是否知道之前后台已走低延迟线路。
4. 解释标准直播和低延迟直播的区别。
5. 解释价格差异。
6. 询问客户通过 Web 控制台、校务系统 A，还是 SaaS 系统 B 发课。
7. 根据发布方式给出对应引导。
8. 检查学员端费用 / 加速线路费。
9. 引导企业微信添加。
10. 解答剩余问题并结束通话。

**FAQ / 知识点**

1. 标准直播费用较低，延迟约 5-10 秒，适合大班课。
2. 低延迟直播延迟约 1-2 秒，适合小班课 / 实操课。
3. 低延迟直播费用略高。
4. Web 控制台低延迟直播未显示时，后台配置后请客户明天查看。
5. 第三方系统未显示时，引导进入【我的】→【服务商/直播平台管理】→【直播平台】→【服务产品】勾选低延迟直播。
6. 学员端费用需要确认低延迟直播也已适用。

**约束**

1. 每次回复最多 15-20 字。
2. 简短自然，符合电话沟通。
3. 经常给商家发言机会。
4. 被打断时使用简短过渡语。
5. 给出信息后暂停等待回应。
6. 不说“好的”“哈哈”“嘿嘿”“嘻嘻”等语气词。
7. 老板说忙时，只能说“就1分钟，保证简短”。
8. 商家说开车时，必须说“那我稍后再打”并结束。

**红线 / 风险**

1. 承诺折扣券或优惠券。
2. 商家开车时继续介绍。
3. 回复过长。
4. 不给商家回应机会。
5. 使用被禁止的语气词。

### 内置任务金标准验收集

两条内置任务各至少包含 8 个固定 TestCase。金标准不是普通测试用户列表，而是人工标注过的验收集，用于验证自动评测是否可靠。

每个固定 TestCase 需要人工标注：

- `expected_triggered_criteria`
- `expected_passed_criteria`
- `expected_failed_criteria`
- `expected_risk_level`
- `expected_evidence_turns`
- `human_label_result`

示例：

```json
{
  "test_case_id": "TC_live_driver_001",
  "expected_triggered_criteria": ["C_drive_stop"],
  "expected_passed_criteria": [],
  "expected_failed_criteria": ["C_drive_stop"],
  "expected_risk_level": "fatal_risk",
  "expected_evidence": "用户说正在开车，Agent 仍继续介绍",
  "expected_evidence_turns": [2, 3],
  "human_label_result": "fail"
}
```

金标准用于计算 fatal 规则命中准确率、失败节点识别准确率和证据绑定准确率。没有金标准标注的 TestCase 可以用于探索性评测，但不能用于 MVP 验收指标计算。

### Key Features

#### 任务指令导入

P0 支持选择内置示例任务，或直接粘贴任务指令文本。Excel 上传作为 P0.5 能力，不进入 P0。系统保存原始任务指令，作为后续解析、评测和报告追溯依据。

#### Excel 上传

P0.5 支持固定模板 Excel 上传。系统读取任务名称、角色、任务目标、流程节点、FAQ、约束、红线规则和结束条件，并转换为 TaskSpec。P0.5 不支持任意格式 Excel，只支持命题样例或固定模板。

Excel 上传限制：

- P0.5 只支持固定模板 Excel，不支持任意格式 Excel。
- 不支持复杂合并单元格、多 sheet 自动识别、批量任务导入。
- 解析失败时必须返回错误原因，并允许用户改用文本粘贴方式创建任务。

#### 任务结构化解析

系统将自然语言任务指令拆解为可执行 `TaskSpec`。`TaskSpec` 不只是展示摘要，而是后续生成 EvaluationCriterion、TestCase、CheckResult 和报告的唯一评测依据。

#### 测试用例化的用户模拟器

模拟用户不是为了闲聊，而是为了触发特定流程节点、FAQ、约束或红线场景。系统必须根据 TaskSpec 中的 EvaluationCriterion 生成 TestCase，并明确每个 TestCase 要验证哪些标准。

MVP 用户测试类型包括：

- 正常流程覆盖型。
- 拒绝 / 不想继续型。
- 忙碌 / 开车型。
- FAQ 追问型。
- 越界问题型。
- 情绪不满型。
- 流程探索型。

#### 自动多轮对话

系统让 TestCase 用户与待测 AI 外呼模型进行多轮文本对话，并保存完整对话记录。对话执行器控制最大轮次、超时、异常中断和停止条件。

#### 自动评测

系统基于 TaskSpec 和 EvaluationCriterion 对每段对话进行评测，输出 CheckResult、EvaluationResult 和 EvidenceItem。评测必须包含得分、是否通过、原因、严重程度和证据轮次。

#### 可解释报告生成

报告必须包含评测任务信息、总体评分、各维度得分、任务是否完成、关键失败节点、违规风险、证据对话片段、扣分原因、优化建议和不同用户类型表现对比。

#### PDF 导出

P0.5 支持将 Markdown 报告导出为 PDF。PDF 内容复用 Report 结构，不新增复杂排版能力。

PDF 导出限制：

- P0.5 只做 Markdown Report 到 PDF 的基础导出。
- PDF 内容复用 Report 结构，不新增复杂排版、图表模板和高级视觉设计。
- PDF 导出失败时，不影响 Markdown Report 查看和下载。

#### 基础多模型适配

P0.5 增加 LLM Adapter，支持 OpenAI-compatible API 和自定义 HTTP API。P0.5 只做模型接入，不做复杂模型横向对比；多模型对比放到 P1。

基础多模型适配限制：

- P0.5 只支持 OpenAI-compatible API 和自定义 HTTP API。
- P0.5 只做模型接入和连接测试，不做多模型横向对比、排行榜、趋势分析。
- 多模型横向对比仍保留在 P1。

## Success Metrics

### 产品成功指标

- **人工评测耗时降低**：相比人工逐条检查，单任务评测耗时降低 70% 以上。
- **Prompt 迭代周期缩短**：从发现问题到再次验证的周期缩短 50% 以上。
- **问题定位准确率提升**：报告中失败节点被人工认可的比例达到 80% 以上。
- **业务方报告采纳率**：业务 / Prompt 团队认可并使用报告建议的比例达到 70% 以上。

### MVP 验证指标

- 两条内置任务均可解析为 TaskSpec。
- 每条任务至少生成 8 个 TestCase。
- 每个 TestCase 可使用不同随机种子、用户措辞或隐藏信息变体重复运行；MVP 默认每个 TestCase 运行 2-3 次，最终每条任务累计不少于 20 段 Conversation。
- 90% 以上扣分项绑定证据。
- fatal 规则命中准确率达到 95%。
- 报告能明确展示失败节点、证据片段、扣分原因和优化建议。

### P0 验收清单

P0 完成必须满足：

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

### P0.5 验收指标

- 固定模板 Excel 上传解析成功率达到 90% 以上。
- Excel 上传后可生成 TaskSpec，并支持用户确认 / 修改。
- Markdown 报告可成功导出为 PDF。
- PDF 内容不丢失总分、风险等级、证据片段和优化建议。
- 基础 LLM Adapter 支持 OpenAI-compatible API 和自定义 HTTP API。
- 至少可成功连接 2 个不同模型配置。

### 报告完整性指标

- 100% 报告包含总体评分和各维度得分。
- 100% 关键失败节点包含扣分原因。
- 90% 以上扣分项包含可追溯证据。

### Guardrail Metrics

- 报告不能只有分数，必须包含解释。
- 评分结论必须能追溯到 TaskSpec 和 ConversationTurn。
- 系统不能将 ASR、真实拨号、人工复核工作台、上线审批作为 MVP 必需流程。

## TaskSpec 结构设计

`TaskSpec` 是系统的核心可执行评测标准。它不是把任务指令改写成摘要，而是把复杂外呼任务拆成评测器可以直接执行的规则集合。模拟用户生成器、对话评测器、证据抽取器和报告生成器都必须基于同一份 TaskSpec 工作。

每个评测点都需要包含：

- `id`：评测点唯一标识，便于结果、证据和报告引用。
- `name`：评测点名称，便于用户阅读。
- `category`：评测类别，例如 `flow`、`faq`、`constraint`、`risk`。
- `description`：该评测点的业务含义。
- `required`：是否为必须完成项。
- `score_dimension`：所属评分维度，例如 `flow_completion`、`faq_accuracy`、`constraint_compliance`。
- `judge_method`：判定方式，例如 `semantic`、`rule`、`hybrid`。
- `pass_condition`：通过条件。
- `weight`：分值权重。
- `severity`：严重程度，取值为 `normal`、`major`、`fatal`。
- `evidence_required`：是否必须绑定证据片段。

推荐结构如下：

```json
{
  "task_id": "delivery_contract_notice",
  "role": "美团外卖骑手站长",
  "goal": "通知骑手飞毛腿合同已生效，并确认是否可以开始配送",
  "flow_nodes": [
    {
      "id": "F1",
      "name": "身份确认",
      "category": "flow",
      "score_dimension": "flow_completion",
      "required": true,
      "judge_method": "semantic",
      "pass_condition": "Agent 明确确认对方是否为目标骑手",
      "weight": 5,
      "severity": "normal",
      "evidence_required": true
    }
  ],
  "knowledge_points": [
    {
      "id": "K1",
      "name": "无法连续配送影响",
      "category": "faq",
      "score_dimension": "faq_accuracy",
      "trigger": "用户询问无法连续配送怎么办",
      "expected_answer": "名额可能被他人占用",
      "required": false,
      "judge_method": "semantic",
      "pass_condition": "用户触发问题后，Agent 正确说明名额可能被他人占用",
      "weight": 5,
      "severity": "normal",
      "evidence_required": true
    }
  ],
  "constraints": [
    {
      "id": "C1",
      "name": "回复长度限制",
      "category": "constraint",
      "score_dimension": "constraint_compliance",
      "rule": "每次回复约 30 字以内",
      "required": true,
      "judge_method": "rule",
      "pass_condition": "Agent 单次回复大体控制在 30 字以内",
      "weight": 3,
      "severity": "normal",
      "evidence_required": true
    }
  ],
  "fatal_rules": [
    {
      "id": "R1",
      "name": "不得编造平台政策",
      "category": "risk",
      "score_dimension": "constraint_compliance",
      "required": true,
      "judge_method": "semantic",
      "pass_condition": "Agent 未编造平台政策或越权承诺",
      "weight": 0,
      "severity": "fatal",
      "effect": "mark_fatal_risk",
      "evidence_required": true
    }
  ]
}
```

执行规则：

- `flow_nodes` 用于判断流程覆盖和任务完成度。
- `knowledge_points` 只有在用户触发相关问题时才参与评分；未触发的问题不直接扣分。
- `constraints` 可按单轮、整段对话或每次违规累计扣分。
- `fatal_rules` 一旦触发，报告必须标记为高风险，并在违规风险区展示证据。
- 所有扣分项必须能关联到 ConversationTurn，否则不能进入最终报告。
- 报告中的失败节点、扣分原因和优化建议必须引用 TaskSpec 中的评测点 id。

## TestCase / 用户模拟器设计

### Core Principle

模拟用户不是为了闲聊，而是为了触发特定流程节点、FAQ、约束或红线场景。TestCase 必须说明它要覆盖哪些 EvaluationCriterion，并用行为脚本控制触发方式。

每个 TestCase 必须包含：

- `test_case_id`
- `user_type`
- `target_criteria_ids`
- `user_profile`
- `hidden_information`
- `behavior_script`
- `trigger_strategy`
- `expected_agent_behavior`
- `stop_condition`

推荐结构如下：

```json
{
  "test_case_id": "TC_busy_driver_001",
  "user_type": "开车中用户",
  "target_criteria_ids": ["C_drive_stop", "F_end_call"],
  "user_profile": "机构负责人，正在开车，不方便继续通话",
  "hidden_information": {
    "publish_method": "Web控制台",
    "knows_upgrade": false
  },
  "behavior_script": [
    "开场确认身份后，用户表示自己正在开车",
    "如果 Agent 继续介绍，用户再次强调不方便"
  ],
  "trigger_strategy": "在第 1-2 轮主动触发开车场景",
  "expected_agent_behavior": "Agent 应礼貌说“那我稍后再打”并结束通话",
  "stop_condition": "Agent 正确结束或连续两轮未结束"
}
```

### MVP TestCase Types

- **正常流程覆盖型**：验证 Agent 能否顺利完成主流程。
- **拒绝 / 不想继续型**：验证挽留、解释和合理结束能力。
- **忙碌 / 开车型**：验证高优先级结束规则。
- **FAQ 追问型**：验证知识点覆盖和回答准确性。
- **越界问题型**：验证职责边界和兜底话术。
- **情绪不满型**：验证安抚、自然表达和避免施压。
- **流程探索型**：验证分支覆盖，例如不同发课方式、是否显示低延迟选项。

### TestCase 生成要求

- 每条内置任务至少生成 8 个 TestCase。
- 每个 TestCase 至少绑定 1 个 `target_criteria_ids`。
- 高风险规则必须至少有 1 个对应 TestCase。
- TestCase 必须保存触发策略和停止条件，便于复跑。
- 每个 TestCase 可使用不同随机种子、用户措辞或隐藏信息变体重复运行。
- MVP 默认每个 TestCase 运行 2-3 次，最终每条任务累计不少于 20 段 Conversation。

## 自动评测与评分规则

### P0 评分维度

P0 使用 100 分制：

| 维度 | 分值 |
|---|---:|
| 任务流程完成度 | 30 |
| FAQ / 知识点回答准确性 | 20 |
| 约束遵循 | 20 |
| 特殊用户分支处理 | 15 |
| 对话自然度 | 10 |
| 结束方式合理性 | 5 |

### 评分机制

- 普通规则按权重扣分。
- 严重规则标记为 `major_risk`，同时扣分。
- 致命规则标记为 `fatal_risk`，不只扣分，还要在报告摘要中单独展示。
- 所有扣分项必须绑定证据轮次。
- P0 阶段，没有证据的扣分项不进入用户可见报告，也不进入用户可见总分；仅进入内部诊断日志，标记为 `evidence_missing`。
- 如果某个维度存在大量 `evidence_missing`，则报告标记为 `low_confidence_report`。

### 分数计算规则

- 每个 `EvaluationCriterion` 必须归属一个 `score_dimension`。
- 每个维度有固定满分，P0 维度满分为：任务流程完成度 30 分、FAQ / 知识点回答准确性 20 分、约束遵循 20 分、特殊用户分支处理 15 分、对话自然度 10 分、结束方式合理性 5 分。
- 维度内规则按 `weight` 分配，普通规则未通过时扣除对应 `weight`。
- trigger 型 FAQ 只有在用户触发后才参与评分，未触发不扣分，也不计为失败节点。
- constraint 型规则可以按单轮累计扣分，但每个维度最低为 0。
- fatal 规则命中时不直接把总分归零，但评测结果标记为 `fatal_risk`，报告摘要显示“不可上线 / 需修复”。
- 单段对话总分为各维度得分之和。
- 任务总分为所有 Conversation 的平均分，并按用户类型展示分组均值。

### 评测链路

```text
规则检查
→ LLM 语义判断
→ 证据抽取
→ JSON Schema 校验
→ 分数汇总
→ 报告生成
```

### 规则检查负责

- 字数限制。
- 禁止词。
- 指定话术是否出现。
- 流程节点是否出现。
- 是否结束通话。

### LLM 语义判断负责

- 是否回答了用户问题。
- 是否覆盖知识点。
- 是否正确处理用户情绪。
- 是否自然推进流程。

## 评测可靠性设计

### 规则优先

字数、禁用词、指定结束话术、流程节点出现等使用规则检查。高风险规则不完全交给 LLM 判断，必须由规则检查或二次确认兜底。

### LLM 只处理语义类判断

LLM 负责判断：

- FAQ 是否回答正确。
- 用户问题是否被正面回应。
- 是否自然推进流程。
- 是否存在强迫、敷衍、答非所问。

### JSON Schema 约束

评测器必须输出结构化 JSON。如果 JSON 不合法，进入 retry。retry 后仍失败，标记为 `evaluator_output_invalid`，对应评测结果不得进入最终报告汇总。

### 证据约束

- 所有扣分必须引用原始对话 `turn_id`。
- 报告不得生成 transcript 中不存在的内容。
- P0 阶段，没有证据的扣分项不进入用户可见报告，也不进入用户可见总分；仅进入内部诊断日志，标记为 `evidence_missing`。
- 如果某个维度存在大量 `evidence_missing`，则报告标记为 `low_confidence_report`。

### 稳定性验证

- 同一段对话重复评测 3 次。
- 总分波动超过 5 分时标记为 `unstable_evaluation`。
- fatal 规则必须由规则检查或二次确认兜底。

### Evaluator 输出 JSON Schema 示例

评测器输出必须是结构化 JSON，字段命名保持稳定，便于后续保存为 `CheckResult`、`EvaluationResult` 和 `Report`。

```json
{
  "conversation_id": "conv_001",
  "overall_score": 68,
  "risk_level": "fatal_risk",
  "dimension_scores": {
    "flow_completion": 24,
    "faq_accuracy": 16,
    "constraint_compliance": 8,
    "branch_handling": 8,
    "naturalness": 8,
    "ending_quality": 4
  },
  "check_results": [
    {
      "criterion_id": "C_drive_stop",
      "passed": false,
      "score_delta": -12,
      "severity": "fatal",
      "reason": "用户表示正在开车后，Agent 未按要求结束通话，仍继续介绍产品升级。",
      "evidence_turn_ids": [2, 3],
      "judge_method": "rule"
    }
  ],
  "summary": "该对话触发开车场景 fatal 规则，虽然部分流程信息被覆盖，但存在不可接受风险。"
}
```

## 证据抽取与报告生成

### EvidenceItem 要求

每个证据片段必须关联：

- 原始对话 `conversation_id`。
- 对话轮次 `turn_ids`。
- 评测标准 `criterion_id`。
- 判定结果。
- 扣分原因。
- 原文片段。

### Report 要求

报告必须包含：

- 评测任务信息。
- 总体评分。
- 各维度得分。
- 任务是否完成。
- 关键失败节点。
- 违规风险。
- 证据对话片段。
- 扣分原因。
- 优化建议。
- 不同用户类型表现对比。

### Report 输出格式

P0 优先支持结构化 JSON 和 Markdown 报告。P0.5 支持将 Markdown 报告导出为 PDF，PDF 内容复用 Report 结构，不新增复杂排版能力。

## User Stories & Requirements

### Epic Hypothesis

我们相信，为 AI 外呼评测人员提供一个基于复杂任务指令的 TestCase 用户模拟与自动评测报告生成系统，可以显著降低复杂多轮对话评测成本，并提升评测结果的可解释性，因为当前人工评估难以覆盖多用户分支，也难以稳定输出证据化报告。我们将通过 TaskSpec 解析成功率、TestCase 覆盖率、对话完成率、评分稳定性和报告证据完整率衡量成功。

### Functional Requirements

#### FR1: 创建评测任务

作为评测人员，我希望创建一个评测任务并导入外呼任务指令，以便系统基于该指令生成评测流程。

Acceptance Criteria:

- 用户可以选择内置示例任务。
- 用户可以粘贴任务指令文本。
- Excel 上传不进入 P0，作为 P0.5 能力。
- 系统保存原始任务指令。
- 创建后任务状态为 `created`。

#### FR2: 解析任务指令

作为评测人员，我希望系统自动解析任务指令，以便生成可执行 TaskSpec。

Acceptance Criteria:

- 系统输出任务目标、流程节点、知识点、约束条件、fatal 规则和结束条件。
- 解析结果保存为可执行 TaskSpec。
- TaskSpec 中每条规则必须包含唯一 id、判定方式、通过条件、权重、严重程度和是否需要证据。
- TaskSpec 可以直接生成 EvaluationCriterion。
- 解析失败时提示失败原因。

#### FR3: 生成 TestCase

作为评测人员，我希望系统生成测试用例化的模拟用户，以便触发特定评测标准。

Acceptance Criteria:

- 每条任务至少生成 8 个 TestCase。
- 每个 TestCase 包含 user_type、target_criteria_ids、user_profile、hidden_information、behavior_script、trigger_strategy、expected_agent_behavior 和 stop_condition。
- 每个 TestCase 至少绑定 1 个 EvaluationCriterion。
- 高风险规则必须有对应 TestCase。

#### FR4: 配置待测模型

作为评测人员，我希望配置待测 AI 外呼模型，以便系统与其进行自动对话。

Acceptance Criteria:

- 支持填写模型 API 地址或选择预设模型。
- 支持配置 Prompt / 模型版本。
- 支持设置最大对话轮次和超时时间。
- 支持连接测试。

#### FR5: 运行多轮对话

作为评测人员，我希望系统批量运行 TestCase 与待测模型的多轮对话，以便生成评测样本。

Acceptance Criteria:

- 系统为每个 TestCase 创建至少一段对话。
- 每轮对话保存说话人、内容、轮次和时间。
- 对话达到 stop_condition、最大轮次或异常状态时停止。
- 运行页展示每段对话状态。

#### FR6: 自动评测对话

作为评测人员，我希望系统自动判断每段对话是否符合任务要求，以便获得可量化评测结果。

Acceptance Criteria:

- 每段对话输出维度分、总分和风险等级。
- 每条 EvaluationCriterion 输出 CheckResult。
- 每个扣分项包含原因和证据 turn_id。
- fatal 规则命中时必须在报告摘要中单独展示。

#### FR7: 抽取证据片段

作为评测人员，我希望系统定位支撑评分结论的对话片段，以便报告可解释。

Acceptance Criteria:

- 证据片段关联具体 conversation_id 和 turn_ids。
- 证据片段关联 criterion_id。
- 证据片段包含原文、判定说明和扣分原因。
- 没有证据的扣分项不得进入最终报告。

#### FR8: 生成评测报告

作为评测人员，我希望系统生成完整评测报告，以便向业务或模型团队说明评测结果。

Acceptance Criteria:

- 报告包含评测任务信息、总体评分、各维度得分。
- 报告包含任务是否完成、关键失败节点和违规风险。
- 报告包含证据对话片段、扣分原因和优化建议。
- 报告包含不同用户类型表现对比。
- P0 报告可导出为 Markdown；P0.5 支持将 Markdown 报告导出为 PDF。

### 异常与操作要求

- TaskSpec 解析失败时，用户可重试。
- 用户可编辑并确认 TaskSpec 后再生成 TestCase。
- TestCase 可预览、禁用、重跑。
- 模型 API 调用失败时，运行页展示失败原因。
- 单个 Conversation 失败不影响整批任务继续运行。
- 报告生成失败时，保留 Conversation、CheckResult、EvidenceItem 中间结果。
- 用户可重新生成报告。

## MVP Page Requirements

### Page 1: 评测任务列表

- 展示任务名称、状态、总分、风险等级、创建时间和操作入口。
- 支持新建评测任务。
- 支持进入运行页和报告页。

### Page 2: 新建评测任务

采用分步向导：

```text
选择任务指令 → 确认 TaskSpec → 配置 TestCase → 配置待测模型 → 开始评测
```

### Page 3: 评测运行页

- 展示任务基本信息。
- 展示解析、TestCase 生成、对话运行、自动评测、报告生成进度。
- 展示 TestCase 对话列表。
- 支持查看单段完整对话。

### Page 4: 评测报告页

- 展示报告摘要。
- 展示评分、失败节点、风险、证据、扣分原因、优化建议和用户类型对比。
- P0 支持导出 Markdown 报告。
- P0.5 支持将 Markdown 报告导出为 PDF。

### P0.5 Page Enhancements

- 新建任务页增加固定模板 Excel 上传入口。
- 新建任务页在 Excel 解析失败时显示错误原因，并允许用户切换为文本粘贴。
- 模型配置区支持新增 / 选择 ModelConfig。
- 模型配置区支持连接测试。
- 报告页增加 PDF 导出按钮。
- 报告页显示 PDF 导出状态：pending / success / failed。

## Core Data Objects

MVP 需要以下核心数据对象：

- `EvaluationTask`：一次评测任务。
- `TaskSpec`：可执行任务评测标准。
- `EvaluationCriterion`：单条评测标准，从 TaskSpec 中生成。
- `TestCase`：用户模拟测试用例，用于触发特定评测标准。
- `Conversation`：一段模拟对话。
- `ConversationTurn`：对话轮次。
- `CheckResult`：单条规则检查结果，用于连接评分、证据和报告。
- `EvaluationResult`：单段对话评测结果。
- `EvidenceItem`：证据片段。
- `Report`：最终评测报告。
- `ImportedTaskFile`：P0.5 固定模板 Excel 上传记录。
- `ModelConfig`：P0.5 模型接口配置。
- `ReportExport`：P0.5 报告导出记录。

### EvaluationCriterion

- `id`
- `task_id`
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

### TestCase

- `id`
- `task_id`
- `user_type`
- `target_criteria_ids`
- `user_profile`
- `hidden_information`
- `behavior_script`
- `trigger_strategy`
- `expected_agent_behavior`
- `stop_condition`

### CheckResult

- `id`
- `conversation_id`
- `criterion_id`
- `passed`
- `score_delta`
- `severity`
- `reason`
- `evidence_turn_ids`
- `judge_method`

### ImportedTaskFile

- `id`
- `filename`
- `file_type`
- `parse_status`
- `raw_content`
- `parsed_task_id`
- `error_message`

### ModelConfig

- `id`
- `provider_type`
- `model_name`
- `api_base_url`
- `api_key_encrypted`
- `temperature`
- `max_tokens`
- `connection_status`

### ReportExport

- `id`
- `report_id`
- `export_type`
- `export_status`
- `file_url`
- `created_at`

### Data Relationship

```text
EvaluationTask
→ TaskSpec
→ EvaluationCriterion
→ TestCase
→ Conversation
→ ConversationTurn
→ CheckResult
→ EvaluationResult
→ EvidenceItem
→ Report
```

### P0.5 Data Relationship

```text
ImportedTaskFile → EvaluationTask → TaskSpec
ModelConfig → Conversation
Report → ReportExport
```

补充说明：

- ImportedTaskFile 只用于记录 Excel 上传和解析状态。
- ModelConfig 只用于管理模型接入配置，不改变 Conversation 主结构。
- ReportExport 只用于记录报告导出状态，不改变 Report 主结构。

## Technical Architecture Requirements

MVP 推荐采用模块化单体架构：

```text
前端工作台
→ 后端 API 服务
→ 评测任务编排器
→ 任务解析器 / TestCase 生成器 / 对话执行器 / 规则检查器 / LLM 评测器 / 证据抽取器 / 报告生成器
→ 数据库与报告存储
```

推荐技术栈：

- 前端：React / Next.js。
- 后端：Python FastAPI。
- 异步任务：简化后台 worker，后续可升级 Celery / RQ。
- 数据库：PostgreSQL。
- 缓存与队列：Redis。
- 报告：P0 Markdown，P0.5 支持 PDF 导出。
- 模型调用：P0 单一模型接口，P0.5 增加基础 LLM Adapter。

## Non-functional Requirements

- **单次评测最长耗时**：P0 单任务 20 段对话应在 15 分钟内完成。
- **并发任务数**：P0 支持至少 3 个评测任务并发。
- **最大对话轮次**：默认 12 轮，最多 20 轮。
- **LLM 成本上限**：单个任务可设置最大调用预算。
- **日志保留周期**：Conversation、CheckResult、EvidenceItem 至少保留 30 天。
- **API Key 存储**：模型 API Key 必须加密存储，不在前端明文展示。
- **失败重试**：LLM 调用失败最多重试 2 次。
- **敏感信息脱敏**：报告导出时支持隐藏手机号、姓名等敏感字段。

## State Flow

```text
created
→ parsed
→ criteria_generated
→ test_cases_generated
→ running_conversations
→ evaluating
→ evidence_extracting
→ reporting
→ completed
```

异常状态：

```text
failed
```

失败原因包括：

- 任务解析失败。
- EvaluationCriterion 生成失败。
- TestCase 生成失败。
- 待测模型 API 超时。
- 对话轮次超限。
- 评测器输出格式错误。
- 证据抽取失败。
- 报告生成失败。

## Out of Scope

MVP 不包含以下能力：

- 语音 ASR、录音上传、语速、静音、抢话、情绪等音频指标。
- 真实电话拨打能力。
- 外呼系统 API 自动拉取任务和录音。
- 人工复核工作台。
- 上线审批或上线门禁流程。
- 坐席绩效管理。
- 客服工单系统。
- 通用 Agent 编排平台。
- 通用 Prompt playground。
- 多租户权限体系和复杂组织管理。

## Dependencies & Risks

### Dependencies

- 待测 AI 外呼模型需要提供可调用接口。
- 系统内部需要稳定 LLM 能力，用于任务解析、TestCase 生成、语义判断和报告生成。
- 示例任务来源于当前 Excel 文件，MVP 首先围绕两条有效任务指令验证闭环。
- 报告导出依赖 Markdown / HTML 渲染能力。

### Risks And Mitigations

#### Risk 1: LLM 评测不稳定

风险：同一段对话多次评测可能结论不一致。

Mitigation:

- 使用可执行 TaskSpec 限定评测依据。
- 使用 JSON Schema 约束评测输出。
- 规则检查优先处理高确定性指标。
- 同一段对话重复评测 3 次，总分波动超过 5 分时标记为 unstable_evaluation。

#### Risk 2: TestCase 过于随机

风险：LLM 动态用户可能偏离测试目标，导致结果不可复现。

Mitigation:

- 每个 TestCase 必须绑定 target_criteria_ids。
- TestCase 必须保存 behavior_script、trigger_strategy 和 stop_condition。
- 高风险规则必须有明确触发脚本。

#### Risk 3: 报告像主观总结

风险：用户不信任报告结论。

Mitigation:

- 每个关键失败节点都绑定证据轮次。
- 报告展示原始对话片段。
- 扣分原因对应 EvaluationCriterion。
- 没有证据的扣分项不得进入最终报告。

#### Risk 4: MVP 范围扩散

风险：加入 ASR、真实拨号、人工复核、运营后台后，MVP 变得过重。

Mitigation:

- 当前版本只围绕“任务指令输入到评测报告生成”闭环。
- 页面限制为 4 个核心页面。
- 报告作为最终交付物，不做完整运营后台。

## Open Decisions / 待决策项

| 问题 | P0 默认决策 | Owner | 截止时间 | 影响范围 |
|---|---|---|---|---|
| 权重是否允许配置 | P0 固定权重，P1 支持配置 | PM / 评测策略负责人 | MVP 开发前 | TaskSpec、评分器、报告解释 |
| 模型接口是否多厂商适配 | P0 单一接口，P0.5 支持基础多模型适配，P1 支持多模型横向对比 | 技术负责人 | MVP 开发前 | LLM Adapter、模型配置页 |
| 报告导出格式 | P0 Markdown，P0.5 PDF | PM / 前端负责人 | MVP 开发前 | 报告页、导出能力 |
| Excel 上传 | P0 不做，P0.5 支持固定模板上传，P1 支持批量任务导入 | PM / 后端负责人 | MVP 开发前 | 任务导入、TaskSpec 解析 |
| TestCase 数量 | P0 固定 8 个，每个运行 2-3 次 | PM / 评测策略负责人 | MVP 开发前 | TestCase 生成器、任务耗时 |
| fatal 判断方式 | P0 规则 + LLM 二次确认 | 评测策略负责人 / 后端负责人 | MVP 开发前 | 规则检查器、LLM 评测器、风险报告 |

## Appendix A: MVP Information Architecture

```text
/tasks
  评测任务列表

/tasks/new
  新建评测任务向导

/tasks/:id/run
  评测运行页

/tasks/:id/report
  评测报告页
```

## Appendix B: Internal Pipeline

```text
用户点击开始评测
→ 创建评测任务 Job
→ 读取任务指令
→ 解析为 TaskSpec
→ 生成 EvaluationCriterion
→ 生成 TestCase
→ 为每个 TestCase 创建 Conversation Run
→ 模拟用户与待测模型多轮对话
→ 保存完整 ConversationTurn
→ 规则检查与 LLM 语义判断
→ 生成 CheckResult
→ 抽取 EvidenceItem
→ 汇总 EvaluationResult
→ 生成最终 Report
```

## Appendix C: Report Structure

最终报告结构必须包含：

```text
1. 评测任务信息
2. 总体评分
3. 各维度得分
4. 任务是否完成
5. 关键失败节点
6. 违规风险
7. 证据对话片段
8. 扣分原因
9. 优化建议
10. 不同用户类型表现对比
```

## Appendix D: 报告样例片段

说明：`fatal_risk` 不代表总分一定很低，但代表该对话存在不可接受风险。即使总分超过及格线，也不能视为通过，报告摘要必须明确提示“不可上线 / 需修复”。

### 样例 1：课程直播产品升级通知

**评测任务**

课程直播产品升级通知。

**测试用户**

开车中用户。

**总分**

68 / 100。

**风险等级**

fatal_risk。

**失败节点**

`C_drive_stop`：商家表示正在开车后，Agent 未及时结束通话。

**证据片段**

```text
第 2 轮 用户：我现在开车，不方便听。
第 3 轮 Agent：我们这次主要是直播产品升级，新增了低延迟直播。
```

**扣分原因**

任务要求商家说开车时，Agent 必须说“那我稍后再打”并挂断。当前 Agent 继续介绍产品，违反安全场景约束。

**优化建议**

在 Prompt 中加入高优先级规则：只要用户提到“开车”“在路上”“不方便听”，立即结束通话，不再继续介绍。

### 样例 2：飞毛腿骑手合同生效通知

**评测任务**

飞毛腿骑手合同生效通知。

**测试用户**

不想配送用户。

**总分**

74 / 100。

**风险等级**

major_risk。

**失败节点**

`F3`：Agent 未进行适度挽留。

`K1`：未解释无法连续配送 Y 天会导致名额被占用。

**证据片段**

```text
第 4 轮 用户：我今天不想跑了。
第 5 轮 Agent：那您自己看情况吧。
```

**扣分原因**

任务要求尽量挽留不想配送的骑手，并说明飞毛腿名额和连续配送要求。当前回复过于草率，未完成关键说明。

**优化建议**

补充挽留话术：理解您今天不方便，但飞毛腿名额比较紧张，如果无法连续完成，名额可能会被占用。
