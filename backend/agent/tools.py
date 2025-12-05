# backend/agent/tools.py
import json, re, difflib, uuid
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from models.product_model import Product
from models.supplier_model import Supplier
from repo.product_repo import ProductRepo
from services.product_service import ProductService
from constants import DB_NAME

repo = ProductRepo(DB_NAME)
product_service = ProductService(repo)

# ---------- Helpers ----------
def _to_dict(x: Any) -> Dict[str, Any]:
    if x is None:
        return {}
    if isinstance(x, dict):
        return x
    if hasattr(x, "dict"):
        return x.dict()
    if hasattr(x, "__dict__"):
        return vars(x)
    return {"value": x}

async def _all_products_list():
    await repo.init_db()
    return [_to_dict(p) for p in (await product_service.get_all_products() or [])]

def _normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

def _find_matches(products, name):
    name = _normalize(name)
    for p in products:
        if _normalize(p.get("name", "")) == name:
            return [p]
    for p in products:
        if name in _normalize(p.get("name", "")):
            return [p]
    return []

def _extract_pid(p):
    return str(p.get("product_id")) if p.get("product_id") else None

def _parse_warranty_period(text: str) -> Optional[timedelta]:
    if not text:
        return None
    t = text.strip().lower()
    m = re.match(r"(\d+(?:\.\d+)?)\s*(day|days|month|months|year|years)", t)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2)
    if unit.startswith("day"):
        return timedelta(days=int(val))
    if unit.startswith("month"):
        return timedelta(days=int(val * 30))
    if unit.startswith("year"):
        return timedelta(days=int(val * 365))
    return None

async def _distinct_categories() -> List[str]:
    prods = await _all_products_list()
    cats = sorted({(p.get("category") or "").strip() for p in prods if p.get("category")})
    return cats

# ---------- Product Tools ----------
async def fetch_all_products():
    prods = await _all_products_list()
    return {"status": "ok", "count": len(prods), "products": prods}

async def list_by_category(category: str):
    prods = await _all_products_list()
    f = [p for p in prods if _normalize(p.get("category")) == _normalize(category)]
    return {"status": "ok", "category": category, "count": len(f), "products": f}

async def list_by_condition(condition: str):
    prods = await _all_products_list()
    condition = condition.lower()
    valid_conditions = ["like new", "refurbished", "used", "used - good"]
    f = [p for p in prods if p.get("condition", "").lower() == condition]
    if not f and condition not in valid_conditions:
        for c in valid_conditions:
            if condition in c:
                f = [p for p in prods if p.get("condition", "").lower() == c]
                break
    return {"status": "ok", "condition": condition, "count": len(f), "products": f}

async def is_product_available(name: str):
    prods = await _all_products_list()
    for p in prods:
        if _normalize(p.get("name")) == _normalize(name):
            avail = p.get("is_available", "").lower() == "true"
            return {"status": "ok", "name": name, "available": avail}
    return {"status": "ok", "name": name, "available": False}

async def apply_discount(name: str, percent: str):
    try:
        pct = float(percent.strip().rstrip("%"))
    except:
        return {"status": "error", "message": "Invalid discount percent"}
    prods = await _all_products_list()
    match = _find_matches(prods, name)
    if not match:
        return {"status": "error", "message": f"Product {name} not found."}
    p = match[0]
    pid = _extract_pid(p)
    if not pid:
        return {"status": "error", "message": "Missing product ID."}
    try:
        old_price = float(p["price"])
    except:
        return {"status": "error", "message": "Invalid price"}
    new_price = round(old_price * (100 - pct) / 100, 2)
    p["price"] = str(new_price)
    obj = Product(**p)
    await product_service.update_product(pid, obj)
    return {"status": "ok", "old_price": old_price, "new_price": new_price}

async def remove_product(name: str):
    prods = await _all_products_list()
    match = _find_matches(prods, name)
    if not match:
        return {"status": "error", "message": f"{name} not found."}
    pid = _extract_pid(match[0])
    await product_service.delete_product(pid)
    return {"status": "ok", "message": f"{name} removed"}

# ---------- Analytics ----------
async def count_products_by_brand(brand: str):
    c = await product_service.count_by_brand(brand)
    return {"status": "ok", "brand": brand, "count": c}

async def count_total_available_and_refurbished():
    total = await product_service.count_available_products()
    ref = await product_service.count_available_refurbished()
    return {"status": "ok", "available_total": total, "available_refurbished": ref}

async def average_discount_across_all():
    avg = await product_service.average_discount()
    return {"status": "ok", "average_discount_percent": round(avg, 2) if avg else None}

async def most_recent_product():
    p = await product_service.most_recent_product()
    return {"status": "ok", "most_recent": _to_dict(p)} if p else {"status": "error", "message": "No product has 'added_at' set."}

async def list_expired_warranty():
    now = datetime.utcnow()
    expired = []
    for p in await _all_products_list():
        if not p.get("added_at") or not p.get("warranty_period"):
            continue
        try:
            added = datetime.fromisoformat(p["added_at"])
        except:
            continue
        delta = _parse_warranty_period(p["warranty_period"])
        if not delta:
            continue
        expiry = added + delta
        if expiry < now:
            p["warranty_expires_at"] = expiry.isoformat()
            expired.append(p)
    return {"status": "ok", "count": len(expired), "products": expired}

async def brand_with_most_refurbished():
    prods = await _all_products_list()
    brands = {}
    for p in prods:
        if p.get("condition", "").lower() == "refurbished":
            b = p.get("brand", "Unknown")
            brands[b] = brands.get(b, 0) + 1
    if not brands:
        return {"status": "error", "message": "No refurbished products found."}
    top = max(brands.items(), key=lambda x: x[1])
    return {"status": "ok", "brand": top[0], "count": top[1]}

# ---------- Suppliers ----------
async def add_supplier(text: str):
    pairs = re.findall(r'(\b[\w\-\s]+\b)\s*[:=]\s*["\']?([^,"\']+)["\']?', text)
    d = {k.strip(): v.strip() for k, v in pairs}
    if "name" not in d:
        return {"status": "error", "message": "Missing supplier name."}
    d["supplier_id"] = str(uuid.uuid4())
    obj = Supplier(
        supplier_id=d["supplier_id"],
        name=d["name"],
        contact_email=d.get("contact_email"),
        phone_number=d.get("phone"),
        address=d.get("address"),
        created_at=datetime.utcnow().isoformat(),
    )
    await repo.init_db()
    created = await product_service.create_supplier(obj)
    return {"status": "ok", "supplier": _to_dict(created)}

async def link_product_to_supplier(product_name: str, supplier_name: str):
    prods = await _all_products_list()
    match = _find_matches(prods, product_name)
    if not match:
        return {"status": "error", "message": f"{product_name} not found."}
    pid = _extract_pid(match[0])
    sup = await product_service.get_supplier_by_name(supplier_name)
    if not sup:
        return {"status": "error", "message": f"{supplier_name} not found. Please add supplier first."}
    await product_service.link_product_supplier(pid, sup.supplier_id)
    return {"status": "ok", "linked": {"product": product_name, "supplier": supplier_name}}

async def count_products_per_supplier():
    rows = await product_service.count_products_per_supplier()
    return {"status": "ok", "suppliers": [{"supplier": r[0], "count": r[1]} for r in rows]}

async def top_supplier_by_category(category: str):
    row = await product_service.top_supplier_by_category(category)
    if row:
        return {"status": "ok", "category": category, "supplier": row[0], "count": row[1]}
    cats = {c.lower(): c for c in [p.get("category", "") for p in await _all_products_list()]}
    if category.lower() in cats:
        matched = cats[category.lower()]
        row2 = await product_service.top_supplier_by_category(matched)
        if row2:
            return {"status": "ok", "category": matched, "supplier": row2[0], "count": row2[1]}
    return {"status": "ok", "message": f"No data for category {category}."}
