from typing import List
from pydantic import BaseModel

class RestaurantCreate(BaseModel):
    name: str
    slug: str
    yookassa_mcp_token: str
    tax_system_code: int = 2
    vat_code: int = 1
    payment_mode: str = "prepay"  # prepay / postpay
    tables_count: int = 10

class MenuItemOut(BaseModel):
    id: int
    name: str
    description: str
    category: str
    price: float
    calories: int
    proteins: float
    fats: float
    carbs: float
    allergens: List[str]
    upsell_tags: List[str]
    image_url: str
    is_available: bool

    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    session_token: str
    items: List[dict]
    total_amount: float
    total_calories: int
    payment_method: str = "online"
    offline_note: str = ""

class OrderStatusUpdate(BaseModel):
    status: str  # new, cooking, ready, paid, refund_requested, refunded
