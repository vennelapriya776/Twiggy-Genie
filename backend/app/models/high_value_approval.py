from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.sql import func

from app.db.session import Base


class HighValueApproval(Base):
    __tablename__ = "high_value_approvals"

    id = Column(Integer, primary_key=True, index=True)

    approval_id = Column(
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
        index=True,
    )

    total_amount = Column(Float, nullable=False)

    cart_snapshot_hash = Column(String(64), nullable=False)

    expires_at = Column(DateTime(timezone=True), nullable=False)

    is_used = Column(Boolean, nullable=False, default=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )