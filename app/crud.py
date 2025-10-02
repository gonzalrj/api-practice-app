from typing import List, Optional
from fastapi import HTTPException, status
from passlib.context import CryptContext
from sqlmodel import Session, select

from .models import (
    User,
    Product,
    Order,
    UserCreate,
    ProductCreate,
    OrderItem,
    UserUpdate,
    ProductUpdate,
)

# password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ----------------------------
# User helpers
# ----------------------------
def get_user_by_email(session: Session, email: str) -> Optional[User]:
    return session.exec(select(User).where(User.email == email)).first()


def create_user(session: Session, user_in: UserCreate) -> User:
    existing = get_user_by_email(session, user_in.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists",
        )
    hashed = pwd_context.hash(user_in.password)
    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        role=user_in.role,
        hashed_password=hashed,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def authenticate_user(session: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(session, email)
    if not user or not user.hashed_password:
        return None
    if not pwd_context.verify(password, user.hashed_password):
        return None
    return user


def get_user(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if not user or user.deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def update_user(session: Session, user_id: int, user_in: UserUpdate) -> User:
    user = session.get(User, user_id)
    if not user or user.deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    updated = False
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
        updated = True
    if user_in.role is not None:
        user.role = user_in.role
        updated = True
    if user_in.password:
        user.hashed_password = pwd_context.hash(user_in.password)
        updated = True

    if updated:
        session.add(user)
        session.commit()
        session.refresh(user)
    return user


def soft_delete_user(session: Session, user_id: int) -> None:
    user = session.get(User, user_id)
    if not user or user.deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    user.deleted = True
    session.add(user)
    session.commit()


def list_users(session: Session, skip: int = 0, limit: int = 50) -> List[User]:
    return session.exec(select(User).offset(skip).limit(limit)).all()


# ----------------------------
# Products
# ----------------------------
def create_product(session: Session, p: ProductCreate) -> Product:
    existing = session.exec(select(Product).where(Product.sku == p.sku)).first()
    if existing:
        raise HTTPException(status_code=409, detail="SKU already exists")
    product = Product(**p.dict())
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


def list_products(
        session: Session,
        q: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        skip: int = 0,
        limit: int = 50,
) -> List[Product]:
    stmt = select(Product)
    if q:
        stmt = stmt.where(Product.name.contains(q) | Product.description.contains(q))
    if category:
        stmt = stmt.where(Product.category == category)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    return session.exec(stmt.offset(skip).limit(limit)).all()


def get_product(session: Session, product_id: int) -> Product:
    product = session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def update_product(session: Session, product_id: int, p_in: ProductUpdate) -> Product:
    product = session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    updated = False
    if p_in.name is not None:
        product.name = p_in.name
        updated = True
    if p_in.description is not None:
        product.description = p_in.description
        updated = True
    if p_in.price is not None:
        product.price = p_in.price
        updated = True
    if p_in.category is not None:
        product.category = p_in.category
        updated = True
    if p_in.stock is not None:
        product.stock = p_in.stock
        updated = True

    if updated:
        session.add(product)
        session.commit()
        session.refresh(product)
    return product


def delete_product(session: Session, product_id: int) -> None:
    product = session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    session.delete(product)
    session.commit()


# ----------------------------
# Orders
# ----------------------------
def create_order(session: Session, user_id: int, items: List[OrderItem]) -> Order:
    total = 0.0
    for it in items:
        prod = session.get(Product, it.product_id)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product {it.product_id} not found")
        if prod.stock < it.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for product {prod.sku}")
        total += prod.price * it.quantity

    order = Order(user_id=user_id, total=total)
    session.add(order)
    session.commit()
    session.refresh(order)

    # reduce stock
    for it in items:
        prod = session.get(Product, it.product_id)
        prod.stock -= it.quantity
        session.add(prod)

    session.commit()
    session.refresh(order)
    return order


def update_order_status(session: Session, order_id: int, status_value: str) -> Order:
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    allowed = {"pending", "confirmed", "shipped", "cancelled"}
    if status_value not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status, allowed: {sorted(allowed)}",
        )

    order.status = status_value
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


def delete_order(session: Session, order_id: int) -> None:
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    session.delete(order)
    session.commit()
