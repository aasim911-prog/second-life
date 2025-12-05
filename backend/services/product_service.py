# backend/services/product_service.py
from typing import List, Optional, Tuple
from fastapi import HTTPException
from models.product_model import Product
from models.supplier_model import Supplier
from repo.product_repo import ProductRepo

class ProductService:
    def __init__(self, repo: ProductRepo):
        self.repo = repo

    async def create_product(self, product: Product) -> Product:
        await self.repo.init_db()
        return await self.repo.create_product(product)

    async def get_all_products(self) -> List[Product]:
        await self.repo.init_db()
        return await self.repo.get_all_products()

    async def get_product_by_availability(self, is_available: str) -> List[Product]:
        await self.repo.init_db()
        return await self.repo.get_product_by_availability(is_available)

    async def delete_product(self, product_id: str) -> bool:
        await self.repo.init_db()
        return await self.repo.delete_product(product_id)

    async def update_product(self, product_id: str, product: Product) -> Product:
        await self.repo.init_db()
        updated = await self.repo.update_product(product_id, product)
        if not updated:
            raise HTTPException(status_code=404, detail="Product not found to update")
        return updated

    # analytics helpers
    async def count_by_brand(self, brand: str) -> int:
        await self.repo.init_db()
        return await self.repo.count_by_brand(brand)

    async def count_available_products(self) -> int:
        await self.repo.init_db()
        return await self.repo.count_available_products()

    async def count_available_refurbished(self) -> int:
        await self.repo.init_db()
        return await self.repo.count_available_refurbished()

    async def average_discount(self) -> Optional[float]:
        await self.repo.init_db()
        return await self.repo.average_discount()

    async def most_recent_product(self) -> Optional[Product]:
        await self.repo.init_db()
        return await self.repo.most_recent_product()

    # supplier ops
    async def create_supplier(self, supplier: Supplier) -> Supplier:
        await self.repo.init_db()
        return await self.repo.create_supplier(supplier)

    async def get_supplier_by_name(self, name: str) -> Optional[Supplier]:
        await self.repo.init_db()
        return await self.repo.get_supplier_by_name(name)

    async def link_product_supplier(self, product_id: str, supplier_id: str) -> None:
        await self.repo.init_db()
        return await self.repo.link_product_supplier(product_id, supplier_id)

    async def count_products_per_supplier(self):
        await self.repo.init_db()
        return await self.repo.count_products_per_supplier()

    async def top_supplier_by_category(self, category: str):
        await self.repo.init_db()
        return await self.repo.top_supplier_by_category(category)
