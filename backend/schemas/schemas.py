import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

# Category Schemas
class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    image: Optional[str] = None

class CategoryOut(CategoryBase):
    id: int
    product_count: Optional[int] = 0
    model_config = ConfigDict(from_attributes=True)


# Product Schemas
class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    image: Optional[str] = None
    unit: str = "piece"
    available: bool = True
    category_id: int

class ProductOut(ProductBase):
    id: int
    created_at: Optional[datetime.datetime] = None
    model_config = ConfigDict(from_attributes=True)


# Order Schemas
class CartItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, description="Quantity must be greater than 0")

class OrderCreateIn(BaseModel):
    items: List[CartItemIn]

class OrderItemOut(BaseModel):
    id: int
    product_id: int
    product_name: str
    product_unit: str
    product_image: Optional[str] = None
    quantity: int
    unit_price: float
    item_total: float
    model_config = ConfigDict(from_attributes=True)

class OrderOut(BaseModel):
    id: int
    order_number: str
    status: str
    subtotal: float
    tax: float
    total: float
    created_at: datetime.datetime
    items: List[OrderItemOut]
    model_config = ConfigDict(from_attributes=True)


# Bill Schemas
class BillOut(BaseModel):
    id: int
    order_id: int
    bill_number: str
    order_number: str
    subtotal: float
    tax: float
    total: float
    qr_code: str
    created_at: datetime.datetime
    items: List[OrderItemOut]
    restaurant_name: str
    restaurant_tagline: str
    model_config = ConfigDict(from_attributes=True)


# Voice Processing Schemas
class VoiceCartItem(BaseModel):
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    unit: str

class VoiceMatchedItem(BaseModel):
    product: ProductOut
    quantity: int = 1
    confidence: float = 1.0
    match_type: str = "EXACT"

class VoiceProcessIn(BaseModel):
    transcript: str
    current_state: str  # WELCOME, GREETING, MENU, PRODUCT_SELECTED, ASKING_QUANTITY, ASKING_ANYTHING_ELSE, CART, ASKING_ORDER_CONFIRMATION, etc.
    selected_product_id: Optional[int] = None
    cart_items: Optional[List[VoiceCartItem]] = []

class VoiceProcessOut(BaseModel):
    intent: str
    next_state: str
    matched_product: Optional[ProductOut] = None
    quantity: Optional[int] = None
    confidence: Optional[float] = None
    match_type: Optional[str] = None
    detected_language: Optional[str] = None
    normalized_text: Optional[str] = None
    spoken_response: str
    prompt_title: str
    prompt_subtitle: Optional[str] = None
    action: Optional[str] = None  # START_ORDER, SELECT_PRODUCT, SET_QUANTITY, ADD_ITEM, PROCEED_CART, CONFIRM_ORDER, REJECT_CONFIRMATION, CANCEL_ORDER, STAY, SHOW_MENU, MODIFY_CART, UNCLEAR
    matched_items: Optional[List[VoiceMatchedItem]] = None
    related_products: Optional[List[ProductOut]] = None

class VoiceTTSIn(BaseModel):
    text: str
    language_code: Optional[str] = "en-IN"

