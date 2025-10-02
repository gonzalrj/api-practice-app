# app/main.py
from datetime import timedelta
from typing import List, Optional

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Body,
    Query,
    Response,
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session

from .db import init_db, get_session
from .crud import (
    create_user,
    get_user,
    list_users,
    create_product,
    list_products,
    get_product,
    create_order,
    authenticate_user,
    update_user,
    soft_delete_user,
    update_product,
    delete_product,
    update_order_status,
    delete_order,
)
from .models import (
    UserCreate,
    ProductCreate,
    OrderItem,
    UserUpdate,
    ProductUpdate,
)
from .deps import require_api_key, api_version, rate_limiter
from .seed import seed
from .auth import create_access_token, get_current_user
from .config import settings
from pydantic import BaseModel, EmailStr


# Small response/request models for docs clarity
class Token(BaseModel):
    access_token: str
    token_type: str


class UserRead(BaseModel):
    id: Optional[int] = None
    email: EmailStr
    full_name: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    status: str


app = FastAPI(
    title="API-Practice",
    version="1.0.0",
    description="Practice API for CRUD, headers, files, rate-limits, and JWT auth",
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    seed()


# --------------------
# Auth (JWT)
# --------------------
@app.post("/token", response_model=Token, tags=["auth"], summary="Login For Access Token")
def login_for_access_token(
        form_data: OAuth2PasswordRequestForm = Depends(),
        session: Session = Depends(get_session),
):
    """Exchange username (email) and password for a JWT access token."""
    user = authenticate_user(session, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.email}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/v1/me", response_model=UserRead, tags=["auth"], summary="Read Users Me")
def read_users_me(current_user=Depends(get_current_user)):
    """Return the current authenticated user (requires Bearer token)."""
    return {"id": current_user.id, "email": current_user.email, "full_name": current_user.full_name}


# --------------------
# Users
# --------------------
@app.post(
    "/v1/users",
    status_code=201,
    response_model=dict,
    dependencies=[Depends(rate_limiter)],
    tags=["users"],
    summary="Create user",
)
def api_create_user(
        payload: UserCreate,
        _: str = Depends(require_api_key),
        _accept_version: str = Depends(api_version),
        session: Session = Depends(get_session),
):
    """Create a user (requires X-API-Key). Returns id and email."""
    user = create_user(session, payload)
    return {"id": user.id, "email": user.email}


@app.get(
    "/v1/users/{user_id}",
    response_model=UserRead,
    dependencies=[Depends(rate_limiter)],
    tags=["users"],
    summary="Get user by id",
)
def api_get_user(
        user_id: int,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    user = get_user(session, user_id)
    return {"id": user.id, "email": user.email, "full_name": user.full_name}


@app.get(
    "/v1/users",
    response_model=List[UserRead],
    dependencies=[Depends(rate_limiter)],
    tags=["users"],
    summary="List users",
)
def api_list_users(
        skip: int = 0,
        limit: int = 50,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    users = list_users(session, skip=skip, limit=limit)
    return [{"id": u.id, "email": u.email, "full_name": u.full_name} for u in users]


@app.put("/v1/users/{user_id}", tags=["users"], dependencies=[Depends(rate_limiter)], summary="Update user")
def api_update_user(
        user_id: int,
        payload: UserUpdate,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    """Partial update of a user (full_name, password, role)."""
    user = update_user(session, user_id, payload)
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role}


@app.delete(
    "/v1/users/{user_id}",
    tags=["users"],
    status_code=204,
    dependencies=[Depends(rate_limiter)],
    summary="Soft delete user",
)
def api_delete_user(user_id: int, _: str = Depends(require_api_key), session: Session = Depends(get_session)):
    """Soft-delete a user (sets deleted=True)."""
    soft_delete_user(session, user_id)
    return Response(status_code=204)


# --------------------
# Products
# --------------------
@app.post(
    "/v1/products",
    status_code=201,
    dependencies=[Depends(rate_limiter)],
    tags=["products"],
    summary="Create product",
)
def api_create_product(
        payload: ProductCreate,
        _: str = Depends(require_api_key),
        _accept_version: str = Depends(api_version),
        session: Session = Depends(get_session),
):
    p = create_product(session, payload)
    return {"id": p.id, "sku": p.sku}


@app.get(
    "/v1/products",
    dependencies=[Depends(rate_limiter)],
    tags=["products"],
    summary="List products",
)
def api_list_products(
        q: Optional[str] = Query(None),
        category: Optional[str] = Query(None),
        min_price: Optional[float] = Query(None),
        max_price: Optional[float] = Query(None),
        page: int = 1,
        per_page: int = 20,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    skip = (page - 1) * per_page
    items = list_products(
        session,
        q=q,
        category=category,
        min_price=min_price,
        max_price=max_price,
        skip=skip,
        limit=per_page,
    )
    total = len(items)
    return {"page": page, "per_page": per_page, "items": items, "total": total}


@app.get("/v1/products/{product_id}", dependencies=[Depends(rate_limiter)], tags=["products"], summary="Get product")
def api_get_product(
        product_id: int,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    p = get_product(session, product_id)
    return p


@app.put("/v1/products/{product_id}", tags=["products"], dependencies=[Depends(rate_limiter)], summary="Update product")
def api_update_product(
        product_id: int,
        payload: ProductUpdate,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    p = update_product(session, product_id, payload)
    return {"id": p.id, "sku": p.sku, "name": p.name, "price": p.price, "stock": p.stock}


@app.delete(
    "/v1/products/{product_id}",
    tags=["products"],
    status_code=204,
    dependencies=[Depends(rate_limiter)],
    summary="Delete product",
)
def api_delete_product(product_id: int, _: str = Depends(require_api_key), session: Session = Depends(get_session)):
    delete_product(session, product_id)
    return Response(status_code=204)


# --------------------
# Orders
# --------------------
@app.post(
    "/v1/users/{user_id}/orders",
    status_code=201,
    dependencies=[Depends(rate_limiter)],
    tags=["orders"],
    summary="Create order for user",
)
def api_create_order(
        user_id: int,
        items: List[OrderItem] = Body(...),
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    # ensure user exists
    get_user(session, user_id)
    order = create_order(session, user_id, items)
    return {"order_id": order.id, "total": order.total, "status": order.status}


@app.put("/v1/orders/{order_id}/status", tags=["orders"], dependencies=[Depends(rate_limiter)],
         summary="Update order status")
def api_update_order_status(
        order_id: int,
        payload: OrderStatusUpdate,
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    order = update_order_status(session, order_id, payload.status)
    return {"order_id": order.id, "status": order.status, "total": order.total}


@app.delete(
    "/v1/orders/{order_id}",
    tags=["orders"],
    status_code=204,
    dependencies=[Depends(rate_limiter)],
    summary="Delete order",
)
def api_delete_order(order_id: int, _: str = Depends(require_api_key), session: Session = Depends(get_session)):
    delete_order(session, order_id)
    return Response(status_code=204)


# --------------------
# Bulk CSV upload (products)
# --------------------
@app.post(
    "/v1/products/bulk-upload",
    status_code=201,
    dependencies=[Depends(rate_limiter)],
    tags=["products"],
    summary="Bulk upload products (CSV)",
)
async def bulk_upload_products(
        file: UploadFile = File(...),
        _: str = Depends(require_api_key),
        session: Session = Depends(get_session),
):
    content = (await file.read()).decode()
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    created = []
    for idx, ln in enumerate(lines):
        parts = ln.split(",")
        if len(parts) < 4:
            continue
        sku, name = parts[0].strip(), parts[1].strip()
        try:
            price = float(parts[2].strip())
            stock = int(parts[3].strip())
        except ValueError:
            continue
        try:
            p = create_product(session, ProductCreate(sku=sku, name=name, price=price, stock=stock))
            created.append({"sku": p.sku, "id": p.id})
        except HTTPException:
            # skip duplicates or domain errors
            continue
    return {"created": created}


# --------------------
# Meta
# --------------------
@app.get("/version", tags=["meta"], summary="Server version")
def get_version(accept_version: str = Depends(api_version), _: str = Depends(require_api_key)):
    return {"api_version_header": accept_version, "server_version": "1.0.0"}


@app.get("/", tags=["meta"], summary="Root")
def root():
    return {"ok": True, "docs": "/docs"}
