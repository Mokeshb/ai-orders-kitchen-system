from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()
Base = declarative_base()

class Restaurant(Base):
    __tablename__ = 'restaurants'
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    phone = Column(String(20))
    address = Column(String(200))
    cuisine_type = Column(String(50))

class MenuItem(Base):
    __tablename__ = 'menu_items'
    id = Column(Integer, primary_key=True)
    restaurant_id = Column(Integer)
    name = Column(String(100))
    category = Column(String(50))
    description = Column(String(200))
    price = Column(Float)
    options = Column(JSON)
    available = Column(Integer, default=1)
    image_url = Column(String(200))

class Customer(Base):
    __tablename__ = 'customers'
    id = Column(Integer, primary_key=True)
    phone = Column(String(20), unique=True)
    name = Column(String(100))
    preferences = Column(JSON)

class Order(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True)
    restaurant_id = Column(Integer)
    customer_id = Column(Integer)
    items = Column(JSON)
    status = Column(String(20), default='received')
    total = Column(Float)
    payment_status = Column(String(20), default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)

engine = create_engine(os.getenv("DATABASE_URL"))
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)