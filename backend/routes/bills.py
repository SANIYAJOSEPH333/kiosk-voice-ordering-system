from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.database import get_db
from backend.models.models import Bill, Order
from backend.schemas.schemas import BillOut, OrderItemOut

router = APIRouter(prefix="/bills", tags=["Bills"])

@router.get("/{order_id}", response_model=BillOut)
def get_bill_by_order_id(order_id: int, db: Session = Depends(get_db)):
    """Fetch the final bill and QR code data for an order."""
    bill = db.query(Bill).filter(Bill.order_id == order_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found for this order")

    order = bill.order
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

    return BillOut(
        id=bill.id,
        order_id=bill.order_id,
        bill_number=bill.bill_number,
        order_number=order.order_number,
        subtotal=bill.subtotal,
        tax=bill.tax,
        total=bill.total,
        qr_code=bill.qr_code,
        created_at=bill.created_at,
        items=out_items,
        restaurant_name=settings.RESTAURANT_NAME,
        restaurant_tagline=settings.RESTAURANT_TAGLINE
    )
