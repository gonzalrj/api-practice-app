from .db import engine
from .models import Product, User
from sqlmodel import Session, SQLModel


def seed():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        if s.exec("SELECT COUNT(*) FROM product").one()[0] == 0:
            s.add_all([
                Product(sku="SKU-001", name="Stainless Water Bowl", description="Durable bowl", price=14.99,
                        category="pet", stock=100),
                Product(sku="SKU-002", name="Hypoallergenic Dog Food 2kg", description="High protein", price=39.5,
                        category="food", stock=40),
                Product(sku="SKU-003", name="Nylon Leash", description="Strong, 1.5m", price=9.99, category="pet",
                        stock=200),
            ])
            s.commit()
        if s.exec("SELECT COUNT(*) FROM user").one()[0] == 0:
            s.add(User(email="alice@example.com", full_name="Alice Demo"))
            s.commit()
