from datetime import datetime
from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=4)


class UserLogin(BaseModel):
    username: str
    password: str


class UserRead(BaseModel):
    id: int
    username: str
    role: str

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ReportCreate(BaseModel):
    category: str
    message: str = Field(..., min_length=1)


class ReportRead(BaseModel):
    id: int
    category: str
    message: str
    created_at: datetime
    user_id: int

    model_config = {"from_attributes": True}


