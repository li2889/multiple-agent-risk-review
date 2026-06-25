from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from src.orchestrator import DevRiskReviewOrchestrator


LOG_PATH = Path("logs") / "usage_log.jsonl"


# =========================
# Utility Functions
# =========================

def to_serializable(obj: Any) -> Any:
    """
    Convert dataclass objects and nested structures into JSON-serializable data.
    """
    if is_dataclass(obj):
        return asdict(obj)

    if isinstance(obj, dict):
        return {key: to_serializable(value) for key, value in obj.items()}

    if isinstance(obj, list):
        return [to_serializable(item) for item in obj]

    return obj


def run_agent(user_request: str) -> dict:
    """
    Run the Dev Risk Review Agent and return final_output.
    """
    orchestrator = DevRiskReviewOrchestrator()
    state = orchestrator.run(user_request)

    if hasattr(state, "final_output"):
        return to_serializable(state.final_output)

    return to_serializable(state)


def normalize_result(result: dict) -> dict:
    """
    Normalize backend output for UI rendering.

    Current backend final_output mainly uses:
    - decision
    - risk_level
    - summary
    - key_findings
    - recommended_actions
    - requires_human_review
    - trace

    This function maps them into UI-friendly fields.
    """
    decision = result.get("decision", "unknown")
    risk_level = result.get("risk_level", "unknown")
    requires_human_review = result.get("requires_human_review", False)

    if requires_human_review:
        status = "pending_human_review"
        decision = "HUMAN_REVIEW"
    elif str(decision).upper() == "APPROVED":
        status = "done"
    elif str(decision).upper() == "REJECTED":
        status = "rejected"
    else:
        status = result.get("status", "unknown")

    return {
        "status": status,
        "decision": decision,
        "risk_level": risk_level,
        "requires_human_review": requires_human_review,
    }


def get_usage_count() -> int:
    """
    Count local UI invocations from JSONL usage log.
    """
    if not LOG_PATH.exists():
        return 0

    with LOG_PATH.open("r", encoding="utf-8") as f:
        return sum(1 for _ in f)


def log_usage(user_request: str, result: dict) -> None:
    """
    Record each UI invocation into a local JSONL file.

    The raw request text is NOT stored.
    Only metadata is stored for local testing / demo statistics.
    """
    LOG_PATH.parent.mkdir(exist_ok=True)

    normalized = normalize_result(result)

    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "input_length": len(user_request),
        "status": normalized["status"],
        "decision": normalized["decision"],
        "risk_level": normalized["risk_level"],
        "requires_human_review": normalized["requires_human_review"],
    }

    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# =========================
# UI Rendering Functions
# =========================

def render_status(result: dict) -> None:
    normalized = normalize_result(result)

    status = normalized["status"]
    risk_level = normalized["risk_level"]

    if status == "done":
        if risk_level == "low":
            st.success("审查完成：低风险，可自动通过。")
        elif risk_level == "medium":
            st.warning("审查完成：中风险，建议人工确认后执行。")
        else:
            st.success("审查完成。")

    elif status == "pending_human_review":
        st.error("该需求被识别为高风险，需要人工复核后才能进入执行阶段。")

        summary = result.get("summary", "")
        if summary:
            st.markdown("### 复核依据")
            st.write(summary)

        key_findings = result.get("key_findings", [])
        if key_findings:
            for item in key_findings:
                st.write(f"- {item}")

    elif status == "rejected":
        st.error("审查完成：该需求被拒绝。")

    elif status == "failed":
        st.error("审查失败，请检查输入内容或规则配置。")

    else:
        st.info(f"当前状态：{status}")


def render_metrics(result: dict) -> None:
    normalized = normalize_result(result)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("最终状态", normalized["status"])

    with col2:
        st.metric("风险等级", normalized["risk_level"])

    with col3:
        st.metric("审查结论", normalized["decision"])


def render_recommended_actions(result: dict) -> None:
    st.subheader("处理方案 / Recommended Actions")

    recommended_actions = result.get("recommended_actions", [])
    key_findings = result.get("key_findings", [])

    solution = result.get("solution", {})
    patch_plan = solution.get("patch_plan", []) if isinstance(solution, dict) else []

    if patch_plan:
        st.markdown("### Patch Plan")
        for idx, item in enumerate(patch_plan, start=1):
            if isinstance(item, dict):
                file_name = item.get("file", "unknown")
                change = item.get("change", "")
                st.markdown(f"**{idx}. 文件：** `{file_name}`")
                st.markdown(f"**建议修改：** {change}")
                st.divider()
            else:
                st.write(f"{idx}. {item}")

    elif recommended_actions:
        st.markdown("### 推荐动作")
        for idx, item in enumerate(recommended_actions, start=1):
            st.write(f"{idx}. {item}")

    else:
        st.info("当前没有生成处理建议。")

    if key_findings:
        st.markdown("### 关键发现")
        for item in key_findings:
            st.write(f"- {item}")

    rollback_plan = solution.get("rollback_plan") if isinstance(solution, dict) else None
    if rollback_plan:
        st.markdown("### 回滚方案")
        st.write(rollback_plan)

    risk_analysis = solution.get("risk_analysis", []) if isinstance(solution, dict) else []
    if risk_analysis:
        st.markdown("### 风险分析")
        for item in risk_analysis:
            st.warning(item)


def render_test_suggestions(result: dict) -> None:
    st.subheader("测试建议 / Test Suggestions")

    test_data = result.get("test_plan", {})
    trace = result.get("trace", [])

    if isinstance(test_data, dict) and test_data:
        test_plan = test_data.get("test_plan", test_data)

        unit_tests = test_plan.get("unit_tests", [])
        integration_tests = test_plan.get("integration_tests", [])
        regression_checks = test_plan.get("regression_checks", [])

        if unit_tests:
            st.markdown("### 单元测试")
            for item in unit_tests:
                st.write(f"- {item}")

        if integration_tests:
            st.markdown("### 集成测试")
            for item in integration_tests:
                st.write(f"- {item}")

        if regression_checks:
            st.markdown("### 回归检查")
            for item in regression_checks:
                st.write(f"- {item}")

        execution = test_data.get("test_execution")
        if execution:
            st.markdown("### Mock 测试执行结果")
            st.json(execution)

    else:
        generated_test = any("TestAgent" in item for item in trace)

        if generated_test:
            st.success("TestAgent 已生成测试计划。")

            risk_level = result.get("risk_level", "unknown")

            st.markdown("### 建议检查")
            st.write("- 核心流程是否仍可正常执行")
            st.write("- 本次变更涉及的边界条件是否覆盖")
            st.write("- 相关接口或模块是否需要回归测试")
            st.write("- 是否需要补充异常场景测试")

            if risk_level == "high":
                st.write("- 高风险需求需补充人工审核用例")
                st.write("- 涉及资金、权限、数据删除等操作时，应增加回滚验证")
        else:
            st.info("当前没有检测到测试计划生成记录。")


def render_code_evidence(result: dict) -> None:
    st.subheader("代码证据 / Code Evidence")

    research = result.get("research", {})
    trace = result.get("trace", [])
    key_findings = result.get("key_findings", [])

    files = research.get("files", []) if isinstance(research, dict) else []
    evidence = research.get("evidence", []) if isinstance(research, dict) else []

    if files:
        st.markdown("### 相关文件")
        for file in files:
            st.write(f"- `{file}`")

    if evidence:
        st.markdown("### 证据片段")
        for item in evidence:
            if isinstance(item, dict):
                st.markdown(f"**来源：** `{item.get('source', '')}`")
                st.markdown(f"**片段：** {item.get('quote', '')}")
                st.markdown(f"**相关性：** {item.get('relevance', '')}")
                st.divider()
            else:
                st.write(f"- {item}")

    if not files and not evidence:
        if key_findings:
            st.markdown("### 关键发现")
            for item in key_findings:
                st.write(f"- {item}")

        research_trace = [item for item in trace if "CodeResearchAgent" in item]

        if research_trace:
            st.markdown("### 代码检索链路")
            for item in research_trace:
                st.write(f"- {item}")
        else:
            st.info("当前没有代码检索记录。")


def render_human_review(result: dict) -> None:
    st.subheader("人工复核 / Human Review")

    normalized = normalize_result(result)
    status = normalized["status"]

    if status != "pending_human_review":
        st.success("当前需求无需人工复核。")
        return

    st.warning("该需求需要人工复核。系统建议在人工确认前不要直接进入执行阶段。")

    summary = result.get("summary", "")
    if summary:
        st.markdown("### 复核摘要")
        st.write(summary)

    key_findings = result.get("key_findings", [])
    if key_findings:
        st.markdown("### 复核原因")
        for item in key_findings:
            st.write(f"- {item}")

    st.divider()

    human_action = st.radio(
        "请选择人工复核动作",
        [
            "暂不处理",
            "人工通过",
            "人工驳回",
            "要求修改后重审",
        ],
    )

    if human_action == "人工通过":
        st.success("人工复核结果：APPROVED_BY_HUMAN")
        st.write("说明：人工确认该需求可进入后续执行阶段。")

    elif human_action == "人工驳回":
        st.error("人工复核结果：REJECTED_BY_HUMAN")
        st.write("说明：人工判断该需求风险不可接受，流程终止。")

    elif human_action == "要求修改后重审":
        st.info("人工复核结果：NEEDS_REVISION")
        st.write("说明：建议修改需求描述、补充风险控制方案或增加测试要求后重新提交。")

        revised_text = st.text_area(
            "可在此输入修订后的需求文本，然后复制到上方重新审查",
            height=120,
            placeholder="例如：修改 payment refund 流程，但必须增加审批开关、审计日志和失败回滚机制。",
        )

        if revised_text.strip():
            st.success("已填写修订文本。请复制到上方输入框重新点击“开始审查”。")

    else:
        st.info("等待人工复核决定。")


def render_trace(result: dict) -> None:
    st.subheader("Agent 执行链路 / Trace")

    trace = result.get("trace", [])

    if trace:
        for item in trace:
            st.write(f"- {item}")
    else:
        st.info("当前没有 trace 信息。")


def render_full_output(result: dict) -> None:
    st.subheader("完整结构化输出")
    st.json(result)


# =========================
# Main App
# =========================

def main() -> None:
    st.set_page_config(
        page_title="研发需求风险审查 AI Agent",
        page_icon="🤖",
        layout="wide",
    )

    st.title("研发需求风险审查 AI Agent")
    st.caption(
        "基于多 Agent 协同流程，对研发需求进行风险识别、方案生成、测试建议和人工审核分流。"
    )

    with st.sidebar:
        st.header("示例输入")

        examples = {
            "自定义输入": "",
            "中风险：权限校验变更": "给订单服务增加取消订单前的权限校验，并补充测试用例",
            "高风险：支付退款流程": "修改 payment refund 流程并自动执行退款",
            "低风险：页面文案优化": "优化订单页面的按钮文案展示",
            "高风险：数据库删除操作": "删除数据库中的历史订单数据并同步更新接口",
        }

        selected_example = st.radio(
            "选择一个示例",
            list(examples.keys()),
        )

        st.divider()

        st.markdown("### 当前版本说明")
        st.markdown(
            """
            - 本地 Streamlit UI
            - 多 Agent 协同流程
            - 支持风险分级
            - 支持人工审核分流
            - 支持执行链路 trace
            - 支持本地调用次数统计
            """
        )

        st.metric("本地累计调用次数", get_usage_count())

    default_text = examples[selected_example]

    user_request = st.text_area(
        "请输入研发需求 / 代码变更请求",
        value=default_text,
        height=160,
        placeholder="例如：给订单服务增加取消订单前的权限校验，并补充测试用例",
    )

    submitted = st.button("开始审查", type="primary")

    if not submitted:
        st.info("请输入一条研发需求，然后点击“开始审查”。")
        return

    if not user_request.strip():
        st.warning("请输入有效的研发需求。")
        return

    cleaned_request = user_request.strip()

    with st.spinner("Agent 正在分析研发需求..."):
        result = run_agent(cleaned_request)
        log_usage(cleaned_request, result)

    render_status(result)

    st.divider()

    render_metrics(result)

    st.divider()

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "处理方案",
            "测试建议",
            "代码证据",
            "人工复核",
            "执行链路",
            "完整输出",
        ]
    )

    with tab1:
        render_recommended_actions(result)

    with tab2:
        render_test_suggestions(result)

    with tab3:
        render_code_evidence(result)

    with tab4:
        render_human_review(result)

    with tab5:
        render_trace(result)

    with tab6:
        render_full_output(result)


if __name__ == "__main__":
    main()