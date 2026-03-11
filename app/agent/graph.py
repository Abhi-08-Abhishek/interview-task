import re
import json
import time
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.state import AgentState
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.router import router_node
from app.config import settings
from app.tools.agent_tools import (
    search_products,
    get_product,
    get_order,
    evaluate_return,
    ALL_TOOLS,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)

llm = ChatGroq(
    model=settings.MODEL_NAME,
    temperature=settings.TEMPERATURE,
    groq_api_key=settings.GROQ_API_KEY,
)

# Tool subsets for strict role separation
SHOPPER_TOOLS = [search_products, get_product]
SUPPORT_TOOLS = [get_order, evaluate_return]

MAX_RETRIES = 2
RATE_LIMIT_MAX_RETRIES = 3
RATE_LIMIT_BASE_DELAY = 2  # seconds — doubles each retry

# Regex to salvage tool calls from Groq's failed_generation XML tags
_XML_TOOL_RE = re.compile(
    r'<function=(\w+)>?\s*(\{.*?\})\s*</function>',
    re.DOTALL,
)


def _parse_failed_generation(error_str: str) -> AIMessage | None:
    """
    Extract tool name + args JSON from a Groq failed_generation and
    return a properly formatted AIMessage with tool_calls.
    """
    match = re.search(r"'failed_generation':\s*'(.*?)'}", error_str, re.DOTALL)
    if not match:
        return None

    failed_gen = match.group(1)
    tool_match = _XML_TOOL_RE.search(failed_gen)
    if not tool_match:
        return None

    tool_name = tool_match.group(1)
    args_str = tool_match.group(2)

    try:
        args = json.loads(args_str)
    except json.JSONDecodeError:
        return None

    valid_names = {t.name for t in ALL_TOOLS}
    if tool_name not in valid_names:
        return None

    logger.info(f"Salvaged tool call from failed_generation: {tool_name}({args})")

    return AIMessage(
        content="",
        tool_calls=[{
            "name": tool_name,
            "args": args,
            "id": f"salvaged_{tool_name}_{int(time.time())}",
        }],
    )


def _invoke_with_rate_limit(llm_with_tools, messages) -> AIMessage:
    """
    Invoke the LLM with exponential backoff for 429 rate limit errors.
    Handles both 429 (rate limit) and 400 (tool format) errors.
    """
    last_error = None

    for attempt in range(1, RATE_LIMIT_MAX_RETRIES + 1):
        try:
            # Inner loop for 400 tool-format errors
            for tool_attempt in range(1, MAX_RETRIES + 2):
                try:
                    return llm_with_tools.invoke(messages)
                except Exception as e:
                    error_str = str(e)
                    is_tool_error = "400" in error_str and (
                        "tool_use_failed" in error_str or "tool call validation" in error_str
                    )
                    if not is_tool_error:
                        raise  # Not a tool error — let outer loop catch 429

                    logger.warning(f"Tool call format error (attempt {tool_attempt}/{MAX_RETRIES+1})")

                    # Try to salvage the tool call
                    salvaged = _parse_failed_generation(error_str)
                    if salvaged:
                        logger.info("Salvaged tool call from failed_generation.")
                        return salvaged

                    if tool_attempt <= MAX_RETRIES:
                        time.sleep(0.5)
                    else:
                        raise  # Exhaust tool retries → propagate

        except Exception as e:
            error_str = str(e)
            is_rate_limit = "429" in error_str or "rate_limit" in error_str.lower()

            if not is_rate_limit:
                raise  # Not a rate limit error — propagate immediately

            last_error = e
            delay = RATE_LIMIT_BASE_DELAY * (2 ** (attempt - 1))  # 2s, 4s, 8s
            logger.warning(f"Rate limited (attempt {attempt}/{RATE_LIMIT_MAX_RETRIES}). Waiting {delay}s...")
            time.sleep(delay)

    logger.error(f"Rate limit retries exhausted. Last error: {last_error}")
    raise last_error


def agent_node(state: AgentState) -> dict:
    """Core LLM reasoning step with role-based tool binding, retry, and rate limit handling."""
    intent = state.get("intent", "shopping")
    logger.info(f"Agent node invoked with intent: {intent}")

    config = {
        "shopping": {
            "tools": SHOPPER_TOOLS,
            "hint": "\n[ROLE: PERSONAL SHOPPER. You only handle product search and recommendations.]"
        },
        "support": {
            "tools": SUPPORT_TOOLS,
            "hint": "\n[ROLE: CUSTOMER SUPPORT. You only handle order lookups and returns.]"
        }
    }

    current_config = config.get(intent, {"tools": ALL_TOOLS, "hint": ""})
    llm_with_role_tools = llm.bind_tools(current_config["tools"], tool_choice="auto")

    system = SystemMessage(content=SYSTEM_PROMPT + current_config["hint"])
    messages = [system] + state["messages"]

    response = _invoke_with_rate_limit(llm_with_role_tools, messages)
    return {"messages": [response]}


tool_node = ToolNode(tools=ALL_TOOLS)


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("router", router_node)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    def route_start(state: AgentState):
        if state.get("intent"):
            logger.info(f"Pre-set intent detected: {state['intent']}. Skipping router.")
            return "agent"
        return "router"

    graph.add_conditional_edges(START, route_start)
    graph.add_edge("router", "agent")

    graph.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "tools", END: END},
    )

    graph.add_edge("tools", "agent")

    return graph.compile()


agent_graph = build_graph()
