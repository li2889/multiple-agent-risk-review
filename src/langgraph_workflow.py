from __future__ import annotations
from typing import Literal
from langgraph.graph import END, START, StateGraph
from .agents import (
    CodeResearchAgent,
    CriticAgent,
    PlannerAgent,
    RouterAgent,
    SolutionAgent,
    TestAgent,
)
from .contracts import WorkflowState
from langgraph.checkpoint.memory import MemorySaver


class DevRiskReviewLangGraph:
    def __init__(self) -> None:
        self.router = RouterAgent()
        self.planner = PlannerAgent()
        self.researcher = CodeResearchAgent()
        self.solution_agent = SolutionAgent()
        self.test_agent = TestAgent()
        self.critic = CriticAgent()

        self.graph = self._build_graph()

    def log(self, state: WorkflowState, agent_name: str, message: str) -> None:
        state.trace.append(f"[{state.current_state}] {agent_name}: {message}")

    # -------------------------
    # Node functions
    # -------------------------

    def route_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "INIT"
        result = self.router.run(state)
        self.log(state, result.agent_name, result.summary)

        state.task_type = result.data["task_type"]
        state.risk_level = result.data["risk_level"]
        state.needs_human_approval = result.data["needs_human_approval"]
        state.review["matched_rules"] = result.data.get("matched_rules", [])
        state.review["risk_reasons"] = result.data.get("risk_reasons", [])
        return state

    def plan_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "PLANNED"
        result = self.planner.run(state)
        self.log(state, result.agent_name, result.summary)

        state.plan = result.data
        return state

    def research_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "RESEARCHED"
        result = self.researcher.run(state)
        self.log(state, result.agent_name, result.summary)

        if result.status == "retry":
            state.final_output = {
                "decision": "FAILED",
                "risk_level": state.risk_level,
                "summary": "No relevant code found for the requested change.",
                "key_findings": ["Research step failed to find supporting evidence."],
                "recommended_actions": ["Refine the request or expand the search scope."],
                "requires_human_review": True,
                "trace": state.trace,
            }
            state.review = {"next_action": "failed"}
            return state

        state.research = result.data
        state.research["evidence"] = result.evidence
        return state

    def solution_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "SOLUTION_DRAFTED"
        result = self.solution_agent.run(state)
        self.log(state, result.agent_name, result.summary)

        if result.status == "retry":
            state.review = {"next_action": "research"}
            return state

        state.solution = result.data
        return state

    def test_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "TEST_PLANNED"
        result = self.test_agent.run(state)
        self.log(state, result.agent_name, result.summary)

        state.test_plan = result.data
        return state

    def critic_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "REVIEWED"
        result = self.critic.run(state)
        self.log(state, result.agent_name, result.summary)

        state.review = result.data
        state.review["next_action"] = result.next_action
        return state

    def done_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "DONE"
        self.log(state, "System", "workflow completed successfully")

        state.final_output = {
            "decision": "APPROVED",
            "risk_level": state.risk_level,
            "summary": "Solution passed automated review with sufficient evidence.",
            "key_findings": [
                "Relevant code paths identified",
                "Solution grounded in existing implementation",
            ],
            "recommended_actions": [
                "Apply patch plan",
                "Run generated tests",
            ],
            "requires_human_review": False,
            "trace": state.trace,
            "rule_matches": state.review.get("matched_rules", []),
            "risk_reasons": state.review.get("risk_reasons", []),
        }
        return state

    def human_review_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "HUMAN_REVIEW"
        self.log(state, "System", "waiting for human approval")

        # 标记需要人工输入
        state.review["awaiting_human"] = True

        state.final_output = {
            "decision": "REJECTED",
            "risk_level": state.risk_level,
            "summary": "High-risk operation requires human approval.",
            "key_findings": [
                "Change affects critical domain (payment/refund)",
                "Automated system cannot safely approve",
            ],
            "recommended_actions": [
                "Request manual review",
                "Add approval workflow",
            ],
            "requires_human_review": True,
            "trace": state.trace,
            "rule_matches": state.review.get("matched_rules", []),
            "risk_reasons": state.review.get("risk_reasons", []),
        }
        return state

    def human_input_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "HUMAN_INPUT"

        decision = state.review.get("human_decision", "reject")

        if decision == "approve":
            self.log(state, "Human", "approved the request")
            return self.done_node(state)
        else:
            self.log(state, "Human", "rejected the request")
            return self.human_review_finalize(state)

    def human_review_finalize(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "REJECTED"

        state.final_output = {
            "decision": "REJECTED",
            "risk_level": state.risk_level,
            "summary": "Rejected after human review.",
            "requires_human_review": True,
            "trace": state.trace,
        }
        return state

    # -------------------------
    # Routing logic
    # -------------------------

    def after_research(self, state: WorkflowState) -> Literal["solution", "__end__"]:
        if state.final_output:
            return "__end__"
        return "solution"

    def after_solution(self, state: WorkflowState) -> Literal["research", "test"]:
        next_action = state.review.get("next_action")
        if next_action == "research":
            return "research"
        return "test"

    def after_critic(
        self, state: WorkflowState
    ) -> Literal["research", "human_review", "done", "__end__"]:
        next_action = state.review.get("next_action")

        if next_action == "research":
            self.log(state, "System", "critic requested another research round")
            return "research"

        if next_action == "human_review":
            self.log(state, "System", "escalated to human review")
            return "human_review"

        if next_action == "finalize":
            self.log(state, "System", "review passed, finalizing")
            return "done"

        return "__end__"

    # -------------------------
    # Graph builder
    # -------------------------

    def _build_graph(self):
        builder = StateGraph(WorkflowState)

        builder.add_node("route", self.route_node)
        builder.add_node("plan", self.plan_node)
        builder.add_node("research", self.research_node)
        builder.add_node("solution", self.solution_node)
        builder.add_node("test", self.test_node)
        builder.add_node("critic", self.critic_node)
        builder.add_node("done", self.done_node)
        builder.add_node("human_review", self.human_review_node)
        builder.add_node("human_input", self.human_input_node)

        builder.add_edge(START, "route")
        builder.add_edge("route", "plan")
        builder.add_edge("plan", "research")
        builder.add_edge("human_review", "human_input")
        builder.add_edge("human_input", END)

        builder.add_conditional_edges(
            "research",
            self.after_research,
            {
                "solution": "solution",
                "__end__": END,
            },
        )

        builder.add_conditional_edges(
            "solution",
            self.after_solution,
            {
                "research": "research",
                "test": "test",
            },
        )

        builder.add_edge("test", "critic")

        builder.add_conditional_edges(
            "critic",
            self.after_critic,
            {
                "research": "research",
                "human_review": "human_review",
                "done": "done",
                "__end__": END,
            },
        )

        builder.add_edge("done", END)
        builder.add_edge("human_review", END)

        checkpointer = MemorySaver()
        return builder.compile(checkpointer=checkpointer)

    def run(self, request_input) -> WorkflowState:
        if isinstance(request_input, dict):
            task = request_input.get("task", "")
            initial_state = WorkflowState(
                user_request=task,
                request_payload=request_input,
                priority=request_input.get("priority", "normal"),
                requester=request_input.get("requester", "unknown"),
                domain=request_input.get("domain", "general"),
            )
        else:
            initial_state = WorkflowState(user_request=str(request_input))

        initial_state.step_count = 0

        result = self.graph.invoke(
            initial_state,
            config={"configurable": {"thread_id": "demo-thread"}}
        )
        state = WorkflowState(**result)
        return state