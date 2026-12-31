import datetime
import random
import io
import base64
import qrcode
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.database import get_db
from backend.models.models import Order, OrderItem, Product, Bill
from backend.schemas.schemas import OrderCreateIn, OrderOut, OrderItemOut

router = APIRouter(prefix="/orders", tags=["Orders"])

def generate_qr_code_data_url(upi_uri: str) -> str:
    """Generates a high-quality base64 Data URL PNG for external UPI payment."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(upi_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#111111", back_color="#FFFFFF")
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/png;base64,{b64}"

@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreateIn, db: Session = Depends(get_db)):
    """
    Creates an order from verified database products.
    Calculates subtotal, tax (5% GST), and total securely on backend.
    """
    if not payload.items:
        raise HTTPException(status_code=400, detail="Cart cannot be empty")

    # Fetch and validate all products
    product_ids = [item.product_id for item in payload.items]
    db_products = db.query(Product).filter(Product.id.in_(product_ids), Product.available == True).all()
    product_map = {p.id: p for p in db_products}

    if len(product_map) != len(set(product_ids)):
        raise HTTPException(
            status_code=400, 
            detail="One or more selected items are unavailable or do not exist in menu."
        )

    subtotal = 0.0
    order_items_data = []

    for item in payload.items:
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail="Item quantity must be greater than zero")
        
        prod = product_map[item.product_id]
        unit_price = prod.price  # Sourced strictly from DB
        item_total = unit_price * item.quantity
        subtotal += item_total
        order_items_data.append({
            "product": prod,
            "quantity": item.quantity,
            "unit_price": unit_price,
            "item_total": item_total
        })

    subtotal = round(subtotal, 2)
    tax = round(subtotal * settings.TAX_RATE, 2)
    total = round(subtotal + tax, 2)

    # Generate sequential/unique human-friendly order and bill numbers
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_str = now_utc.strftime("%Y%m%d%H%M%S")
    rand_suffix = random.randint(100, 999)
    order_number = f"ORD-{timestamp_str[-6:]}-{rand_suffix}"
    bill_number = f"BILL-{timestamp_str[-6:]}-{rand_suffix}"

    # Create Order
    order = Order(
        order_number=order_number,
        status="CONFIRMED",
        subtotal=subtotal,
        tax=tax,
        total=total,
        created_at=now_utc
    )
    db.add(order)
    db.flush()

    # Create OrderItems
    for data in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            product_id=data["product"].id,
            quantity=data["quantity"],
            price=data["unit_price"]
        )
        db.add(order_item)

    # Generate UPI URI & QR Code
    upi_uri = (
        f"upi://pay?pa={settings.UPI_VPA}&pn={settings.RESTAURANT_NAME.replace(' ', '%20')}"
        f"&am={total:.2f}&cu=INR&tn=Order%20{order_number}"
    )
    qr_code_data = generate_qr_code_data_url(upi_uri)

    # Create Bill
    bill = Bill(
        order_id=order.id,
        bill_number=bill_number,
        subtotal=subtotal,
        tax=tax,
        total=total,
        qr_code=qr_code_data,
        created_at=now_utc
    )
    db.add(bill)
    db.commit()
    db.refresh(order)

    # Format output
    out_items = []
    for item in order.items:
        p = item.product
        out_items.append(OrderItemOut(
            id=item.id,
            product_id=item.product_id,
            product_name=p.name,
            product_unit=p.unit,
            product_image=p.image,
            quantity=item.quantity,
            unit_price=item.price,
            item_total=round(item.quantity * item.price, 2)
        ))

    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        status=order.status,
        subtotal=order.subtotal,
        tax=order.tax,
        total=order.total,
        created_at=order.created_at,
        items=out_items
    )

@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    """Fetch order details by order ID."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    out_items = []
    for item in order.items:
        p = item.product
        out_items.append(OrderItemOut(
            id=item.id,
            product_id=item.product_id,
            product_name=p.name,
            product_unit=p.unit,
            product_image=p.image,
            quantity=item.quantity,
            unit_price=item.price,
            item_total=round(item.quantity * item.price, 2)
        ))

    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        status=order.status,
        subtotal=order.subtotal,
        tax=order.tax,
        total=order.total,
        created_at=order.created_at,
        items=out_items
    )
