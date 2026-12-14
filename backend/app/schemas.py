from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r'^[a-zA-Z0-9_]+$')
    password: str = Field(min_length=8, max_length=128)

    @field_validator('username')
    @classmethod
    def normalize_username(cls, value):
        return value.lower()


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=30)

    @field_validator('name')
    @classmethod
    def valid_name(cls, value):
        if not value.strip():
            raise ValueError('請輸入名稱')
        return value.strip()


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True, allow_inf_nan=False)

    title: str = Field(min_length=1, max_length=50)
    category: Literal['跑腿代辦', '活動支援', '問卷研究', '二手好物', '專業協助']
    description: str = Field(min_length=10, max_length=2000)
    location: str = Field(min_length=1, max_length=80)
    date: Date
    time: str = Field(min_length=1, max_length=40)
    duration: float = Field(ge=0, le=24)
    reward: int = Field(ge=0, le=100000)
    total: int = Field(ge=1, le=100)
    service: bool = False
    urgent: bool = False


class Submission(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class Rating(BaseModel):
    rating: int = Field(ge=1, le=5, strict=True)
