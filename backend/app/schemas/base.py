from typing import ClassVar

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Base schema that serialises to camelCase JSON (the mobile app's convention).

    Requests accept camelCase *and* snake_case field names.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class PartialUpdateModel(CamelModel):
    """Base for PUT/PATCH bodies where every field is optional.

    Only fields present in the request are applied (`exclude_unset`). Optional
    columns may be cleared with an explicit `null`; fields listed in
    `non_nullable` may be omitted but never set to `null`.
    """

    non_nullable: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def reject_null_for_required_fields(self):
        for name in self.model_fields_set & self.non_nullable:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null.")
        return self

    def changes(self) -> dict:
        return self.model_dump(exclude_unset=True)
