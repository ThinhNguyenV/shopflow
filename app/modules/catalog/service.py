from typing import Protocol

from app.modules.catalog.models import Product
from app.modules.catalog.schemas import ProductCreate, ProductUpdate


class ProductNotFoundError(Exception):
    pass


class ProductRepositoryProtocol(Protocol):
    def list(self) -> list[Product]:
        ...

    def get(self, product_id: int) -> Product | None:
        ...

    def create(self, product_in: ProductCreate) -> Product:
        ...

    def update(self, product: Product, product_in: ProductUpdate) -> Product:
        ...

    def delete(self, product: Product) -> None:
        ...


class ProductService:
    def __init__(self, repository: ProductRepositoryProtocol) -> None:
        self.repository = repository

    def list_products(self) -> list[Product]:
        return self.repository.list()

    def get_product(self, product_id: int) -> Product:
        product = self.repository.get(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product {product_id} was not found.")
        return product

    def create_product(self, product_in: ProductCreate) -> Product:
        return self.repository.create(product_in)

    def update_product(self, product_id: int, product_in: ProductUpdate) -> Product:
        product = self.get_product(product_id)
        return self.repository.update(product, product_in)

    def delete_product(self, product_id: int) -> None:
        product = self.get_product(product_id)
        self.repository.delete(product)
