from pydantic import BaseModel, Field
from datetime import datetime

class Order(BaseModel):
    order_id: str = Field(..., description="Unique order identifier")
    order_date: str = Field(..., description="Format: YYYY-MM-DD")
    product_id: str
    size: str
    price_paid: float
    customer_id: str

    def days_since_order(self) -> int:
        try:
            order_date = datetime.strptime(self.order_date, "%Y-%m-%d")
            return (datetime.now() - order_date).days
        except ValueError:
            return 999  # Treat invalid dates as very old
