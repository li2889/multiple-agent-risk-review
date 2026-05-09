# 多 Agent 研发需求风险审查系统（LangGraph + Policy Engine）

这是一个基于多 Agent 架构的研发需求风险审查系统原型，具备以下能力：

- 多 Agent 协同决策
- LangGraph 工作流编排
- JSON 结构化输入
- Human-in-the-loop（人工审批 + 恢复执行）
- YAML 风险规则库（Policy Engine）

---

## 🎯 项目目标

输入一个研发需求（支持 JSON）：

    {
      "task": "modify payment refund flow",
      "priority": "high",
      "requester": "pm_zhang",
      "domain": "payment"
    }

系统将自动完成：

- 风险识别（low / medium / high）
- 代码影响分析
- 修改方案生成
- 测试方案生成
- 自动审查
- 高风险升级人工审批

---

## 🧠 系统架构

核心 Agent：

- RouterAgent（风险识别 + 规则引擎）
- PlannerAgent（任务拆解）
- CodeResearchAgent（代码检索）
- SolutionAgent（方案生成）
- TestAgent（测试生成）
- CriticAgent（质量审查 + 决策）

---

## 🔄 工作流（LangGraph）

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
    ├── DONE（自动通过）
    └── HUMAN_REVIEW
            ↓
        HUMAN_INPUT（人工审批）
            ↓
        DONE / REJECTED

---

## 🔥 核心能力

### 1️⃣ 多 Agent 协同

不同 Agent 负责不同阶段：

- 路由（Router）
- 规划（Planner）
- 分析（Research）
- 生成（Solution / Test）
- 审查（Critic）

---

### 2️⃣ LangGraph 工作流

- 使用 StateGraph 定义流程
- 显式节点与边
- 支持条件跳转
- 支持状态恢复（checkpointer）

---

### 3️⃣ JSON 输入（结构化请求）

支持输入：

    {
      "task": "...",
      "priority": "high",
      "requester": "...",
      "domain": "payment"
    }

优势：

- 更贴近真实 API / 工单系统
- 支持上下文决策
- 易扩展

---

### 4️⃣ Human-in-the-loop（关键能力🔥）

系统在高风险时：

    → 暂停执行
    → 等待人工输入
    → 再恢复执行

实现机制：

- LangGraph + checkpointer
- thread_id 标识会话
- 二次 invoke 恢复执行

---

### 5️⃣ YAML 风险规则库（Policy Engine🔥）

系统不再使用硬编码规则，而是通过 YAML 配置风险策略：

示例：

    rules:
      - type: domain
        value: payment
        risk: high

      - type: keyword
        value: refund
        risk: high

      - type: keyword
        value: permission
        risk: medium

    priority_rules:
      - priority: high
        raise_to: high

---

## 🧠 风险判断机制

RouterAgent 基于以下信息综合判断风险：

- 业务域（domain）
- 文本关键词（task）
- 优先级（priority）
- YAML 规则匹配

最终风险：

    risk = max(rule_risk, priority_risk)

---

## 📊 输出结果

系统输出：

- decision（APPROVED / REJECTED）
- risk_level
- request_context
- rule_matches（命中规则）
- risk_reasons（风险原因）
- recommended_actions
- trace（完整执行链路）

---

## 🚀 本地运行

### 1. 创建虚拟环境

    python -m venv .venv

激活：

    .venv\Scripts\Activate.ps1

---

### 2. 安装依赖

    pip install -r requirements.txt

---

### 3. 运行（普通模式）

    python run_langgraph_demo.py "add permission check"

---

### 4. 运行（JSON 输入）

    python run_langgraph_demo.py '{"task":"modify payment refund flow","priority":"high","domain":"payment"}'

---

### 5. Human-in-the-loop

系统提示：

    === HUMAN REVIEW REQUIRED ===
    Approve? (yes/no):

输入：

    yes → 继续执行
    no  → 拒绝请求

---

## 🧠 设计亮点（面试重点🔥）

1. 多 Agent 架构拆解复杂任务  
2. 使用 LangGraph 管理状态机工作流  
3. 引入结构化输入（JSON payload）  
4. 实现 human-in-the-loop（暂停 + 恢复）  
5. 使用 YAML 实现可配置风险规则库  
6. 输出可解释（rule_matches + risk_reasons）  

---

## 📈 后续扩展方向

- 接入 LLM 做语义风险判断
- 构建 eval pipeline（CI/CD）
- 接入真实代码搜索（RAG / AST）
- 引入 LangSmith tracing
- 提供 API / Web UI

---

## 🧾 汇报说明（可直接使用）

本项目实现了一个基于多 Agent 架构的研发需求风险审查系统。

系统通过 LangGraph 管理工作流，将需求处理拆分为多个 Agent 协同执行。同时引入 YAML 风险规则库，将风险判断从代码中解耦，实现策略配置化。

在高风险场景下，系统通过 human-in-the-loop 机制暂停执行，等待人工审批后再恢复执行，从而实现自动化与人工决策的结合。

该系统具备良好的扩展性，可进一步接入 LLM、代码检索和评测体系，演进为完整的研发辅助平台。