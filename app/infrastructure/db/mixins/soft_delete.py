from datetime import datetime, timezone

from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship, declared_attr

# Mapping model class name → actual table name
TABLE_LOOKUP = {
    "AdminUserModel": "admin_users",
    "OrgUserModel": "org_users",
}


class SoftDeleteMixin:
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    restored_at = Column(DateTime(timezone=True), nullable=True)

    __soft_delete_targets__ = {"admin": "AdminUserModel"}  # default

    @classmethod
    def _targets(cls):
        return cls.__soft_delete_targets__

    # ================= COLUMNS =================
    @declared_attr
    def deleted_by_admin_id(cls):
        if "admin" in cls._targets():
            table = TABLE_LOOKUP["AdminUserModel"]
            return Column(Integer, ForeignKey(f"{table}.id"), nullable=True)

    @declared_attr
    def deleted_by_org_user_id(cls):
        if "org_user" in cls._targets():
            table = TABLE_LOOKUP["OrgUserModel"]
            return Column(Integer, ForeignKey(f"{table}.id"), nullable=True)

    @declared_attr
    def restored_by_admin_id(cls):
        if "admin" in cls._targets():
            table = TABLE_LOOKUP["AdminUserModel"]
            return Column(Integer, ForeignKey(f"{table}.id"), nullable=True)

    @declared_attr
    def restored_by_org_user_id(cls):
        if "org_user" in cls._targets():
            table = TABLE_LOOKUP["OrgUserModel"]
            return Column(Integer, ForeignKey(f"{table}.id"), nullable=True)

    # ================= RELATIONSHIPS =================
    @declared_attr
    def deleted_by_admin(cls):
        if "admin" in cls._targets():
            return relationship(
                "AdminUserModel", foreign_keys=[cls.deleted_by_admin_id], lazy="joined"
            )

    @declared_attr
    def deleted_by_org_user(cls):
        if "org_user" in cls._targets():
            return relationship(
                "OrgUserModel", foreign_keys=[cls.deleted_by_org_user_id], lazy="joined"
            )

    @declared_attr
    def restored_by_admin(cls):
        if "admin" in cls._targets():
            return relationship(
                "AdminUserModel", foreign_keys=[cls.restored_by_admin_id], lazy="joined"
            )

    @declared_attr
    def restored_by_org_user(cls):
        if "org_user" in cls._targets():
            return relationship(
                "OrgUserModel", foreign_keys=[cls.restored_by_org_user_id], lazy="joined"
            )

    # ================= API =================
    def soft_delete(self, user):
        for key, model in self._targets().items():
            if user.__class__.__name__ == model:
                setattr(self, f"deleted_by_{key}_id", user.id)
                self.deleted_at = datetime.now(timezone.utc)
                return
        raise TypeError(f"User type {user.__class__.__name__} not allowed for soft delete")

    def restore(self, restored_by=None):
        for key in self._targets():
            setattr(self, f"deleted_by_{key}_id", None)
        self.deleted_at = None
        self.restored_at = datetime.now(timezone.utc)

        if restored_by:
            for key, model in self._targets().items():
                if restored_by.__class__.__name__ == model:
                    setattr(self, f"restored_by_{key}_id", restored_by.id)
                    return
