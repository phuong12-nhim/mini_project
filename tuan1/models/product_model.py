from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    ForeignKey,
    Numeric,
    Enum,
    JSON,
    TIMESTAMP,
    CheckConstraint,
    text,
)

from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    name = Column(
        String(150),
        nullable=False
    )

    slug = Column(
        String(150),
        unique=True,
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    parent_id = Column(
        BIGINT(unsigned=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        TIMESTAMP,
        server_default=text(
            "CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
        ),
        nullable=False
    )

    products = relationship(
        "Product",
        back_populates="category"
    )


class Product(Base):
    __tablename__ = "products"

    id = Column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True
    )

    sku = Column(
        String(100),
        unique=True,
        nullable=False
    )

    name = Column(
        String(255),
        nullable=False
    )

    slug = Column(
        String(255),
        unique=True,
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    price = Column(
        Numeric(12, 2),
        nullable=False
    )

    cost_price = Column(
        Numeric(12, 2),
        nullable=True
    )

    category_id = Column(
        BIGINT(unsigned=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True
    )

    stock = Column(
        Integer,
        nullable=False,
        server_default=text("0")
    )

    attributes = Column(
        JSON,
        nullable=True
    )

    image_url = Column(
        String(1024),
        nullable=True
    )

    status = Column(
        Enum("active", "inactive", "archived"),
        nullable=False,
        server_default="active"
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        TIMESTAMP,
        server_default=text(
            "CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
        ),
        nullable=False
    )

    category = relationship(
        "Category",
        back_populates="products"
    )

    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_product_price"),
        CheckConstraint("stock >= 0", name="ck_product_stock"),
        CheckConstraint(
            "cost_price >= 0",
            name="ck_product_cost_price"
        ),
    )
