from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    JSON,
)

from app.db.session import Base


class Dish(Base):
    __tablename__ = "dishes"

    __table_args__ = (
        CheckConstraint(
            "spice_level BETWEEN 1 AND 5",
            name="ck_dishes_spice_level_range",
        ),
    )

    id = Column(String(10), primary_key=True, index=True)

    restaurant_id = Column(
        String(10),
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True,
    )

    name = Column(String(150), nullable=False, index=True)
    veg_type = Column(String(20), nullable=False, index=True)
    jain_friendly = Column(Boolean, nullable=False, default=False)

    spice_level = Column(Integer, nullable=False, default=1)

    allergens = Column(JSON, nullable=False, default=list)
    price = Column(Float, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=False, default=0.0)