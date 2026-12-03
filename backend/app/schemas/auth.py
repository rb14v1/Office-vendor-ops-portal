from pydantic import BaseModel, Field

from app.models.constants import Role
from app.schemas.common import PersonName, WorkEmail


class RegisterIn(BaseModel):
    name: PersonName
    email: WorkEmail
    password: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    email: WorkEmail
    password: str = Field(min_length=1, max_length=72)


class RoleUpdate(BaseModel):
    role: Role
