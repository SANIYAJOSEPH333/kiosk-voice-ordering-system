"""
Update existing products and categories in the SQLite database to point to authentic local images.
"""
from backend.database.database import SessionLocal
from backend.models.models import Category, Product
from backend.database.seed import FOOD_IMAGES, CATEGORY_IMAGES

def update_database_images():
    db = SessionLocal()
    try:
        # Update Products
        for name, img_url in FOOD_IMAGES.items():
            prod = db.query(Product).filter(Product.name == name).first()
            if prod:
                old_img = prod.image
                prod.image = img_url
                print(f"[Product Updated] {name}: {old_img} -> {img_url}")
            else:
                print(f"[Product Not Found] {name}")

        # Update Categories
        for cat_name, img_url in CATEGORY_IMAGES.items():
            cat = db.query(Category).filter(Category.name == cat_name).first()
            if cat:
                old_img = cat.image
                cat.image = img_url
                print(f"[Category Updated] {cat_name}: {old_img} -> {img_url}")
            else:
                print(f"[Category Not Found] {cat_name}")

        db.commit()
        print("\nAll database product and category image URLs successfully updated!")
    finally:
        db.close()

if __name__ == "__main__":
    update_database_images()
