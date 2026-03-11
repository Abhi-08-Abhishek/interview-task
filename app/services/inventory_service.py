import pandas as pd
import ast
from typing import Optional, List
from app.config import settings
from app.utils.ranking import rank_products
from app.utils.logger import get_logger

logger = get_logger(__name__)

class InventoryService:
    def __init__(self):
        logger.info(f"Loading inventory from {settings.PRODUCT_FILE}")
        self.df = pd.read_csv(settings.PRODUCT_FILE)
        for col in ("is_sale", "is_clearance"):
            self.df[col] = self.df[col].astype(str).str.strip().str.lower() == "true"

    def search(
        self,
        size: Optional[str] = None,
        max_price: Optional[float] = None,
        tags: Optional[List[str]] = None,
        sale_only: bool = False,
    ) -> list[dict]:
        logger.info(f"Searching inventory: size={size}, max_price={max_price}, tags={tags}, sale_only={sale_only}")
        results = self.df.copy()

        if max_price is not None:
            try:
                max_price = float(max_price)
                results = results[results["price"] <= max_price]
            except (ValueError, TypeError):
                logger.error(f"Invalid max_price: {max_price}")

        if sale_only:
            results = results[results["is_sale"] == True]

        if tags:
            # Multi-tag intersection (must match ALL provided tags)
            for tag in tags:
                tag = tag.strip().lower()
                if not tag: continue
                # Exact or substring match within the tags column
                results = results[
                    results["tags"].str.lower().str.contains(rf"\b{tag}\b", regex=True, na=False)
                ]

        if size:
            size_str = str(size).strip()
            # 1. Filter by availability string
            results = results[
                results["sizes_available"].str.contains(
                    rf"\b{size_str}\b", regex=True, na=False
                )
            ]

            # 2. Filter by actual stock mapping
            def stock_for_size(row):
                val = row["stock_per_size"]
                if not isinstance(val, str):
                    return 0
                try:
                    # Safely parse the stock mapping (usually a dict string)
                    mapping = ast.literal_eval(val)
                    return mapping.get(size_str, mapping.get(int(size_str) if size_str.isdigit() else size_str, 0))
                except (ValueError, SyntaxError) as e:
                    logger.warning(f"Failed to parse stock for {row['product_id']}: {e}")
                    return 0

            results = results.copy()
            results["stock_in_requested_size"] = results.apply(stock_for_size, axis=1)
            results = results[results["stock_in_requested_size"] > 0]

        records = results.to_dict(orient="records")
        ranked_results = rank_products(records)
        logger.info(f"Found {len(ranked_results)} matching products")
        return ranked_results

    def get_product(self, product_id: str) -> dict | None:
        logger.info(f"Retrieving product: {product_id}")
        row = self.df[self.df["product_id"] == product_id.strip()]
        if row.empty:
            logger.warning(f"Product not found: {product_id}")
            return None
        return row.to_dict(orient="records")[0]
