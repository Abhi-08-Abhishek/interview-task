from typing import Annotated, TypedDict, Optional
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Shared state flowing through every node in the LangGraph graph.

    messages  — full conversation history (HumanMessage, AIMessage,
                ToolMessage).  add_messages reducer APPENDS rather than
                replaces, giving the agent multi-turn memory.

    intent    — 'shopping' | 'support' — set by router_node so that
                agent_node can emphasise the correct role in its prompt.
    """
    messages: Annotated[list[BaseMessage], add_messages]
    intent: Optional[str]   # filled by router_node
