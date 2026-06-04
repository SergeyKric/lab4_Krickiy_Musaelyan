from marshmallow import Schema, fields


class UserSchema(Schema):
    id = fields.Int(dump_only=True, metadata={"description": "User identifier.", "example": 1})
    email = fields.Email(
        allow_none=True,
        metadata={"description": "User email address.", "example": "student@example.com"},
    )
    phone = fields.Str(
        allow_none=True,
        metadata={"description": "User phone number.", "example": "+79991234567"},
    )
    created_at = fields.DateTime(
        dump_only=True,
        metadata={"description": "Creation timestamp.", "example": "2026-05-01T10:15:30"},
    )
    updated_at = fields.DateTime(
        dump_only=True,
        metadata={"description": "Last update timestamp.", "example": "2026-05-01T10:15:30"},
    )
