from typing import Annotated, Literal

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class ConversationState(TypedDict):
    messages: Annotated[list, add_messages]
    customer_email: str | None
    customer_data: dict | None
    intent: str | None
    cancellation_reason: str | None
    active_agent: str
    offers_presented: list
    resolution: str | None
    tool_calls_log: list
    rag_queries_log: list
    route_next: str | None
    awaiting_processor: bool


IntentType = Literal["cancellation", "tech_support", "billing", "unknown"]
AgentType = Literal["greeter", "retention", "processor", "done"]
