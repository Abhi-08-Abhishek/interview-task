import os
from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).parent


class Settings(BaseSettings):

    # OpenAI
    GROQ_API_KEY: str = ""
    MODEL_NAME: str = "llama-3.3-70b-versatile"
    TEMPERATURE: float = 0.0



    # Return Policy Constants
    DEFAULT_RETURN_WINDOW: int = 14
    SALE_RETURN_WINDOW: int = 7
    NOCTURNE_RETURN_WINDOW: int = 21
    AURELIA_COUTURE_POLICY: str = "EXCHANGE_ONLY"


    # Data files — resolved relative to this config file
    PRODUCT_FILE: str = str(BASE_DIR / "data" / "product_inventory.csv")
    ORDER_FILE: str = str(BASE_DIR / "data" / "orders.csv")
    POLICY_FILE: str = str(BASE_DIR / "data" / "policy.txt")


    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
