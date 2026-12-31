import os
import hashlib
from backend.database.database import SessionLocal, engine, Base
from backend.models.models import Category, Product, Staff

def hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# High-quality, authentic Kerala food imagery (served locally)
FOOD_IMAGES = {
    "Pazham Pori": "/images/pazham_pori.jpg",
    "Ulli Vada": "/images/ulli_vada.jpg",
    "Parippu Vada": "/images/parippu_vada.jpg",
    "Medhu Vada": "/images/medhu_vada.jpg",
    "Mulaku Bajji": "/images/mulaku_bajji.jpg",
    "Egg Bajji": "/images/egg_bajji.jpg",
    "Chicken Cutlet": "/images/chicken_cutlet.jpg",
    "Tea": "/images/kerala_tea.jpg",
    "Coffee": "/images/filter_coffee.jpg",
    "Paal Kappa & Fish Curry": "/images/paal_kappa_fish_curry.jpg",
}

CATEGORY_IMAGES = {
    "Snacks": "/images/category_snacks.jpg",
    "Beverages": "/images/category_beverages.jpg",
    "Meals": "/images/category_meals.jpg",
}

def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Check if categories already exist
        if db.query(Category).count() == 0:
            print("Seeding categories...")
            snacks = Category(
                name="Snacks",
                description="Hot crispy traditional Kerala afternoon snacks",
                image=CATEGORY_IMAGES["Snacks"]
            )
            beverages = Category(
                name="Beverages",
                description="Freshly brewed Kerala tea and filter coffee",
                image=CATEGORY_IMAGES["Beverages"]
            )
            meals = Category(
                name="Meals",
                description="Traditional signature Kerala meals",
                image=CATEGORY_IMAGES["Meals"]
            )
            db.add_all([snacks, beverages, meals])
            db.commit()
            db.refresh(snacks)
            db.refresh(beverages)
            db.refresh(meals)

            print("Seeding products with exact prices & units...")
            products = [
                # Snacks
                Product(
                    category_id=snacks.id,
                    name="Pazham Pori",
                    description="Golden crispy Kerala banana fritters",
                    price=10.0,
                    image=FOOD_IMAGES["Pazham Pori"],
                    unit="piece",
                    available=True
                ),
                Product(
                    category_id=snacks.id,
                    name="Ulli Vada",
                    description="Crispy spiced onion fritters",
                    price=10.0,
                    image=FOOD_IMAGES["Ulli Vada"],
                    unit="piece",
                    available=True
                ),
                Product(
                    category_id=snacks.id,
                    name="Parippu Vada",
                    description="Crunchy chana dal spiced fritters",
                    price=10.0,
                    image=FOOD_IMAGES["Parippu Vada"],
                    unit="piece",
                    available=True
                ),
                Product(
                    category_id=snacks.id,
                    name="Medhu Vada",
                    description="Fluffy & crisp urad dal savory donut",
                    price=10.0,
                    image=FOOD_IMAGES["Medhu Vada"],
                    unit="piece",
                    available=True
                ),
                Product(
                    category_id=snacks.id,
                    name="Mulaku Bajji",
                    description="Stuffed green chili battered fritters",
                    price=10.0,
                    image=FOOD_IMAGES["Mulaku Bajji"],
                    unit="piece",
                    available=True
                ),
                Product(
                    category_id=snacks.id,
                    name="Egg Bajji",
                    description="Boiled egg coated in spiced batter",
                    price=15.0,
                    image=FOOD_IMAGES["Egg Bajji"],
                    unit="piece",
                    available=True
                ),
                Product(
                    category_id=snacks.id,
                    name="Chicken Cutlet",
                    description="Spiced minced chicken breaded cutlet",
                    price=25.0,
                    image=FOOD_IMAGES["Chicken Cutlet"],
                    unit="piece",
                    available=True
                ),
                # Beverages
                Product(
                    category_id=beverages.id,
                    name="Tea",
                    description="Hot fragrant Kerala milk tea",
                    price=10.0,
                    image=FOOD_IMAGES["Tea"],
                    unit="cup",
                    available=True
                ),
                Product(
                    category_id=beverages.id,
                    name="Coffee",
                    description="Rich South Indian filter coffee",
                    price=10.0,
                    image=FOOD_IMAGES["Coffee"],
                    unit="cup",
                    available=True
                ),
                # Meals
                Product(
                    category_id=meals.id,
                    name="Paal Kappa & Fish Curry",
                    description="Creamy coconut tapioca with spicy Kerala fish curry",
                    price=100.0,
                    image=FOOD_IMAGES["Paal Kappa & Fish Curry"],
                    unit="plate",
                    available=True
                )
            ]
            db.add_all(products)
            db.commit()

            # Staff seed
            staff_user = Staff(
                name="Kiosk Admin",
                email="admin@kiosk.local",
                password_hash=hash_pw("admin123"),
                role="admin"
            )
            db.add(staff_user)
            db.commit()
            print("Database seeded successfully with 10 products and 3 categories.")
        else:
            print("Database already contains seed data.")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
