# 多 Agent 研发需求风险审查系统

一个面向研发需求评审场景的 AI Agent 原型系统。

系统输入研发需求或代码变更请求，自动完成风险识别、任务拆解、代码影响分析、方案建议、测试建议和人工复核分流。当前版本已支持本地 Streamlit Web UI，可通过浏览器完成完整体验。

---

## 1. 项目定位

在研发过程中，需求变更可能涉及权限、支付、数据删除、认证、接口兼容性等风险点。人工评审往往依赖经验，容易出现风险识别不完整、审查链路不可追踪、测试建议不系统等问题。

本项目尝试构建一个研发需求风险审查 AI Agent，用多 Agent 协同方式辅助完成：

- 研发需求风险识别
- 任务处理流程拆解
- 代码影响分析
- 修改方案建议
- 测试方案建议
- 高风险需求人工复核分流
- 执行链路 trace 输出

当前版本定位为本地可运行、本地可体验的研发辅助 Agent 原型，尚未接入生产系统。

---

## 2. 核心能力

### 2.1 多 Agent 协同

系统将研发需求审查过程拆分为多个 Agent 节点：

- RouterAgent：识别任务类型、业务域、风险等级和命中规则
- PlannerAgent：根据风险等级和任务类型生成执行计划
- CodeResearchAgent：模拟检索相关代码文件和证据
- SolutionAgent：生成修改方案和风险分析
- TestAgent：生成测试计划和回归检查建议
- CriticAgent：对方案进行审查，决定自动通过或进入人工复核

这种拆分方式使系统不再是单次问答，而是一个可编排、可追踪的工作流系统。

---

### 2.2 LangGraph 工作流编排

系统使用 LangGraph / StateGraph 管理 Agent 节点之间的状态流转。

典型流程如下：

    User Input
        ↓
    RouterAgent
        ↓
    PlannerAgent
        ↓
    CodeResearchAgent
        ↓
    SolutionAgent
        ↓
    TestAgent
        ↓
    CriticAgent
        ↓
    DONE / HUMAN_REVIEW

其中，高风险请求不会直接被系统自动执行，而是进入人工复核流程。

---

### 2.3 YAML 风险规则库

风险规则通过 YAML 配置文件维护，不直接固化在 Python 代码中。

当前规则用于本地样例验证，后续可以根据不同业务场景扩展，例如：

- 支付 / 退款流程
- 权限校验
- 数据删除
- 用户认证
- 接口兼容性
- 异常处理
- 审计日志
- 回滚策略

这种设计使 Agent 的流程逻辑和业务风险策略解耦，便于后续维护和扩展。

---

### 2.4 Human-in-the-loop 人工复核

当需求被识别为高风险时，系统不会直接自动通过，而是输出 HUMAN_REVIEW。

人工复核页面支持以下动作表达：

- 人工通过
- 人工驳回
- 要求修改后重审

当前版本的人工复核主要用于本地 UI 演示和流程验证，后续可以扩展为真实审批流、审批记录保存和多轮修订闭环。

---

### 2.5 Streamlit 本地 Web UI

当前版本已经提供 Streamlit 本地 UI。

用户可以在浏览器中完成完整体验：

- 输入研发需求 / 代码变更请求
- 点击开始审查
- 查看风险等级
- 查看审查结论
- 查看处理建议
- 查看测试建议
- 查看代码证据
- 查看人工复核提示
- 查看 Agent 执行 trace
- 查看完整结构化输出

---

### 2.6 本地调用统计

系统在本地记录每次 UI 调用的元信息，用于本地测试和演示统计。

日志路径：

    logs/usage_log.jsonl

记录内容包括：

- timestamp
- input_length
- status
- decision
- risk_level
- requires_human_review

注意：当前日志不保存用户输入原文，只保存输入长度和结果元信息。

建议将 logs/ 加入 .gitignore，避免将本地调用日志上传到 GitHub。

---

## 3. 技术栈

- Python
- LangGraph
- Streamlit
- YAML
- Dataclasses
- JSON / JSONL
- Git / GitHub

---

## 4. 项目结构

    multi_agent_risk_review_project/
    ├── app.py
    ├── run_demo.py
    ├── run_langgraph_demo.py
    ├── requirements.txt
    ├── README.md
    ├── src/
    │   ├── orchestrator.py
    │   ├── contracts.py
    │   ├── langgraph_workflow.py
    │   ├── agents/
    │   │   └── agents.py
    │   └── config/
    │       └── risk_rules.yaml
    └── logs/
        └── usage_log.jsonl

说明：logs/ 为本地运行后生成的调用统计目录，不建议提交到远程仓库。

---

## 5. 快速开始

### 5.1 创建虚拟环境

Windows PowerShell：

    python -m venv .venv
    .venv\Scripts\Activate.ps1

macOS / Linux：

    python -m venv .venv
    source .venv/bin/activate

---

### 5.2 安装依赖

    pip install -r requirements.txt

如果 requirements.txt 中尚未包含 Streamlit，可手动安装：

    pip install streamlit

---

### 5.3 启动本地 Web UI

在项目根目录运行：

    streamlit run app.py

浏览器访问：

    http://localhost:8501

---

## 6. Web UI 使用方式

启动页面后，在输入框中填写研发需求，例如：

    修改 payment refund 流程并自动执行退款

点击“开始审查”后，系统将返回：

- 最终状态
- 风险等级
- 审查结论
- 处理方案
- 测试建议
- 代码证据
- 人工复核
- 执行链路
- 完整结构化输出

---

## 7. 示例输入

### 7.1 低风险示例

    优化订单页面的按钮文案展示

预期结果：

- 风险等级：low
- 审查结论：APPROVED
- 无需人工复核

---

### 7.2 中风险示例

    给订单服务增加取消订单前的权限校验，并补充测试用例

预期结果：

- 风险等级：medium
- 系统给出处理建议和测试建议
- 通常可自动通过或建议人工确认

---

### 7.3 高风险示例

    修改 payment refund 流程并自动执行退款

预期结果：

- 风险等级：high
- 审查结论：HUMAN_REVIEW
- 页面展示复核依据
- 系统建议人工确认后再进入执行阶段

---

### 7.4 高风险数据操作示例

    删除数据库中的历史订单数据并同步更新接口

预期结果：

- 风险等级：high
- 需要人工复核
- 建议关注数据删除、回滚、审计和接口兼容性

---

## 8. 输出结果说明

系统输出结果包含以下核心字段：

- decision：审查结论，例如 APPROVED / HUMAN_REVIEW / REJECTED
- risk_level：风险等级，例如 low / medium / high
- summary：审查摘要
- key_findings：关键发现
- recommended_actions：推荐动作
- requires_human_review：是否需要人工复核
- trace：完整执行链路

示例结构：

    {
      "decision": "HUMAN_REVIEW",
      "risk_level": "high",
      "summary": "High-risk operation requires human approval.",
      "key_findings": [
        "Change affects critical domain payment/refund",
        "Automated system can not safely approve"
      ],
      "recommended_actions": [
        "Route to human reviewer",
        "Add approval gate",
        "Add rollback plan"
      ],
      "requires_human_review": true,
      "trace": [
        "[INIT] RouterAgent: ...",
        "[PLANNED] PlannerAgent: ...",
        "[RESEARCHED] CodeResearchAgent: ...",
        "[SOLUTION_DRAFTED] SolutionAgent: ...",
        "[TEST_PLANNED] TestAgent: ...",
        "[REVIEWED] CriticAgent: ..."
      ]
    }

---

## 9. 本地体验路径

当前体验方式：

    GitHub 项目源码 + 本地 Streamlit Web UI

操作访问渠道：

    1. clone 项目到本地
    2. 安装依赖
    3. 运行 streamlit run app.py
    4. 浏览器访问 http://localhost:8501
    5. 输入研发需求文本并查看审查结果

当前版本尚未接入公网或生产系统，因此不会产生云服务器费用。

---

## 10. 调用次数统计

每次通过 Web UI 点击“开始审查”，系统会在本地写入一条调用记录。

日志文件：

    logs/usage_log.jsonl

可通过以下方式查看调用次数：

    Get-Content logs\usage_log.jsonl | Measure-Object -Line

或直接在 Streamlit 侧边栏查看“本地累计调用次数”。

建议说明口径：

    当前处于本地部署和内部演示验证阶段，暂未接入生产系统。
    累计调用次数以本地 logs/usage_log.jsonl 统计为准。

---

## 11. 问题解决率验证方式

建议使用小规模样例集进行验证，例如 8 到 10 条典型研发需求，覆盖：

- 低风险文案变更
- 中风险权限校验
- 中风险接口字段变更
- 高风险支付退款
- 高风险数据库删除
- 高风险认证逻辑修改
- 模糊需求描述

可记录：

- 输入需求
- 预期风险等级
- Agent 输出风险等级
- 是否符合预期
- 是否给出建议
- 是否正确进入人工复核

示例说明口径：

    基于 10 条典型研发需求样例进行验证，其中 X 条能够给出符合预期的风险等级、处理建议或人工复核分流，样例集问题解决率为 X0%。

---

## 12. 如何修改风险规则

本项目的风险规则不写死在 Python 代码中，而是通过 YAML 配置文件维护。

规则文件位置：

    src/config/risk_rules.yaml

修改风险规则时，优先编辑该 YAML 文件，而不是修改 Agent 主流程代码。

例如，可以新增以下类型的规则：

- payment / refund 相关操作标记为 high
- permission / auth 相关操作标记为 medium 或 high
- database delete / data removal 操作标记为 high
- interface compatibility change 标记为 medium
- logging / UI text change 标记为 low

修改规则后，重新启动 Streamlit 页面即可生效：

    streamlit run app.py

当前规则库为样例规则集，用于本地验证和演示，不代表企业正式风险规则。正式落地时，建议由研发负责人、测试负责人、安全负责人或业务专家共同维护规则内容。

推荐维护方式：

1. 新增规则前，先明确风险类型和业务场景。
2. 将规则写入 src/config/risk_rules.yaml。
3. 使用典型样例重新测试 Agent 输出。
4. 确认风险等级、推荐动作和人工复核分流符合预期。
5. 再提交到 GitHub 或内部代码仓库。

这种设计保证了 Agent 工作流相对稳定，而企业风险策略可以持续演进。

---

## 13. 项目亮点

### 13.1 从单次问答升级为工作流 Agent

系统不是简单调用一次大模型或规则函数，而是通过多个 Agent 节点逐步完成审查流程。

---

### 13.2 风险规则配置化

风险策略通过 YAML 管理，避免写死在代码中，便于针对不同项目和业务场景扩展。

---

### 13.3 高风险人工兜底

高风险需求自动进入 HUMAN_REVIEW，体现 AI Agent 的边界意识和风险控制能力。

---

### 13.4 可解释 trace

系统输出完整执行链路，方便调试、复盘和向业务人员解释审查依据。

---

### 13.5 本地 UI 可体验

通过 Streamlit 提供浏览器交互入口，使项目从命令行 demo 升级为可体验的本地业务 Agent。

---

## 14. 当前限制

当前版本仍是研发辅助 Agent 原型，存在以下限制：

- 代码检索仍为 mock / 示例级实现
- 规则库为样例规则，并非正式企业风险规则
- 人工复核暂未接入真实审批系统
- 尚未接入真实项目仓库、AST 分析或 CI/CD
- 尚未接入 LLM 做复杂语义理解
- 尚未进行大规模用户验证

---

## 15. 后续扩展方向

- 接入真实代码仓库检索
- 接入企业知识库 / RAG
- 引入 LLM 进行语义风险识别
- 支持 clause-level / request-level 修改后重审
- 接入 CI/CD 测试流水线
- 接入真实审批系统
- 支持团队级使用统计和权限管理
- 增加 LangSmith 或其他 tracing 工具
- 构建标准化 eval pipeline

---

## 16. 汇报说明

本项目实现了一个面向研发需求评审场景的多 Agent 风险审查系统。

系统通过 LangGraph 管理工作流，将需求审查拆分为 Router、Planner、CodeResearch、Solution、Test 和 Critic 等多个 Agent 节点协同执行。风险规则通过 YAML 配置文件维护，避免硬编码，并支持后续按业务场景扩展。

当前系统已提供 Streamlit 本地 Web UI，用户可以在浏览器中输入研发需求，系统自动返回风险等级、处理建议、测试建议、代码证据、人工复核分流和执行链路。在高风险场景下，系统不会自动通过，而是进入人工复核流程，体现了 AI Agent 在企业研发场景中的风险边界意识。

该项目目前处于本地部署和内部演示验证阶段，可作为研发流程辅助、需求预审、风险识别和测试建议生成的 Agent 原型。
