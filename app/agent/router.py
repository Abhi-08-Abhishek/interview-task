from __future__ import annotations
from app.agent.state import AgentState
from app.utils.logger import get_logger

logger = get_logger(__name__)

SUPPORT_KEYWORDS = {
    "return", "refund", "exchange", "order", "bought",
    "purchase", "receipt", "fit", "wrong", "damaged",
    "broken", "cancel", "shipping", "delivery", "track",
    "policy", "warranty", "replace", "repair",
}

SHOPPING_KEYWORDS = {
    "show", "find", "looking", "need", "want", "recommend",
    "suggest", "search", "dress", "gown", "sale", "discount",
    "price", "size", "budget", "under", "style", "modest",
    "evening", "formal", "casual", "outfit", "wear", "clothing",
    "fashion", "available", "stock", "color", "colour", "affordable",
    "best", "prefer", "something",
}

GREETINGS = {"hi", "hello", "hey", "morning", "afternoon", "evening", "thanks", "thank"}

def classify_intent(query: str) -> str | None:
    """Classify user intent as 'support' or 'shopping' with high confidence."""
    words = [w.strip("?!.,").lower() for w in query.split()]
    word_set = set(words)

    # 1. Check for Greetings (Social input)
    if word_set & GREETINGS and len(word_set) <= 3:
        logger.info("Greeting detected. Returning None for general reasoning.")
        return None

    # 2. Support Heuristics (Order IDs and Keywords)
    has_order_id = any(w.startswith("o") and w[1:].isdigit() for w in words)
    if has_order_id:
        return "support"

    support_hits = len(word_set & SUPPORT_KEYWORDS)
    shopping_hits = len(word_set & SHOPPING_KEYWORDS)

    if support_hits == 0 and shopping_hits == 0:
        logger.info("Ambiguous query. Returning None for LLM to decide.")
        return None

    # Weighted confidence
    if support_hits > shopping_hits:
        return "support"
    elif shopping_hits > support_hits:
        return "shopping"
    
    return None

def router_node(state: AgentState) -> dict:
    messages = state.get("messages", [])
    last_human = next((m for m in reversed(messages) if m.type == "human"), None)
    
    if not last_human:
        return {"intent": None}
        
    intent = classify_intent(last_human.content)
    logger.info(f"Router decided on intent: {intent}")
    return {"intent": intent}
