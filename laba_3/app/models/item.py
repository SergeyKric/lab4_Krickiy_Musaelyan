from sqlalchemy import Index, text

from app.extensions import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class Item(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "items"
    __table_args__ = (
        Index(
            "ix_items_owner_active_name_unique",
            "owner_id",
            "name",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), nullable=True)

    owner = db.relationship("User", back_populates="items")

    def __repr__(self):
        return f"<Item {self.name}>"