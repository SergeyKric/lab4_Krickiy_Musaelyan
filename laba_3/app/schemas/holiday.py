from marshmallow import Schema, fields, validate

from app.schemas.common import PaginationMetaSchema, PaginationSchema


class HolidaySchema(Schema):
    id = fields.Int(dump_only=True, metadata={"description": "Holiday identifier.", "example": 1})
    owner_id = fields.Int(dump_only=True, metadata={"description": "Owner user identifier.", "example": 1})
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=150),
        metadata={"description": "Holiday name.", "example": "Knowledge Day"},
    )
    description = fields.Str(
        allow_none=True,
        load_default=None,
        metadata={"description": "Holiday description.", "example": "University event"},
    )
    holiday_date = fields.Date(
        required=True,
        metadata={"description": "Holiday date.", "example": "2026-09-01"},
    )
    is_active = fields.Bool(
        load_default=True,
        metadata={"description": "Whether the holiday is active.", "example": True},
    )
    created_at = fields.DateTime(
        dump_only=True,
        metadata={"description": "Creation timestamp.", "example": "2026-05-01T10:15:30"},
    )
    updated_at = fields.DateTime(
        dump_only=True,
        metadata={"description": "Last update timestamp.", "example": "2026-05-01T10:15:30"},
    )


class HolidayPatchSchema(Schema):
    name = fields.Str(
        validate=validate.Length(min=1, max=150),
        metadata={"description": "Holiday name.", "example": "Knowledge Day"},
    )
    description = fields.Str(
        allow_none=True,
        metadata={"description": "Holiday description.", "example": "Updated event description"},
    )
    holiday_date = fields.Date(metadata={"description": "Holiday date.", "example": "2026-09-01"})
    is_active = fields.Bool(metadata={"description": "Whether the holiday is active.", "example": True})


class HolidayPaginationSchema(PaginationSchema):
    pass


class HolidayListSchema(Schema):
    data = fields.List(fields.Nested(HolidaySchema), required=True, metadata={"description": "Holidays collection."})
    meta = fields.Nested(PaginationMetaSchema, required=True, metadata={"description": "Pagination metadata."})
