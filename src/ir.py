from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ClosedModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class AcquisitionEffect(ClosedModel):
    """A closed request representation; only explicit file and argv effects are modeled."""

    request_id: str = Field(min_length=1)
    source_domain: str = Field(min_length=1)
    target_domain: str = Field(min_length=1)
    relation: str = Field(min_length=1)
    operation: Literal["execute", "read", "write"]
    path: str | None = None
    argv: tuple[str, ...] = ()
    content: str | None = None

    @model_validator(mode="after")
    def validate_shape(self) -> "AcquisitionEffect":
        if self.operation == "execute":
            if not self.argv or self.path is not None or self.content is not None:
                raise ValueError("execute requires argv and forbids path/content")
        elif self.operation == "read":
            if not self.path or self.argv or self.content is not None:
                raise ValueError("read requires path and forbids argv/content")
        elif self.operation == "write":
            if not self.path or self.argv or self.content is None:
                raise ValueError("write requires path/content and forbids argv")
        return self
