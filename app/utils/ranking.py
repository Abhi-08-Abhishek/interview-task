"""
app/utils/ranking.py

Standalone product ranking utility.

Used by InventoryService.search() to sort results before
returning them to the agent. Ranking combines bestseller_score
with a sale bonus so the best value items surface first.
"""
from typing import List, Dict, Any


# Tunable weights
SCORE_WEIGHT: float = 0.70   # Weight for bestseller_score
SALE_WEIGHT: float = 0.30    # Additive bonus if item is on sale
SALE_MULTIPLIER: float = 1.20  # Multiplicative boost to score for sale items


def compute_rank_score(product: Dict[str, Any]) -> float:
    """
    Compute a single float rank_score for one product dict.

    Formula:
        rank_score = bestseller_score × SCORE_WEIGHT × (1.2 if on_sale else 1.0)
                   + (SALE_WEIGHT if on_sale else 0)
    """
    is_sale = (
        str(product.get("is_sale", "")).lower() == "true"
        or product.get("is_sale") is True
    )
    base = product.get("bestseller_score", 0.0) * SCORE_WEIGHT
    if is_sale:
        base = base * SALE_MULTIPLIER + SALE_WEIGHT
    return round(base, 4)


def rank_products(products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Attach rank_score to each product dict and return sorted list
    (highest rank first).

    Args:
        products: List of product dicts from the inventory DataFrame.

    Returns:
        Same list, each item has a 'rank_score' key, sorted descending.
    """
    for p in products:
        p["rank_score"] = compute_rank_score(p)
    return sorted(products, key=lambda x: x["rank_score"], reverse=True)


def top_n(products: List[Dict[str, Any]], n: int = 5) -> List[Dict[str, Any]]:
    """
    Return the top-n ranked products.
    Convenience wrapper around rank_products().
    """
    return rank_products(products)[:n]
