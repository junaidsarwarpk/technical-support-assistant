"""Integration tests for the 5 assignment scenarios. Skipped without GROQ_API_KEY."""

import os

import pytest
from langchain_core.messages import HumanMessage

from backend.config import GROQ_API_KEY
from backend.graph.workflow import build_workflow

pytestmark = pytest.mark.skipif(
    not GROQ_API_KEY,
    reason="GROQ_API_KEY not set",
)

SCENARIOS = [
    {
        "name": "money_problems",
        "email": "sarah.chen@email.com",
        "message": "hey can't afford the $13/month care+ anymore, need to cancel",
        "expected_intent": "cancellation",
    },
    {
        "name": "phone_overheating",
        "email": "mike.rodriguez@email.com",
        "message": "this phone keeps overheating, want to return it and cancel everything",
        "expected_intent": "cancellation",
    },
    {
        "name": "questioning_value",
        "email": "lisa.kim@email.com",
        "message": "paying for care+ but never used it, maybe just get rid of it?",
        "expected_intent": "cancellation",
    },
    {
        "name": "technical_help",
        "email": "james.wilson@email.com",
        "message": "my phone won't charge anymore, tried different cables",
        "expected_intent": "tech_support",
    },
    {
        "name": "billing_question",
        "email": "maria.garcia@email.com",
        "message": "got charged $15.99 but thought care+ was $12.99, what's the extra?",
        "expected_intent": "billing",
    },
]


@pytest.fixture(scope="module")
def workflow():
    return build_workflow()


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s["name"] for s in SCENARIOS])
def test_scenario_intent(workflow, scenario):
    config = {"configurable": {"thread_id": f"test-{scenario['name']}"}}
    result = workflow.invoke(
        {
            "messages": [HumanMessage(content=scenario["message"])],
            "customer_email": scenario["email"],
        },
        config,
    )
    assert result.get("intent") == scenario["expected_intent"], (
        f"Expected {scenario['expected_intent']}, got {result.get('intent')}"
    )
    assert result["messages"][-1].content


def test_cancellation_uses_retention_tools(workflow):
    config = {"configurable": {"thread_id": "test-retention-tools"}}
    result = workflow.invoke(
        {
            "messages": [
                HumanMessage(
                    content="hey can't afford the $13/month care+ anymore, need to cancel"
                )
            ],
            "customer_email": "sarah.chen@email.com",
        },
        config,
    )
    tool_names = {t["name"] for t in result.get("tool_calls_log", [])}
    assert "get_customer_data" in tool_names or result.get("customer_data")
    assert result.get("active_agent") in ("retention", "greeter")
