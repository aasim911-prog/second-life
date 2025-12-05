import asyncio
from repo.product_repo import ProductRepo
from services.product_service import ProductService
from models.supplier_model import Supplier
from constants import DB_NAME

async def main():
    repo = ProductRepo(DB_NAME)
    service = ProductService(repo)
    await repo.init_db()

    # Ensure supplier exists, create if not
    sup = await service.get_supplier_by_name("Patel Electronics Pvt. Ltd.")
    if not sup:
        print("Supplier not found — creating it now...")
        supplier = Supplier(
            supplier_id="patel-" + DB_NAME,
            name="Patel Electronics Pvt. Ltd.",
            contact_email="contact@patelelectronics.in",
            phone_number="+91-9876543210",
            address="B-42, Industrial Area, Sector 12, Gandhinagar, Gujarat, India - 382010",
            created_at="",
        )
        sup = await service.create_supplier(supplier)
        print("✅ Supplier created:", sup.name)

    sid = sup.supplier_id

    # Get all products
    prods = await service.get_all_products()
    if not prods:
        print("⚠️  No products found in DB.")
        return

    # Link every product to the supplier
    for p in prods:
        try:
            await service.link_product_supplier(p.product_id, sid)
            print(f"Linked {p.name} -> Patel Electronics Pvt. Ltd.")
        except Exception as e:
            print(f"Error linking {p.name}: {e}")

    print("✅ All products linked successfully!")

asyncio.run(main())
