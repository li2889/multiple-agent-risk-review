from __future__ import annotations

import json
import sys

from src.orchestrator import DevRiskReviewOrchestrator


def main() -> None:
    if len(sys.argv) > 1:
        request = " ".join(sys.argv[1:])
    else:
        request = "给订单服务增加取消订单前的权限校验，并补充测试用例"

    orchestrator = DevRiskReviewOrchestrator()
    state = orchestrator.run(request)

    print("=== TRACE ===")
    for item in state.trace:
        print(item)

    print("\n=== FINAL OUTPUT ===")
    print(json.dumps(state.final_output, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()