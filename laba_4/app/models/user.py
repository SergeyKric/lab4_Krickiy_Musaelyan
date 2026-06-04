from app.extensions import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class User(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=True, index=True)
    phone = db.Column(db.String(20), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.Text, nullable=True)
    password_salt = db.Column(db.Text, nullable=True)
    yandex_id = db.Column(db.String(255), unique=True, nullable=True, index=True)
    vk_id = db.Column(db.String(255), unique=True, nullable=True, index=True)

    tokens = db.relationship("AuthToken", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    items = db.relationship("Item", back_populates="owner", lazy="dynamic")
    holidays = db.relationship("Holiday", back_populates="owner", lazy="dynamic")

    def __repr__(self):
        return f"<User {self.email or self.phone or self.id}>"