import pandas as pd
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

class OrderService:
    def __init__(self):
        logger.info(f"Loading orders from {settings.ORDER_FILE}")
        self.df = pd.read_csv(settings.ORDER_FILE)

    def get_order(self, order_id: str) -> dict | None:
        logger.info(f"Retrieving order: {order_id}")
        row = self.df[self.df["order_id"] == str(order_id)]
        if row.empty:
            logger.warning(f"Order not found: {order_id}")
            return None
        return row.to_dict(orient="records")[0]
