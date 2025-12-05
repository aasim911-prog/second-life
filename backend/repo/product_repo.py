# backend/repo/product_repo.py
import aiosqlite
from typing import List, Optional, Tuple
from fastapi import HTTPException
from datetime import datetime
from models.product_model import Product
from models.supplier_model import Supplier
from constants import DB_NAME, PRODUCT_TABLE_NAME

SUPPLIER_TABLE = "suppliers"
PRODUCT_SUPPLIER_TABLE = "product_supplier"

class ProductRepo:
    def __init__(self, db_path: str = DB_NAME):
        self.db_path = db_path

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {PRODUCT_TABLE_NAME} (
                    product_id TEXT PRIMARY KEY,
                    name TEXT,
                    category TEXT,
                    brand TEXT,
                    model_number TEXT,
                    condition TEXT,
                    price TEXT,
                    original_price TEXT,
                    discount_percent TEXT,
                    warranty_period TEXT,
                    is_available TEXT,
                    added_at TEXT
                )
                """
            )
            await db.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {SUPPLIER_TABLE} (
                    supplier_id TEXT PRIMARY KEY,
                    name TEXT,
                    contact_email TEXT,
                    phone_number TEXT,
                    address TEXT,
                    created_at TEXT
                )
                """
            )
            await db.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {PRODUCT_SUPPLIER_TABLE} (
                    product_id TEXT,
                    supplier_id TEXT,
                    PRIMARY KEY (product_id, supplier_id),
                    FOREIGN KEY (product_id) REFERENCES {PRODUCT_TABLE_NAME}(product_id) ON DELETE CASCADE,
                    FOREIGN KEY (supplier_id) REFERENCES {SUPPLIER_TABLE}(supplier_id) ON DELETE CASCADE
                )
                """
            )

            # ensure added_at exists for older DBs
            cursor = await db.execute(f"PRAGMA table_info({PRODUCT_TABLE_NAME})")
            cols = await cursor.fetchall()
            col_names = [c[1] for c in cols]
            if "added_at" not in col_names:
                try:
                    await db.execute(f"ALTER TABLE {PRODUCT_TABLE_NAME} ADD COLUMN added_at TEXT")
                except Exception:
                    pass

            await db.commit()

    # ---------------- Product CRUD ----------------

    async def create_product(self, product: Product) -> Product:
        if isinstance(product, dict):
            product = Product(**product)
        if not getattr(product, "added_at", None):
            product.added_at = datetime.utcnow().isoformat()
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute(
                    f"""
                    INSERT INTO {PRODUCT_TABLE_NAME}
                    (product_id, name, category, brand, model_number, condition,
                     price, original_price, discount_percent, warranty_period, is_available, added_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        product.product_id,
                        product.name,
                        product.category,
                        product.brand,
                        product.model_number,
                        product.condition,
                        product.price,
                        product.original_price,
                        product.discount_percent,
                        product.warranty_period,
                        product.is_available,
                        product.added_at,
                    ),
                )
                await db.commit()
                return product
            except aiosqlite.IntegrityError:
                raise HTTPException(status_code=409, detail="Product already exists")

    async def get_all_products(self) -> List[Product]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(f"SELECT * FROM {PRODUCT_TABLE_NAME}")
            rows = await cursor.fetchall()
            products = [
                Product(
                    product_id=row[0],
                    name=row[1],
                    category=row[2],
                    brand=row[3],
                    model_number=row[4],
                    condition=row[5],
                    price=row[6],
                    original_price=row[7],
                    discount_percent=row[8],
                    warranty_period=row[9],
                    is_available=row[10],
                    added_at=row[11] if len(row) > 11 else None,
                )
                for row in rows
            ]
            return products

    async def get_product_by_availability(self, is_available: str) -> List[Product]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                f"""SELECT * FROM {PRODUCT_TABLE_NAME} WHERE is_available = ?""",
                (is_available,),
            )
            rows = await cursor.fetchall()
            return [
                Product(
                    product_id=row[0],
                    name=row[1],
                    category=row[2],
                    brand=row[3],
                    model_number=row[4],
                    condition=row[5],
                    price=row[6],
                    original_price=row[7],
                    discount_percent=row[8],
                    warranty_period=row[9],
                    is_available=row[10],
                    added_at=row[11] if len(row) > 11 else None,
                )
                for row in rows
            ]

    async def delete_product(self, product_id: str) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                f"""DELETE FROM {PRODUCT_TABLE_NAME} WHERE product_id = ?""",
                (product_id,),
            )
            await db.commit()
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Product not found")
            return True

    async def update_product(self, product_id: str, product: Product) -> Product:
        if isinstance(product, dict):
            product = Product(**product)
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                f"""
                UPDATE {PRODUCT_TABLE_NAME}
                SET name = ?,
                    category = ?,
                    brand = ?,
                    model_number = ?,
                    condition = ?,
                    price = ?,
                    original_price = ?,
                    discount_percent = ?,
                    warranty_period = ?,
                    is_available = ?,
                    added_at = ?
                WHERE product_id = ?
                """,
                (
                    product.name,
                    product.category,
                    product.brand,
                    product.model_number,
                    product.condition,
                    product.price,
                    product.original_price,
                    product.discount_percent,
                    product.warranty_period,
                    product.is_available,
                    product.added_at,
                    product_id,
                ),
            )
            await db.commit()
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Product not found")
            return product

    # -------------- analytics/aggregates --------------

    async def count_by_brand(self, brand: str) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""SELECT COUNT(1) FROM {PRODUCT_TABLE_NAME} WHERE LOWER(brand)=LOWER(?)""",
                (brand,),
            )
            row = await cur.fetchone()
            return int(row[0]) if row else 0

    async def count_available_products(self) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""SELECT COUNT(1) FROM {PRODUCT_TABLE_NAME} WHERE LOWER(is_available)='true'"""
            )
            row = await cur.fetchone()
            return int(row[0]) if row else 0

    async def count_available_refurbished(self) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""
                SELECT COUNT(1) FROM {PRODUCT_TABLE_NAME}
                WHERE LOWER(is_available)='true' AND LOWER(condition)='refurbished'
                """
            )
            row = await cur.fetchone()
            return int(row[0]) if row else 0

    async def average_discount(self) -> Optional[float]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""
                SELECT discount_percent FROM {PRODUCT_TABLE_NAME}
                WHERE discount_percent IS NOT NULL AND TRIM(discount_percent) <> ''
                """
            )
            rows = await cur.fetchall()
            nums = []
            for (s,) in rows:
                try:
                    nums.append(float(str(s).strip()))
                except Exception:
                    pass
            if not nums:
                return None
            return sum(nums) / len(nums)

    async def most_recent_product(self) -> Optional[Product]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""SELECT * FROM {PRODUCT_TABLE_NAME} WHERE added_at IS NOT NULL ORDER BY added_at DESC LIMIT 1"""
            )
            row = await cur.fetchone()
            if not row:
                return None
            return Product(
                product_id=row[0],
                name=row[1],
                category=row[2],
                brand=row[3],
                model_number=row[4],
                condition=row[5],
                price=row[6],
                original_price=row[7],
                discount_percent=row[8],
                warranty_period=row[9],
                is_available=row[10],
                added_at=row[11],
            )

    # -------------- Supplier CRUD / linking / reports --------------

    async def create_supplier(self, supplier: Supplier) -> Supplier:
        if isinstance(supplier, dict):
            supplier = Supplier(**supplier)
        if not supplier.created_at:
            supplier.created_at = datetime.utcnow().isoformat()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"""
                INSERT INTO {SUPPLIER_TABLE} (supplier_id, name, contact_email, phone_number, address, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    supplier.supplier_id,
                    supplier.name,
                    supplier.contact_email,
                    supplier.phone_number,
                    supplier.address,
                    supplier.created_at,
                ),
            )
            await db.commit()
            return supplier

    async def get_supplier_by_name(self, name: str) -> Optional[Supplier]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""SELECT * FROM {SUPPLIER_TABLE} WHERE LOWER(name)=LOWER(?) LIMIT 1""",
                (name,),
            )
            row = await cur.fetchone()
            if not row:
                return None
            return Supplier(
                supplier_id=row[0],
                name=row[1],
                contact_email=row[2],
                phone_number=row[3],
                address=row[4],
                created_at=row[5],
            )

    async def link_product_supplier(self, product_id: str, supplier_id: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"""INSERT OR IGNORE INTO {PRODUCT_SUPPLIER_TABLE} (product_id, supplier_id) VALUES (?, ?)""",
                (product_id, supplier_id),
            )
            await db.commit()

    async def count_products_per_supplier(self) -> List[Tuple[str, int]]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""
                SELECT s.name, COUNT(ps.product_id) as cnt
                FROM {SUPPLIER_TABLE} s
                LEFT JOIN {PRODUCT_SUPPLIER_TABLE} ps ON s.supplier_id = ps.supplier_id
                GROUP BY s.name
                ORDER BY cnt DESC
                """
            )
            rows = await cur.fetchall()
            return [(r[0], int(r[1])) for r in rows]

    async def top_supplier_by_category(self, category: str) -> Optional[Tuple[str, int]]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                f"""
                SELECT s.name, COUNT(*) as cnt
                FROM {PRODUCT_TABLE_NAME} p
                JOIN {PRODUCT_SUPPLIER_TABLE} ps ON p.product_id = ps.product_id
                JOIN {SUPPLIER_TABLE} s ON s.supplier_id = ps.supplier_id
                WHERE LOWER(p.category)=LOWER(?)
                GROUP BY s.name
                ORDER BY cnt DESC
                LIMIT 1
                """,
                (category,),
            )
            row = await cur.fetchone()
            return (row[0], int(row[1])) if row else None
