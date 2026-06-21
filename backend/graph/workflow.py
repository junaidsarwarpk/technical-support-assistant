import json
import re
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

from backend.config import GROQ_API_KEY, GROQ_MODEL
from backend.graph.prompts import GREETER_PROMPT, PROCESSOR_PROMPT, RETENTION_PROMPT
from backend.graph.state import ConversationState
from backend.rag.retriever import search_policy_docs
from backend.tools.customer_tools import (
    calculate_retention_offer,
    get_customer_data,
    update_customer_status,
)

ALL_TOOLS = [get_customer_data, calculate_retention_offer, update_customer_status, search_policy_docs]
TOOL_MAP = {t.name: t for t in ALL_TOOLS}


class IntentClassification(BaseModel):
    intent: Literal["cancellation", "tech_support", "billing", "unknown"] = Field(
        description="Primary customer intent"
    )
    cancellation_reason: str | None = Field(
        default=None,
        description="Reason category if cancellation: financial_hardship, product_issues, service_value",
    )
    customer_confirms_cancel: bool = Field(
        default=False,
        description="True if customer clearly wants to proceed with cancellation after offers",
    )
    customer_accepts_offer: bool = Field(
        default=False,
        description="True if customer accepts a retention offer",
    )


def _get_llm():
    return ChatGroq(
        model=GROQ_MODEL,
        api_key=GROQ_API_KEY,
        temperature=0.3,
    )


def _extract_email(text: str) -> str | None:
    match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    return match.group(0).lower() if match else None


def _run_tool_calls(ai_message: AIMessage, state: ConversationState) -> list:
    tool_logs = list(state.get("tool_calls_log") or [])
    rag_logs = list(state.get("rag_queries_log") or [])
    messages = []

    for tool_call in ai_message.tool_calls:
        name = tool_call["name"]
        args = tool_call["args"]
        tool_fn = TOOL_MAP.get(name)
        if not tool_fn:
            result = {"error": f"Unknown tool: {name}"}
        else:
            result = tool_fn.invoke(args)

        tool_logs.append({"name": name, "args": args, "result": result})
        if name == "search_policy_docs":
            rag_logs.append({"query": args.get("query", ""), "result": result})

        messages.append(
            ToolMessage(
                content=json.dumps(result, default=str),
                tool_call_id=tool_call["id"],
            )
        )

    return messages, tool_logs, rag_logs


def _agent_invoke(llm, system_prompt: str, state: ConversationState, tools: list, max_rounds: int = 4):
    llm_with_tools = llm.bind_tools(tools)
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    tool_logs = list(state.get("tool_calls_log") or [])
    rag_logs = list(state.get("rag_queries_log") or [])
    customer_data = state.get("customer_data")

    for _ in range(max_rounds):
        response = llm_with_tools.invoke(messages)
        if not response.tool_calls:
            return response, tool_logs, rag_logs, customer_data

        messages.append(response)
        tool_messages, tool_logs, rag_logs = _run_tool_calls(response, {
            **state,
            "tool_calls_log": tool_logs,
            "rag_queries_log": rag_logs,
        })
        messages.extend(tool_messages)

        for tm in tool_messages:
            try:
                data = json.loads(tm.content)
                if data.get("found") and "customer_id" in data:
                    customer_data = data
            except json.JSONDecodeError:
                pass

    return response, tool_logs, rag_logs, customer_data


def _classify(state: ConversationState) -> IntentClassification:
    llm = _get_llm().with_structured_output(IntentClassification)
    recent = state["messages"][-6:]
    conversation = "\n".join(
        f"{'Customer' if isinstance(m, HumanMessage) else 'Agent'}: {m.content}"
        for m in recent
        if hasattr(m, "content") and m.content
    )
    prompt = f"""Classify the customer's intent from this conversation.

Rules:
- cancellation: wants to cancel Care+, return phone and cancel, get rid of plan, can't afford and wants to cancel
- tech_support: phone won't charge, overheating troubleshooting, technical issues WITHOUT primary cancel intent
- billing: questions about charges, billing discrepancies, "why was I charged"
- For cancellation, set cancellation_reason to: financial_hardship, product_issues, or service_value
- customer_confirms_cancel: only true if customer explicitly insists on canceling AFTER being offered alternatives
- customer_accepts_offer: true if customer agrees to pause, discount, downgrade, or replacement offer

Conversation:
{conversation}
"""
    return llm.invoke(prompt)


def greeter_node(state: ConversationState) -> dict:
    llm = _get_llm()
    email = state.get("customer_email") or _extract_email(
        state["messages"][-1].content if state["messages"] else ""
    )

    context = ""
    if email:
        context = f"\nCustomer email on file: {email}. Use get_customer_data to load their profile."

    response, tool_logs, rag_logs, customer_data = _agent_invoke(
        llm,
        GREETER_PROMPT + context,
        state,
        [get_customer_data],
    )

    classification = _classify({**state, "messages": state["messages"] + [response]})

    updates = {
        "messages": [response],
        "active_agent": "greeter",
        "tool_calls_log": tool_logs,
        "rag_queries_log": rag_logs,
        "intent": classification.intent,
        "cancellation_reason": classification.cancellation_reason,
    }
    if email:
        updates["customer_email"] = email
    if customer_data:
        updates["customer_data"] = customer_data

    if classification.intent == "cancellation":
        updates["route_next"] = "retention"
        updates["active_agent"] = "retention"
    elif classification.intent in ("tech_support", "billing"):
        updates["route_next"] = "end"
        updates["resolution"] = "escalated"
    else:
        updates["route_next"] = "end"

    return updates


def retention_node(state: ConversationState) -> dict:
    llm = _get_llm()
    customer_data = state.get("customer_data") or {}
    reason = state.get("cancellation_reason") or "financial_hardship"
    context = f"\nCustomer tier: {customer_data.get('tier', 'unknown')}. Cancellation reason: {reason}."

    response, tool_logs, rag_logs, customer_data = _agent_invoke(
        llm,
        RETENTION_PROMPT + context,
        state,
        [get_customer_data, calculate_retention_offer, search_policy_docs],
    )

    classification = _classify({**state, "messages": state["messages"] + [response]})

    updates = {
        "messages": [response],
        "active_agent": "retention",
        "tool_calls_log": tool_logs,
        "rag_queries_log": rag_logs,
    }
    if customer_data:
        updates["customer_data"] = customer_data

    if classification.customer_accepts_offer:
        updates["resolution"] = "retained"
        updates["route_next"] = "end"
        updates["awaiting_processor"] = False
    elif classification.customer_confirms_cancel:
        updates["route_next"] = "processor"
        updates["active_agent"] = "processor"
        updates["awaiting_processor"] = True
    else:
        updates["route_next"] = "end"

    return updates


def processor_node(state: ConversationState) -> dict:
    llm = _get_llm()
    customer_data = state.get("customer_data") or {}
    context = f"\nCustomer ID: {customer_data.get('customer_id', 'unknown')}. Process the requested action."

    response, tool_logs, rag_logs, _ = _agent_invoke(
        llm,
        PROCESSOR_PROMPT + context,
        state,
        [update_customer_status],
    )

    return {
        "messages": [response],
        "active_agent": "processor",
        "tool_calls_log": tool_logs,
        "rag_queries_log": rag_logs,
        "resolution": "cancelled",
        "route_next": "end",
        "awaiting_processor": False,
    }


def route_entry(state: ConversationState) -> str:
    if state.get("awaiting_processor"):
        return "processor"
    if state.get("intent") == "cancellation":
        if state.get("active_agent") in ("retention", "processor"):
            return "retention"
        if state.get("active_agent") == "greeter" and state.get("route_next") == "retention":
            return "retention"
    return "greeter"


def route_after_greeter(state: ConversationState) -> str:
    if state.get("route_next") == "retention":
        return "retention"
    return END


def route_after_retention(state: ConversationState) -> str:
    if state.get("route_next") == "processor":
        return "processor"
    return END


def build_workflow():
    graph = StateGraph(ConversationState)

    graph.add_node("greeter", greeter_node)
    graph.add_node("retention", retention_node)
    graph.add_node("processor", processor_node)

    graph.set_conditional_entry_point(
        route_entry,
        {
            "greeter": "greeter",
            "retention": "retention",
            "processor": "processor",
        },
    )

    graph.add_conditional_edges("greeter", route_after_greeter, {"retention": "retention", END: END})
    graph.add_conditional_edges("retention", route_after_retention, {"processor": "processor", END: END})
    graph.add_edge("processor", END)

    memory = MemorySaver()
    return graph.compile(checkpointer=memory)
