from pydantic import BaseModel, ConfigDict, EmailStr

from app.models import Role


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: Role = Role.user

class AdminCreate(UserCreate):
    role: Role = Role.admin #Added for general use, prepared for future admin-creation functionality that is outside the scope of this task, but requires specific suthorization endpoints to use

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PropertyCreate(BaseModel):
    address: str
    postcode: str
    city: str
    num_rooms: int


class PropertyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    address: str
    postcode: str
    city: str
    num_rooms: int
    created_by_id: int
