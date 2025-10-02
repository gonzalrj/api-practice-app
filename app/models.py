from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from pydantic import EmailStr
from pydantic import BaseModel


class UserBase(SQLModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: str = "customer"


class User(UserBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    deleted: bool = False
    hashed_password: Optional[str] = None
    orders: List["Order"] = Relationship(back_populates="user")


class UserCreate(UserBase):
    password: str


class ProductBase(SQLModel):
    sku: str
    name: str
    description: Optional[str] = None
    price: float
    category: Optional[str] = "general"
    stock: int = 0


class Product(ProductBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)


class ProductCreate(ProductBase):
    pass


class OrderItem(SQLModel):
    product_id: int
    quantity: int


class Order(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    status: str = "pending"
    total: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    user: Optional[User] = Relationship(back_populates="orders")


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenPayload(BaseModel):
    sub: str | None = None


class UserRead(BaseModel):
    id: int | None = None
    email: EmailStr
    full_name: str | None = None


class UserUpdate(SQLModel):
    full_name: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None


class ProductUpdate(SQLModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    stock: Optional[int] = None
