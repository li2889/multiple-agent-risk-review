from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Evidence:
    source: str
    quote: str
    relevance: str


@dataclass
class AgentResult:
    agent_name: str
    status: str  # ok / retry / escalate / failed
    summary: str
    evidence: List[Evidence] = field(default_factory=list)
    data: Dict[str, Any] = field(default_factory=dict)
    risk_flags: List[str] = field(default_factory=list)
    next_action: str = ""


@dataclass
class WorkflowState:
    user_request: str
    current_state: str = "INIT"
    step_count: int = 0
    max_steps: int = 10
    trace: List[str] = field(default_factory=list)

    task_type: Optional[str] = None
    risk_level: str = "unknown"
    needs_human_approval: bool = False

     # 新增：结构化输入字段
    request_payload: Dict[str, Any] = field(default_factory=dict)
    priority: str = "normal"
    requester: str = "unknown"
    domain: str = "general"

    plan: Dict[str, Any] = field(default_factory=dict)
    research: Dict[str, Any] = field(default_factory=dict)
    solution: Dict[str, Any] = field(default_factory=dict)
    test_plan: Dict[str, Any] = field(default_factory=dict)
    review: Dict[str, Any] = field(default_factory=dict)

    final_output: Dict[str, Any] = field(default_factory=dict)
