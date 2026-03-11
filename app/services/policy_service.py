from datetime import datetime
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

VENDOR_RULES = {
    "LuxeModest": {"regular_days": 45, "sale_days": 7},
    "GlamHouse":  {"regular_days": 30, "sale_days": 7, "credit_only": True},
    "BridalCo":   {"regular_days": 0,  "sale_days": 0, "exchange_only": True},
}

STANDARD_REGULAR_DAYS = 30
STANDARD_SALE_DAYS = 7

class PolicyService:
    def __init__(self):
        logger.info(f"Loading policy from {settings.POLICY_FILE}")
        with open(settings.POLICY_FILE, encoding="utf-8") as f:
            self.policy_text = f.read()

    def evaluate_return(self, order: dict, product: dict) -> dict:
        order_id = order.get("order_id", "Unknown")
        logger.info(f"Evaluating return eligibility for order {order_id}")
        
        order_date = datetime.strptime(order["order_date"], "%Y-%m-%d")
        days = (datetime.now() - order_date).days

        is_sale = str(product.get("is_sale", "")).lower() == "true" or product.get("is_sale") is True
        is_clearance = str(product.get("is_clearance", "")).lower() == "true" or product.get("is_clearance") is True
        vendor = product.get("vendor", "")

        # 1. Clearance Items (Final Sale)
        if is_clearance:
            return self._deny(days, "Clearance items are FINAL SALE. Not eligible for return or exchange.", "Policy: Clearance")

        # 2. Aurelia Couture (Exchange Only)
        if vendor == "Aurelia Couture":
            if days <= settings.DEFAULT_RETURN_WINDOW:
                return self._approve(
                    days,
                    "Aurelia Couture items are exchange-only. No refunds.",
                    "Policy: Vendor Exception (Aurelia Couture)",
                    approved=True,
                    note="Exchange allowed for different size if stock available."
                )
            return self._deny(days, f"Aurelia Couture exchange window ({settings.DEFAULT_RETURN_WINDOW} days) expired.", "Policy: Vendor Exception (Aurelia Couture)")

        # 3. Nocturne (Extended Window: 21 days)
        limit = settings.NOCTURNE_RETURN_WINDOW if vendor == "Nocturne" else settings.DEFAULT_RETURN_WINDOW
        
        # 4. Sale Items (7 days, Store Credit Only)
        if is_sale:
            if days > settings.SALE_RETURN_WINDOW:
                return self._deny(days, f"Sale item return window is {settings.SALE_RETURN_WINDOW} days.", "Policy: Sale Items")
            return self._approve(days, "Sale item within 7-day window. Store credit only.", "Policy: Sale Items", note="Store credit will be issued.")

        # 5. Normal Items
        if days > limit:
            return self._deny(days, f"Standard return window for {vendor if vendor == 'Nocturne' else 'normal items'} is {limit} days.", "Policy: Standard")

        return self._approve(days, f"Within {limit}-day return window.", "Policy: Standard", note="Full refund to original payment method.")

    @staticmethod
    def _approve(days, reason, rule, approved=True, note="") -> dict:
        return {
            "approved": approved,
            "reason": reason,
            "days_since_order": days,
            "policy_rule_applied": rule,
            "note": note,
        }

    @staticmethod
    def _deny(days, reason, rule, note="") -> dict:
        return {
            "approved": False,
            "reason": reason,
            "days_since_order": days,
            "policy_rule_applied": rule,
            "note": note,
        }
