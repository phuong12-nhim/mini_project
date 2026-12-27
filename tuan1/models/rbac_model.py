from sqlalchemy import Column, ForeignKey, Integer, String, Table, TIMESTAMP, func, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import relationship

from database import Base


user_roles = Table(
    "user_roles", Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", BIGINT(unsigned=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

role_permissions = Table(
    "role_permissions", Base.metadata,
    Column("role_id", BIGINT(unsigned=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", BIGINT(unsigned=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)


class Timestamps:
    created_at = Column(TIMESTAMP, server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP, nullable=False, server_default=text(
        "CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
    ))


class Role(Timestamps, Base):
    __tablename__ = "roles"

    id = Column(BIGINT(unsigned=True), primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255))
    users = relationship("User", secondary=user_roles, back_populates="roles")
    permissions = relationship("Permission", secondary=role_permissions, back_populates="roles")


class Permission(Timestamps, Base):
    __tablename__ = "permissions"

    id = Column(BIGINT(unsigned=True), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(100), unique=True, nullable=False)
    description = Column(String(255))
    roles = relationship("Role", secondary=role_permissions, back_populates="permissions")
