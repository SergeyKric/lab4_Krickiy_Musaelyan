from app.extensions import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class Holiday(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "holidays"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    holiday_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    owner = db.relationship("User", back_populates="holidays")

    def __repr__(self):
        return f"<Holiday {self.name}>"