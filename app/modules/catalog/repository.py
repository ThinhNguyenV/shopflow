from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models import Product
from app.modules.catalog.schemas import ProductCreate, ProductUpdate


class ProductRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Product]:
        return list(self.db.scalars(select(Product).order_by(Product.id)))

    def get(self, product_id: int) -> Product | None:
        return self.db.get(Product, product_id)

    def create(self, product_in: ProductCreate) -> Product:
        product = Product(**product_in.model_dump())
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def update(self, product: Product, product_in: ProductUpdate) -> Product:
        data = product_in.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(product, field, value)

        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def delete(self, product: Product) -> None:
        self.db.delete(product)
        self.db.commit()
