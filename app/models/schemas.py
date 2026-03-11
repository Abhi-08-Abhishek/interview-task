from pydantic import BaseModel, Field
from typing import Optional, List


class ProductSearchInput(BaseModel):
    size: Optional[str] = Field(None, description="Clothing size e.g. '8', '10', 'M'")
    max_price: Optional[float] = Field(None, description="Maximum price in USD.")
    tags: Optional[List[str]] = Field(None, description="List of tags e.g. ['evening', 'modest'].")
    sale_only: bool = Field(False, description="Set to true to show only sale items.")


class GetProductInput(BaseModel):
    product_id: str = Field(..., description="The product ID to retrieve e.g. 'P001'")


class GetOrderInput(BaseModel):
    order_id: str = Field(..., description="The order ID to retrieve e.g. 'O1043'")


class EvaluateReturnInput(BaseModel):
    order_id: str = Field(..., description="The order ID to evaluate for return eligibility e.g. 'O1043'")


class UserQuery(BaseModel):
    query: str = Field(..., description="User's natural language query")
