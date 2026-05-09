from src.orchestrator import DevRiskReviewOrchestrator


def test_medium_risk_request():
    orchestrator = DevRiskReviewOrchestrator()
    state = orchestrator.run("给订单服务增加取消订单前的权限校验，并补充测试用例")
    assert state.final_output["status"] == "done"
    assert state.final_output["risk_level"] == "medium"


def test_high_risk_request_goes_to_human_review():
    orchestrator = DevRiskReviewOrchestrator()
    state = orchestrator.run("修改 payment refund 流程并自动执行退款")
    assert state.final_output["status"] == "pending_human_review"
    assert state.final_output["risk_level"] == "high"
