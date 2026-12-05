import os
from .database import SessionLocal
from . import models

def init_seed():
    db = SessionLocal()
    if db.query(models.Restaurant).first():
        db.close()
        return

    resto = models.Restaurant(
        slug="skatert-bistro",
        name="Скатерть-Самобранка Бистро",
        yookassa_mcp_token=os.getenv("DEFAULT_YOOKASSA_MCP_TOKEN", "test_token_replace_me"),
        tax_system_code=2,
        vat_code=1,
        payment_mode="prepay",
        tables_count=5
    )
    db.add(resto)
    db.commit()
    db.refresh(resto)

    sample_menu = [
        {"name": "Куриный суп с лапшой", "description": "Домашний бульон с куриным филе и яичной лапшой", "category": "Супы", "price": 390.0, "calories": 280, "proteins": 18, "fats": 9, "carbs": 31, "allergens": ["глютен", "яйца"], "upsell_tags": ["хлеб", "напиток"]},
        {"name": "Салат с киноа и авокадо", "description": "Свежий шпинат, киноа, спелый авокадо и цитрусовая заправка", "category": "Салаты", "price": 520.0, "calories": 340, "proteins": 11, "fats": 22, "carbs": 25, "allergens": [], "upsell_tags": ["напиток"]},
        {"name": "Стейк из лосося на пару", "description": "Филе лосося со спаржей и лимонным соусом", "category": "Горячее", "price": 980.0, "calories": 450, "proteins": 42, "fats": 28, "carbs": 4, "allergens": ["рыба"], "upsell_tags": ["десерт", "напиток"]},
        {"name": "Паста Карбонара", "description": "Спагетти с беконом, пармезаном и сливочным соусом", "category": "Горячее", "price": 640.0, "calories": 720, "proteins": 26, "fats": 44, "carbs": 55, "allergens": ["глютен", "молоко", "яйца"], "upsell_tags": ["напиток"]},
        {"name": "Морс облепиховый 0.4л", "description": "Освежающий домашний морс из ягод облепихи", "category": "Напитки", "price": 250.0, "calories": 110, "proteins": 0, "fats": 0, "carbs": 27, "allergens": [], "upsell_tags": []},
        {"name": "Чиа-пудинг на кокосовом молоке", "description": "Десерт с семенами чиа, манго и миндальными лепестками", "category": "Десерты", "price": 360.0, "calories": 260, "proteins": 6, "fats": 16, "carbs": 24, "allergens": ["орехи"], "upsell_tags": []}
    ]
    for item in sample_menu:
        db.add(models.MenuItem(restaurant_id=resto.id, **item))

    # Открываем стол №1 по умолчанию для быстрых тестов команды
    db.add(models.TableSession(restaurant_id=resto.id, table_number=1, status="open"))
    db.commit()
    db.close()
