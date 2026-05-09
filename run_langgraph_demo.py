from __future__ import annotations

import json
import sys

from src.contracts import WorkflowState
from src.langgraph_workflow import DevRiskReviewLangGraph

THREAD_ID = "demo-thread"


def parse_input() -> dict:
    if len(sys.argv) > 1:
        raw = " ".join(sys.argv[1:])
        try:
            payload = json.loads(raw)
            if isinstance(payload, dict):
                return payload
        except json.JSONDecodeError:
            pass

        return {
            "task": raw,
            "priority": "normal",
            "requester": "cli_user",
            "domain": "general",
        }

    return {
        "task": "给订单服务增加取消订单前的权限校验，并补充测试用例",
        "priority": "normal",
        "requester": "cli_user",
        "domain": "order",
    }


def main() -> None:
    payload = parse_input()

    workflow = DevRiskReviewLangGraph()
    state = workflow.run(payload)

    # human-in-the-loop
    if state.review.get("awaiting_human"):
        print("\n=== HUMAN REVIEW REQUIRED ===")
        decision = input("Approve? (yes/no): ").strip().lower()

        state.review["human_decision"] = "approve" if decision == "yes" else "reject"

        resumed = workflow.graph.invoke(
            state,
            config={"configurable": {"thread_id": THREAD_ID}},
        )
        state = WorkflowState(**resumed)

    print("\n=== INPUT PAYLOAD ===")
    print(json.dumps(payload, ensure_ascii=False, indent=2))

    print("\n=== TRACE ===")
    for item in state.trace:
        print(item)

    print("\n=== FINAL OUTPUT ===")
    print(json.dumps(state.final_output, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()