# backend/models/supplier_model.py
from pydantic import BaseModel
from typing import Optional

class Supplier(BaseModel):
    supplier_id: str
    name: str
    contact_email: Optional[str] = None
    phone_number: Optional[str] = None
    address: Optional[str] = None
    created_at: Optional[str] = None
