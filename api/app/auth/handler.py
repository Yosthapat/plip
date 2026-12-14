import uuid

from pydantic import BaseModel, ConfigDict, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str
    email: str
    avatar_color: str
    initial: str


class AuthConfigOut(BaseModel):
    google_client_id: str | None
    dev_login: bool


class GoogleLoginIn(BaseModel):
    credential: str = Field(min_length=1)


class DevLoginIn(BaseModel):
    email: str = Field(max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    display_name: str | None = Field(default=None, max_length=80)
