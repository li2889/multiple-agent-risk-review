from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import yaml

def load_risk_rules() -> Dict[str, Any]:
    """
    Load risk rules from YAML config.
    """
    rule_path = Path(__file__).parent / "risk_rules.yaml"

    if not rule_path.exists():
        raise FileNotFoundError(f"Risk rule file not found: {rule_path}")

    with rule_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError("risk_rules.yaml must contain a dictionary at top level")

    data.setdefault("rules", [])
    data.setdefault("priority_rules", [])
    return data


def risk_rank(level: str) -> int:
    order = {
        "low": 1,
        "medium": 2,
        "high": 3,
    }
    return order.get(level, 0)


def max_risk(a: str, b: str) -> str:
    return a if risk_rank(a) >= risk_rank(b) else b

class Tools:
    """Mock tools for local demo.

    In a real company project, these tools would connect to:
    - code search / Sourcegraph / ripgrep
    - repository file reader
    - CI test runner / sandbox
    """

    @staticmethod
    def code_search(query: str) -> List[Dict[str, str]]:
        db = [
            {
                "file": "services/order/service.py",
                "snippet": "def cancel_order(order_id, user): ...",
            },
            {
                "file": "auth/permission.py",
                "snippet": "def has_permission(user, action): ...",
            },
            {
                "file": "tests/test_order_cancel.py",
                "snippet": "def test_cancel_order_success(): ...",
            },
            {
                "file": "billing/payment_service.py",
                "snippet": "def refund_payment(payment_id): ...",
            },
        ]
        q = query.lower()

        # Simple local-demo mapping so that Chinese requests can still retrieve files.
        if any(k in q for k in ["订单", "cancel", "order"]):
            return [db[0], db[1], db[2]]
        if any(k in q for k in ["权限", "permission", "auth"]):
            return [db[1], db[0], db[2]]
        if any(k in q for k in ["支付", "refund", "payment", "billing"]):
            return [db[3]]

        tokens = q.split()
        return [
            item
            for item in db
            if any(token in item["file"].lower() or token in item["snippet"].lower() for token in tokens)
        ]

    @staticmethod
    def read_file(path: str) -> str:
        mock_files = {
            "services/order/service.py": (
                "cancel_order currently checks order status but not user permission."
            ),
            "auth/permission.py": (
                "has_permission(user, action) returns bool based on role matrix."
            ),
            "tests/test_order_cancel.py": (
                "existing tests only cover status validation, not permission validation."
            ),
            "billing/payment_service.py": (
                "refund_payment directly affects money flow and requires strict approval."
            ),
        }
        return mock_files.get(path, "")

    @staticmethod
    def run_tests(test_plan: Dict[str, Any]) -> Dict[str, Any]:
        checks = test_plan.get("unit_tests", [])
        missing_permission_case = any("unauthorized" in case.lower() for case in checks)
        return {
            "passed": missing_permission_case,
            "failed_cases": [] if missing_permission_case else ["missing unauthorized case"],
            "notes": "Mock test execution for local demo.",
        }

    