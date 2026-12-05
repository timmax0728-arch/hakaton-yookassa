from datetime import datetime, timedelta
import uuid
from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from .database import Base

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    yookassa_mcp_token = Column(String, nullable=False)  # Bearer-токен из @yookassa_hack_dev_bot
    tax_system_code = Column(Integer, default=2)         # 1=ОСН, 2=УСН доход, 3=УСН доход-расход
    vat_code = Column(Integer, default=1)                # 1=без НДС, 4=НДС 20%
    payment_mode = Column(String, default="prepay")      # "prepay" или "postpay"
    tables_count = Column(Integer, default=10)
    created_at = Column(DateTime, default=datetime.utcnow)

    menu_items = relationship("MenuItem", back_populates="restaurant", cascade="all, delete-orphan")
    sessions = relationship("TableSession", back_populates="restaurant", cascade="all, delete-orphan")

class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, default="")
    category = Column(String, default="Основное")
    price = Column(Float, nullable=False)
    calories = Column(Integer, default=0)
    proteins = Column(Float, default=0.0)
    fats = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    allergens = Column(JSON, default=list)     # Например: ["орехи", "глютен"]
    upsell_tags = Column(JSON, default=list)   # Например: ["напиток", "десерт"]
    image_url = Column(String, default="")
    is_available = Column(Boolean, default=True) # Тумблер стоп-листа

    restaurant = relationship("Restaurant", back_populates="menu_items")

class TableSession(Base):
    __tablename__ = "table_sessions"

    id = Column(Integer, primary_key=True, index=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id"), nullable=False)
    table_number = Column(Integer, nullable=False)
    session_token = Column(String, unique=True, default=lambda: str(uuid.uuid4()))
    status = Column(String, default="open") # "open" или "closed"
    saved_payment_method_id = Column(String, nullable=True) # Для оплаты дозаказов в 1 клик
    chat_history = Column(JSON, default=list) # Память диалога ИИ-агента
    expires_at = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(hours=4))
    created_at = Column(DateTime, default=datetime.utcnow)

    restaurant = relationship("Restaurant", back_populates="sessions")
    orders = relationship("Order", back_populates="session", cascade="all, delete-orphan")

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("table_sessions.id"), nullable=False)
    items = Column(JSON, default=list)
    total_amount = Column(Float, default=0.0)
    total_calories = Column(Integer, default=0)
    status = Column(String, default="new") # new -> cooking -> ready -> paid / refund_requested / refunded
    payment_method = Column(String, default="online") # online / cash / terminal
    offline_note = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("TableSession", back_populates="orders")
    payments = relationship("Payment", back_populates="order", cascade="all, delete-orphan")

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    yookassa_payment_id = Column(String, index=True)
    yookassa_refund_id = Column(String, nullable=True)
    amount = Column(Float, nullable=False)
    status = Column(String, default="pending") # pending / succeeded / canceled / refunded
    confirmation_url = Column(String, default="")
    receipt_status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="payments")
