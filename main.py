import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from colorama import Fore, Style, init as colorama_init
from langchain_core.messages import HumanMessage, AIMessage

from app.utils.logger import get_logger
from app.agent.graph import agent_graph

# Ensure app is importable
sys.path.insert(0, str(Path(__file__).parent))

load_dotenv()


logger = get_logger("cli")
colorama_init(autoreset=True)


BANNER = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════╗
║         RETAIL AI ASSISTANT  v1.0                    ║
║   Personal Shopper  •  Customer Support              ║
╚══════════════════════════════════════════════════════╝{Style.RESET_ALL}

"""


DEMO_QUERIES = [
    "I need a modest evening gown under $300 in size 8.",
    "Show me formal dresses under $200 in size 10.",
    "Order O0022 — can I return this?",
    "Order O0100 — status/return evaluation.",
]

def print_demo_menu():
    print(f"\n{Fore.MAGENTA}── Demo Queries ────────────────────────────────────────{Style.RESET_ALL}")
    for i, q in enumerate(DEMO_QUERIES, 1):
        print(f"  {Fore.WHITE}{i}{Style.RESET_ALL}. {q}")
    print(f"  {Fore.WHITE}0{Style.RESET_ALL}. Custom query\n")


def run_query_streaming(graph, history: list, user_input: str, role: str = None) -> str:
    """
    Invoke the agent graph with streaming.
    Uses graph.stream(stream_mode='updates') to get node-level updates and
    prints each agent response chunk progressively, showing live progress.
    """
    logger.info(f"Processing user query (streaming): {user_input[:50]}...")
    history.append(HumanMessage(content=user_input))

    state = {"messages": history}
    if role:
        state["intent"] = role

    full_response = ""
    printed_header = False
    all_new_messages = []

    try:
        for event in graph.stream(state, stream_mode="updates"):
            for node_name, node_output in event.items():
                msgs = node_output.get("messages", [])
                all_new_messages.extend(msgs)

                if node_name == "agent":
                    for msg in msgs:
                        if isinstance(msg, AIMessage) and msg.content:
                            if not printed_header:
                                # Overwrite "Thinking..." line
                                print(f"\r{Fore.CYAN}Assistant:{Style.RESET_ALL} ", end="", flush=True)
                                printed_header = True
                            # Print the content as it arrives from each agent step
                            print(msg.content, end="", flush=True)
                            full_response = msg.content

                elif node_name == "tools":
                    # Show a subtle indicator that tools are being called
                    if not printed_header:
                        print(f"\r{Fore.CYAN}Assistant:{Style.RESET_ALL} {Fore.YELLOW}[searching...]{Style.RESET_ALL} ", end="", flush=True)

        # Update history with all messages from the stream
        history.extend(all_new_messages)

        if not full_response:
            full_response = "I'm sorry, I couldn't generate a response."

    except Exception as e:
        logger.error(f"Streaming invocation failed: {e}")
        raise

    if printed_header:
        print("\n")
    else:
        # Edge case: no streamed content, print fallback
        print(f"{Fore.CYAN}Assistant:{Style.RESET_ALL} {full_response}\n")

    return full_response


def select_role() -> str | None:
    """Prompt user for a specific role or auto-routing."""
    print(f"\n{Fore.CYAN}── Select Mode ──────────────────────────────────────────{Style.RESET_ALL}")
    print(f"  {Fore.WHITE}1{Style.RESET_ALL}. Personal Shopper")
    print(f"  {Fore.WHITE}2{Style.RESET_ALL}. Customer Support")
    print(f"  {Fore.WHITE}3{Style.RESET_ALL}. Auto-Detect (AI)")

    while True:
        choice = input(f"\n{Fore.YELLOW}Selection (1-3):{Style.RESET_ALL} ").strip()
        if choice == "1": return "shopping"
        if choice == "2": return "support"
        if choice == "3": return None
        print(f"{Fore.RED}Invalid selection.{Style.RESET_ALL}")

def main():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print(f"{Fore.RED}FATAL: GROQ_API_KEY missing from .env{Style.RESET_ALL}")
        sys.exit(1)

    print(BANNER)
    print_demo_menu()

    history = []
    role = select_role()
    role_label = { "shopping": "SHOPPER", "support": "SUPPORT", None: "AUTO" }[role]

    print(f"\n{Fore.GREEN}Mode: {Fore.WHITE}{role_label}{Style.RESET_ALL}\n")

    while True:
        try:
            raw = input(f"{Fore.GREEN}You:{Style.RESET_ALL} ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not raw: continue
        if raw.lower() in ("quit", "exit"): break

        if raw.lower() == "clear":
            history.clear()
            print(f"{Fore.CYAN}Chat cleared.{Style.RESET_ALL}")
            role = select_role()
            role_label = { "shopping": "SHOPPER", "support": "SUPPORT", None: "AUTO" }[role]
            print(f"\n{Fore.GREEN}Mode: {Fore.WHITE}{role_label}{Style.RESET_ALL}\n")
            continue

        if raw.isdigit():
            idx = int(raw)
            if 1 <= idx <= len(DEMO_QUERIES):
                raw = DEMO_QUERIES[idx - 1]
                print(f"{Fore.BLUE}Running:{Style.RESET_ALL} {raw}")
            elif idx == 0: continue

        print(f"{Fore.CYAN}Assistant:{Style.RESET_ALL} {Fore.WHITE}Thinking...{Style.RESET_ALL}", end="\r")

        try:
            run_query_streaming(agent_graph, history, raw, role=role)
        except Exception as e:
            print(f"\n{Fore.RED}Error: {e}{Style.RESET_ALL}\n")

    print(f"\n{Fore.YELLOW}Goodbye!{Style.RESET_ALL}")
    sys.exit(0)

if __name__ == "__main__":
    main()
