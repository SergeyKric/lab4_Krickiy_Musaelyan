from app.extensions import db
from app.models.mixins import SoftDeleteMixin, TimestampMixin


class AuthToken(TimestampMixin, SoftDeleteMixin, db.Model):
    __tablename__ = "auth_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    token_type = db.Column(db.String(20), nullable=False, index=True)
    jti = db.Column(db.String(36), nullable=False, unique=True, index=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    revoked = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User", back_populates="tokens")

    def revoke(self):
        self.revoked = True