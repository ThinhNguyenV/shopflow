import pytest

from app.modules.catalog.models import Product
from app.modules.catalog.schemas import ProductCreate, ProductUpdate
from app.modules.catalog.service import ProductNotFoundError, ProductService


class FakeProductRepository:
    def __init__(self) -> None:
        self.products: dict[int, Product] = {}
        self.next_id = 1

    def list(self) -> list[Product]:
        return list(self.products.values())

    def get(self, product_id: int) -> Product | None:
        return self.products.get(product_id)

    def create(self, product_in: ProductCreate) -> Product:
        product = Product(id=self.next_id, **product_in.model_dump())
        self.products[product.id] = product
        self.next_id += 1
        return product

    def update(self, product: Product, product_in: ProductUpdate) -> Product:
        data = product_in.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(product, field, value)
        return product

    def delete(self, product: Product) -> None:
        del self.products[product.id]


def test_create_and_list_products_without_web_server() -> None:
    service = ProductService(FakeProductRepository())

    product = service.create_product(
        ProductCreate(name="Keyboard", description="Mechanical keyboard", price=120)
    )

    assert product.id == 1
    assert service.list_products() == [product]


def test_update_product_without_database() -> None:
    service = ProductService(FakeProductRepository())
    product = service.create_product(ProductCreate(name="Mouse", price=40))

    updated = service.update_product(product.id, ProductUpdate(price=35, in_stock=False))

    assert updated.price == 35
    assert updated.in_stock is False


def test_get_missing_product_raises_domain_error() -> None:
    service = ProductService(FakeProductRepository())

    with pytest.raises(ProductNotFoundError):
        service.get_product(999)
