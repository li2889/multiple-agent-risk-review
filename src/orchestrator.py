from __future__ import annotations

from .agents import (
    CodeResearchAgent,
    CriticAgent,
    PlannerAgent,
    RouterAgent,
    SolutionAgent,
    TestAgent,
)
from .contracts import WorkflowState


class DevRiskReviewOrchestrator:
    def __init__(self) -> None:
        self.router = RouterAgent()
        self.planner = PlannerAgent()
        self.researcher = CodeResearchAgent()
        self.solution_agent = SolutionAgent()
        self.test_agent = TestAgent()
        self.critic = CriticAgent()

    def log(self, state: WorkflowState, agent_name: str, message: str) -> None:
        state.trace.append(f"[{state.current_state}] {agent_name}: {message}")

    def run(self, user_request: str) -> WorkflowState:
        state = WorkflowState(user_request=user_request)

        while state.step_count < state.max_steps:
            state.step_count += 1

            if state.current_state == "INIT":
                result = self.router.run(state)
                self.log(state, result.agent_name, result.summary)
                state.task_type = result.data["task_type"]
                state.risk_level = result.data["risk_level"]
                state.needs_human_approval = result.data["needs_human_approval"]
                state.current_state = "PLANNED"

            elif state.current_state == "PLANNED":
                result = self.planner.run(state)
                self.log(state, result.agent_name, result.summary)
                state.plan = result.data
                state.current_state = "RESEARCHED"

            elif state.current_state == "RESEARCHED":
                result = self.researcher.run(state)
                self.log(state, result.agent_name, result.summary)
                if result.status == "retry":
                    state.final_output = {
                        "status": "failed",
                        "reason": "no relevant code found",
                        "trace": state.trace,
                    }
                    break
                state.research = result.data
                state.research["evidence"] = result.evidence
                state.current_state = "SOLUTION_DRAFTED"

            elif state.current_state == "SOLUTION_DRAFTED":
                result = self.solution_agent.run(state)
                self.log(state, result.agent_name, result.summary)
                if result.status == "retry":
                    state.current_state = "RESEARCHED"
                    continue
                state.solution = result.data
                state.current_state = "TEST_PLANNED"

            elif state.current_state == "TEST_PLANNED":
                result = self.test_agent.run(state)
                self.log(state, result.agent_name, result.summary)
                state.test_plan = result.data
                state.current_state = "REVIEWED"

            elif state.current_state == "REVIEWED":
                result = self.critic.run(state)
                self.log(state, result.agent_name, result.summary)

                if result.next_action == "research":
                    state.review = result.data
                    state.trace.append("[REVIEWED] System: critic requested another research round")
                    state.current_state = "RESEARCHED"

                elif result.next_action == "human_review":
                    state.review = result.data
                    state.trace.append("[REVIEWED] System: escalated to human review")
                    state.current_state = "HUMAN_REVIEW"

                elif result.next_action == "finalize":
                    state.review = result.data
                    state.trace.append("[REVIEWED] System: review passed, finalizing")
                    state.current_state = "DONE"
                else:
                    state.final_output = {
                        "status": "failed",
                        "reason": "unexpected critic action",
                        "trace": state.trace,
                    }
                    break

            
            elif state.current_state == "HUMAN_REVIEW":
                state.trace.append("[HUMAN_REVIEW] System: waiting for human approval")

                state.final_output = {
                    "decision": "REJECTED",
                    "risk_level": state.risk_level,
                    "summary": "High-risk operation requires human approval.",
                    "key_findings": [
                        "Change affects critical domain (payment/refund)",
                        "Automated system cannot safely approve"
                    ],
                    "recommended_actions": [
                        "Request manual review",
                        "Add approval workflow"
                    ],
                    "requires_human_review": True,
                    "trace": state.trace
                }
                break

            elif state.current_state == "DONE":
                state.trace.append("[DONE] System: workflow completed successfully")

                state.final_output = {
                    "decision": "APPROVED",
                    "risk_level": state.risk_level,
                    "summary": "Solution passed automated review with sufficient evidence.",
                    "key_findings": [
                        "Relevant code paths identified",
                        "Solution grounded in existing implementation"
                    ],
                    "recommended_actions": [
                        "Apply patch plan",
                        "Run generated tests"
                    ],
                    "requires_human_review": False,
                    "trace": state.trace
                }
                break

        if state.step_count >= state.max_steps and not state.final_output:
            state.final_output = {
                "status": "failed",
                "reason": "max steps exceeded",
                "trace": state.trace,
            }

        return state
