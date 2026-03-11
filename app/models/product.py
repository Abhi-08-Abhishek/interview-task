from pydantic import BaseModel, Field
from typing import Optional, Dict
import ast

class Product(BaseModel):
    product_id: str
    title: str
    vendor: str
    price: float
    compare_at_price: float
    tags: str
    sizes_available: str
    stock_per_size: str
    is_sale: bool
    is_clearance: bool
    bestseller_score: float

    def get_stock_for_size(self, size: str) -> int:
        """Parse stock_per_size to get stock for a given size."""
        try:
            mapping = ast.literal_eval(self.stock_per_size)
            return mapping.get(size.strip(), 0)
        except (ValueError, SyntaxError):
            return 0

    def discount_percent(self) -> float:
        if self.compare_at_price > self.price:
            return round((1 - self.price / self.compare_at_price) * 100, 1)
        return 0.0
