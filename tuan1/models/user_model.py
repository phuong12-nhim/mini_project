from sqlalchemy import (
    Column, Integer, String, Boolean,
    DateTime, ForeignKey
)
from sqlalchemy.sql import func

from database import Base
from sqlalchemy.orm import relationship
from models.rbac_model import user_roles


class User(Base):
    __tablename__ = "users" #tên bảng trong database

    id = Column(Integer, primary_key=True, index=True)

    email = Column(
        String(255),
        unique=True, #không cho phép email trùng
        index=True,
        nullable=False #ko đc để trống
    )

    hashed_password = Column(String(255), nullable=False)

    full_name = Column(String(100), nullable=False)

    role = Column(String(20), default="user", nullable=False)
    roles = relationship("Role", secondary=user_roles, back_populates="users")

    @property
    def role_names(self):
        return sorted(role.name for role in self.roles)

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    token_hash = Column(
        String(64),
        unique=True,
        nullable=False
    )

    expires_at = Column(DateTime(timezone=True), nullable=False)

    revoked = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
