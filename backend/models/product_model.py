# backend/models/product_model.py
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

class Product(BaseModel):
    model_config = ConfigDict(json_encoders={datetime: lambda dt: dt.isoformat()})
    product_id: str
    name: str
    category: str
    brand: str
    model_number: str
    condition: str
    price: str
    original_price: str
    discount_percent: str
    warranty_period: str
    is_available: str
    added_at: Optional[str] = None
