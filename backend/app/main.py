import os
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import engine, Base, get_db
from . import models, schemas, services
from .seed import init_seed

Base.metadata.create_all(bind=engine)
init_seed()

app = FastAPI(title="SkatertSamobrankaAI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PUBLIC_FRONTEND_URL = os.getenv("PUBLIC_FRONTEND_URL", "http://localhost:3000")

# 1. ОНБОРДИНГ РЕСТОРАНА И QR-КОДЫ
@app.post("/api/restaurants")
def create_restaurant(data: schemas.RestaurantCreate, db: Session = Depends(get_db)):
    if db.query(models.Restaurant).filter_by(slug=data.slug).first():
        raise HTTPException(status_code=400, detail="Ресторан с таким slug уже существует")
    
    resto = models.Restaurant(**data.model_dump())
    db.add(resto)
    db.commit()
    db.refresh(resto)

    qrs = []
    for t in range(1, resto.tables_count + 1):
        url = f"{PUBLIC_FRONTEND_URL}/r/{resto.slug}/table/{t}"
        qrs.append({"table": t, "url": url, "qr_base64": services.generate_qr_base64(url)})

    return {"restaurant": resto, "qr_codes": qrs}

@app.post("/api/restaurants/{slug}/menu/upload")
async def upload_menu(slug: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    resto = db.query(models.Restaurant).filter_by(slug=slug).first()
    if not resto:
        raise HTTPException(status_code=404, detail="Ресторан не найден")
    
    content = await file.read()
    try:
        parsed_items = services.parse_menu_file(content, file.filename)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ошибка парсинга: {str(e)}")

    db.query(models.MenuItem).filter_by(restaurant_id=resto.id).delete()
    for item_data in parsed_items:
        db.add(models.MenuItem(restaurant_id=resto.id, **item_data))
    db.commit()

    return {"status": "ok", "uploaded_count": len(parsed_items)}

# 2. СЕССИИ СТОЛОВ (Хостес и экран гостя)
@app.post("/api/restaurants/{slug}/tables/{table_num}/open")
def open_table(slug: str, table_num: int, db: Session = Depends(get_db)):
    resto = db.query(models.Restaurant).filter_by(slug=slug).first()
    if not resto:
        raise HTTPException(status_code=404, detail="Ресторан не найден")

    active = db.query(models.TableSession).filter_by(
        restaurant_id=resto.id, table_number=table_num, status="open"
    ).first()
    if active:
        return active

    session = models.TableSession(restaurant_id=resto.id, table_number=table_num)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

@app.post("/api/restaurants/{slug}/tables/{table_num}/close")
def close_table(slug: str, table_num: int, db: Session = Depends(get_db)):
    resto = db.query(models.Restaurant).filter_by(slug=slug).first()
    if not resto:
        raise HTTPException(status_code=404, detail="Ресторан не найден")

    sessions = db.query(models.TableSession).filter_by(
        restaurant_id=resto.id, table_number=table_num, status="open"
    ).all()
    for s in sessions:
        s.status = "closed"
    db.commit()
    return {"status": "closed", "table_number": table_num}

@app.get("/api/restaurants/{slug}/tables/{table_num}/state")
def get_table_state(slug: str, table_num: int, db: Session = Depends(get_db)):
    resto = db.query(models.Restaurant).filter_by(slug=slug).first()
    if not resto:
        raise HTTPException(status_code=404, detail="Ресторан не найден")

    session = db.query(models.TableSession).filter_by(
        restaurant_id=resto.id, table_number=table_num, status="open"
    ).first()

    if not session or session.expires_at < datetime.utcnow():
        return {"is_open": False, "restaurant_name": resto.name}

    menu = db.query(models.MenuItem).filter_by(restaurant_id=resto.id).all()
    return {
        "is_open": True,
        "restaurant": {
            "id": resto.id,
            "name": resto.name,
            "payment_mode": resto.payment_mode,
        },
        "session_token": session.session_token,
        "menu": menu
    }

# 3. СТОП-ЛИСТ И ЗАКАЗЫ
@app.patch("/api/menu/{item_id}/toggle-stock")
def toggle_stock(item_id: int, db: Session = Depends(get_db)):
    item = db.query(models.MenuItem).filter_by(id=item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Блюдо не найдено")
    item.is_available = not item.is_available
    db.commit()
    return {"id": item.id, "name": item.name, "is_available": item.is_available}

@app.post("/api/orders")
def create_order(data: schemas.OrderCreate, db: Session = Depends(get_db)):
    session = db.query(models.TableSession).filter_by(
        session_token=data.session_token, status="open"
    ).first()
    if not session:
        raise HTTPException(status_code=403, detail="Сессия стола закрыта или недействительна")

    order = models.Order(
        session_id=session.id,
        items=data.items,
        total_amount=data.total_amount,
        total_calories=data.total_calories,
        payment_method=data.payment_method,
        offline_note=data.offline_note,
        status="new"
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order

@app.get("/api/restaurants/{slug}/orders")
def list_orders(slug: str, db: Session = Depends(get_db)):
    resto = db.query(models.Restaurant).filter_by(slug=slug).first()
    if not resto:
        raise HTTPException(status_code=404, detail="Ресторан не найден")

    orders = (
        db.query(models.Order)
        .join(models.TableSession)
        .filter(models.TableSession.restaurant_id == resto.id)
        .order_by(models.Order.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": o.id,
            "table_number": o.session.table_number,
            "items": o.items,
            "total_amount": o.total_amount,
            "total_calories": o.total_calories,
            "status": o.status,
            "payment_method": o.payment_method,
            "offline_note": o.offline_note,
            "created_at": o.created_at
        }
        for o in orders
    ]

@app.patch("/api/orders/{order_id}/status")
def update_order_status(order_id: int, data: schemas.OrderStatusUpdate, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter_by(id=order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    order.status = data.status
    db.commit()
    return {"id": order.id, "status": order.status}
