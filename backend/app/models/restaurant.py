from sqlalchemy import Boolean, Column, Float, Integer, String, Text
from app.db.session import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(10), primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    cuisine = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, nullable=False, default=0.0)
    open_hours = Column(String(100), nullable=True)
    is_open = Column(Boolean, nullable=False, default=True)
    price_band = Column(Integer, nullable=False, default=1)