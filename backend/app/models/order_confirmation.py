
from sqlalchemy import (
    Column,
    Integer,
    ForeignKey,
    String,
    Float,
    DateTime,
    Boolean,
)
from sqlalchemy.sql import func

from app.db.session import Base


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(Integer, primary_key=True, index=True)

    confirmation_id = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False,
    )

    high_value_approval_id = Column(
        String(100),
        nullable=True,
        index=True,
    )

    total_amount = Column(Float, nullable=False)

    cart_snapshot_hash = Column(
        String(64),
        nullable=True,
    )

    delivery_address = Column(String(500), nullable=False)
    delivery_latitude = Column(Float, nullable=True)
    delivery_longitude = Column(Float, nullable=True)
    estimated_delivery_minutes = Column(Integer, nullable=True)

    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_used = Column(Boolean, nullable=False, default=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
