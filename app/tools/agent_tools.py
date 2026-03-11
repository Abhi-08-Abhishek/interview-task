import json
import ast
import re
from langchain_core.tools import StructuredTool
from app.models.schemas import (
    ProductSearchInput,
    GetProductInput,
    GetOrderInput,
    EvaluateReturnInput,
)
from app.services.inventory_service import InventoryService
from app.services.order_service import OrderService
from app.services.policy_service import PolicyService
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Single instances of services
_inventory = InventoryService()
_orders = OrderService()
_policy = PolicyService()

# --- Currency conversion ---
INR_TO_USD = 83.5  # 1 USD ≈ 83.5 INR
_INR_MARKERS = re.compile(r"(₹|rs\.?|rupees?|inr)", re.IGNORECASE)


def _coerce_price(val) -> float | None:
    """Robustly coerce any price value to a USD float."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        is_inr = bool(_INR_MARKERS.search(val))
        # Strip everything except digits, dots, and minus
        clean = re.sub(r"[^\d.\-]", "", val).strip()
        if not clean:
            return None
        try:
            price = float(clean)
            if is_inr:
                converted = round(price / INR_TO_USD, 2)
                logger.info(f"Converted {price} INR → {converted} USD")
                return converted
            return price
        except ValueError:
            return None
    return None


def _coerce_tags(val) -> list[str] | None:
    """Robustly coerce any tags value to a list of strings."""
    if val is None:
        return None
    if isinstance(val, list):
        return [str(t).strip() for t in val if str(t).strip()]
    if isinstance(val, str):
        val = val.strip()
        if not val:
            return None
        # Try JSON / Python list literal: '["a","b"]' or "['a','b']"
        if val.startswith("["):
            try:
                parsed = ast.literal_eval(val)
                if isinstance(parsed, list):
                    return [str(t).strip() for t in parsed if str(t).strip()]
            except Exception:
                pass
        # Comma-separated: "formal, evening"
        if "," in val:
            return [t.strip() for t in val.split(",") if t.strip()]
        # Single tag: "formal" or "formal dresses" → split on spaces
        parts = val.split()
        return parts if parts else None
    return None


def _coerce_bool(val) -> bool:
    """Robustly coerce any sale_only value to bool."""
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes")
    return bool(val)


def _search_products(
    size: str = None,
    max_price: float = None,
    tags: list[str] = None,
    sale_only: bool = False,
) -> str:
    # Robust coercion for every parameter
    max_price = _coerce_price(max_price)
    tags = _coerce_tags(tags)
    sale_only = _coerce_bool(sale_only)

    logger.info(f"search_products: size={size}, price={max_price}, tags={tags}, sale={sale_only}")

    try:
        results = _inventory.search(size=size, max_price=max_price, tags=tags, sale_only=sale_only)
        if not results:
            return json.dumps({"status": "NO_RESULTS", "products": []})
        return json.dumps({"status": "OK", "count": len(results), "products": results})
    except Exception as e:
        logger.error(f"search_products failed: {e}")
        return json.dumps({"status": "ERROR", "message": str(e)})


def _get_product(product_id: str) -> str:
    logger.info(f"get_product: {product_id}")
    product = _inventory.get_product(product_id)
    if not product:
        return json.dumps({"status": "NOT_FOUND", "product_id": product_id})
    return json.dumps({"status": "OK", "product": product})

def _get_order(order_id: str) -> str:
    logger.info(f"get_order: {order_id}")
    order = _orders.get_order(order_id)
    if not order:
        return json.dumps({"status": "NOT_FOUND", "order_id": order_id})
    return json.dumps({"status": "OK", "order": order})

def _evaluate_return(order_id: str) -> str:
    logger.info(f"evaluate_return: {order_id}")
    order = _orders.get_order(order_id)
    if not order:
        return json.dumps({"status": "ORDER_NOT_FOUND", "order_id": order_id})

    product = _inventory.get_product(order["product_id"])
    if not product:
        return json.dumps({"status": "PRODUCT_NOT_FOUND", "product_id": order["product_id"]})

    decision = _policy.evaluate_return(order, product)
    return json.dumps({
        "status": "OK",
        "order_id": order_id,
        "decision": decision,
    })

# Tools definitions mapping to schemas
search_products = StructuredTool.from_function(
    func=_search_products,
    name="search_products",
    description="Search products by size, price, and tags. Returns ranked results with stock.",
    args_schema=ProductSearchInput,
)

get_product = StructuredTool.from_function(
    func=_get_product,
    name="get_product",
    description="Get full details for a specific product ID.",
    args_schema=GetProductInput,
)

get_order = StructuredTool.from_function(
    func=_get_order,
    name="get_order",
    description="Get customer order details by order ID.",
    args_schema=GetOrderInput,
)

evaluate_return = StructuredTool.from_function(
    func=_evaluate_return,
    name="evaluate_return",
    description="Apply return policy to an order to determine eligibility.",
    args_schema=EvaluateReturnInput,
)

ALL_TOOLS = [search_products, get_product, get_order, evaluate_return]
