from app.extensions import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class PasswordResetToken(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    token_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)

    expires_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)

    used = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User")

    def mark_used(self):
        self.used = True