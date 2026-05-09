from __future__ import annotations

from typing import List

from .contracts import AgentResult, Evidence, WorkflowState
from .tools import Tools, load_risk_rules, max_risk


class RouterAgent:
    name = "RouterAgent"

    def run(self, state) -> AgentResult:
        text = state.user_request.lower()
        domain = state.domain.lower()
        priority = state.priority.lower()

        config = load_risk_rules()

        risk = "low"
        matched_rules = []
        reasons = []

        # 1. match domain / keyword rules
        for rule in config.get("rules", []):
            rule_type = rule.get("type")
            value = str(rule.get("value", "")).lower()
            rule_risk = str(rule.get("risk", "low")).lower()
            reason = rule.get("reason", "")

            matched = False

            if rule_type == "domain" and domain == value:
                matched = True
            elif rule_type == "keyword" and value in text:
                matched = True

            if matched:
                risk = max_risk(risk, rule_risk)
                matched_rules.append(rule.get("name", "unknown_rule"))
                if reason:
                    reasons.append(reason)

        # 2. apply priority escalation rules
        for pr in config.get("priority_rules", []):
            if priority == str(pr.get("priority", "")).lower():
                raised_to = str(pr.get("raise_to", risk)).lower()
                old_risk = risk
                risk = max_risk(risk, raised_to)

                if risk != old_risk and pr.get("reason"):
                    reasons.append(pr["reason"])

        needs_human_approval = risk == "high"
        task_type = "code_change"

        summary = (
            f"task_type={task_type}, risk={risk}, "
            f"domain={domain}, priority={priority}, "
            f"matched_rules={matched_rules}"
        )

        return AgentResult(
            agent_name=self.name,
            status="ok",
            summary=summary,
            data={
                "task_type": task_type,
                "risk_level": risk,
                "needs_human_approval": needs_human_approval,
                "matched_rules": matched_rules,
                "risk_reasons": reasons,
            },
            next_action="plan",
        )


class PlannerAgent:
    name = "PlannerAgent"

    def run(self, state: WorkflowState) -> AgentResult:
        request = state.user_request.lower()
        steps = [
            "locate related modules",
            "inspect current implementation",
            "draft minimal change plan",
        ]
        required_tools = ["code_search", "read_file"]

        if any(k in request for k in ["权限", "permission", "auth"]):
            steps.append("inspect authorization flow")
            steps.append("identify edge cases for access control")

        if any(k in request for k in ["测试", "test", "用例"]):
            steps.append("generate test plan")
            required_tools.append("run_tests")

        acceptance_criteria = [
            "solution must be grounded in evidence",
            "output must specify changed files and risks",
            "high-risk domains require human approval",
        ]

        return AgentResult(
            agent_name=self.name,
            status="ok",
            summary=f"Generated plan for risk={state.risk_level}",
            data={
                "steps": steps,
                "required_tools": required_tools,
                "acceptance_criteria": acceptance_criteria,
            },
            next_action="research",
        )


class CodeResearchAgent:
    name = "CodeResearchAgent"

    def run(self, state: WorkflowState) -> AgentResult:
        results = Tools.code_search(state.user_request)
        files = []
        evidence = []

        for item in results:
            files.append(item["file"])
            content = Tools.read_file(item["file"])
            evidence.append(
                Evidence(
                    source=item["file"],
                    quote=content,
                    relevance="Relevant to requested code change.",
                )
            )

        if not files:
            return AgentResult(
                agent_name=self.name,
                status="retry",
                summary="No relevant files found",
                next_action="plan",
            )

        return AgentResult(
            agent_name=self.name,
            status="ok",
            summary=f"Found {len(files)} relevant files",
            evidence=evidence,
            data={"files": files},
            next_action="solution",
        )


class SolutionAgent:
    name = "SolutionAgent"

    def run(self, state: WorkflowState) -> AgentResult:
        files = state.research.get("files", [])
        if not files:
            return AgentResult(
                agent_name=self.name,
                status="retry",
                summary="Cannot draft solution without evidence",
                next_action="research",
            )

        patch_plan = []
        req = state.user_request.lower()

        if any(k in req for k in ["权限", "permission", "auth"]):
            patch_plan.append(
                {
                    "file": "services/order/service.py",
                    "change": "add permission check before business action",
                }
            )
            patch_plan.append(
                {
                    "file": "tests/test_order_cancel.py",
                    "change": "add authorized and unauthorized test cases",
                }
            )
        else:
            patch_plan.append(
                {
                    "file": files[0],
                    "change": "apply requested low-risk change with minimal scope",
                }
            )

        risk_analysis = []
        if state.risk_level == "high":
            risk_analysis.append("change affects high-impact domain and must be human-reviewed")
        if state.risk_level == "medium":
            risk_analysis.append("permission logic may alter existing user flows")

        return AgentResult(
            agent_name=self.name,
            status="ok",
            summary=f"Drafted {len(patch_plan)} patch items",
            data={
                "patch_plan": patch_plan,
                "rollback_plan": "revert changed files and rerun tests",
                "risk_analysis": risk_analysis,
            },
            risk_flags=["human_review_required"] if state.needs_human_approval else [],
            next_action="test",
        )


class TestAgent:
    name = "TestAgent"

    def run(self, state: WorkflowState) -> AgentResult:
        req = state.user_request.lower()
        unit_tests = ["existing valid flow still succeeds"]

        if any(k in req for k in ["权限", "permission", "auth"]):
            unit_tests.extend(
                [
                    "authorized user can execute action",
                    "unauthorized user is rejected",
                ]
            )

        test_plan = {
            "unit_tests": unit_tests,
            "integration_tests": ["API behavior matches expected status codes"],
            "regression_checks": ["unchanged scenarios remain valid"],
        }
        execution = Tools.run_tests(test_plan)

        return AgentResult(
            agent_name=self.name,
            status="ok",
            summary="Generated test plan",
            data={"test_plan": test_plan, "test_execution": execution},
            risk_flags=["test_gap"] if not execution["passed"] else [],
            next_action="critic",
        )


class CriticAgent:
    name = "CriticAgent"

    def run(self, state: WorkflowState) -> AgentResult:
        issues = []

        if not state.research.get("files"):
            issues.append("missing evidence")
        if not state.solution.get("patch_plan"):
            issues.append("missing patch plan")
        if not state.test_plan.get("test_plan"):
            issues.append("missing test plan")

        if state.needs_human_approval:
            issues.append("high-risk change requires human approval")

        if issues:
            next_action = "human_review" if state.needs_human_approval else "research"
            return AgentResult(
                agent_name=self.name,
                status="escalate" if next_action == "human_review" else "retry",
                summary="Review found issues or escalation condition",
                data={"issues": issues},
                risk_flags=issues,
                next_action=next_action,
            )

        return AgentResult(
            agent_name=self.name,
            status="ok",
            summary="Solution passed review",
            data={"decision": "approved"},
            next_action="finalize",
        )
