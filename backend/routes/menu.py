from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database.database import get_db
from backend.models.models import Category, Product
from backend.schemas.schemas import CategoryOut, ProductOut

router = APIRouter(prefix="/menu", tags=["Menu"])

@router.get("/categories", response_model=List[CategoryOut])
def get_categories(db: Session = Depends(get_db)):
    """Fetch all active menu categories with item count."""
    categories = db.query(Category).all()
    result = []
    for cat in categories:
        count = db.query(func.count(Product.id)).filter(
            Product.category_id == cat.id,
            Product.available == True
        ).scalar()
        result.append(CategoryOut(
            id=cat.id,
            name=cat.name,
            description=cat.description,
            image=cat.image,
            product_count=count
        ))
    return result

@router.get("/products", response_model=List[ProductOut])
def get_products(
    category_id: Optional[int] = Query(None, description="Filter by category ID"),
    search: Optional[str] = Query(None, description="Search term for item name"),
    db: Session = Depends(get_db)
):
    """Fetch all available products. Never hardcodes prices; fetched directly from DB."""
    query = db.query(Product).filter(Product.available == True)
    if category_id is not None:
        query = query.filter(Product.category_id == category_id)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    
    return query.order_id if hasattr(query, "order_id") else query.order_by(Product.id).all()

@router.get("/products/{product_id}", response_model=ProductOut)
def get_product_by_id(product_id: int, db: Session = Depends(get_db)):
    """Fetch a single product details by its ID."""
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return prod
