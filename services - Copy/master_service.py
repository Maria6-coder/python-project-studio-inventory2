"""Categories, suppliers and products."""
from services.data_service import now


def text(value, label):
    value = str(value).strip()
    if not value:
        raise ValueError(f"{label} is required")
    return value


def number(value, label, kind=float):
    try:
        result = kind(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number")
    if not 0 <= result < float("inf"):
        raise ValueError(f"{label} must be zero or more")
    return result


def clean(db, field, value):
    if field in ("purchase_price", "selling_price"):
        return number(value, field)
    if field in ("quantity", "reorder_level"):
        return number(value, field, int)
    if field in ("category_id", "supplier_id"):
        value = number(value, field, int)
        db.get("categories" if field == "category_id" else "suppliers", value)
        return value
    return text(value, field)


def add(db, table, values):
    values = {k: clean(db, k, v) for k, v in values.items()}
    if table == "categories" and any(
            r["category_name"].lower() == values["category_name"].lower() for r in db.all(table)):
        raise ValueError("Category already exists")
    if table == "products":
        values["created_at"] = now()
    row = db.insert(table, **values)
    if table == "products" and row["quantity"]:
        db.insert("stock_movements", product_id=row["product_id"], movement_type="IN",
                  quantity=row["quantity"], reference_id="OPENING", movement_date=now(),
                  remarks="Opening stock")
    db.save()
    return row


def update(db, table, record_id, changes):
    row = db.get(table, record_id)
    # Validate everything first so a bad value changes nothing. Blank = keep old value.
    changes = {k: clean(db, k, v) for k, v in changes.items() if str(v).strip()}
    row.update(changes)
    db.save()
    return row


def delete(db, table, record_id):
    row = db.get(table, record_id)
    if table == "categories" and db.where("products", category_id=record_id):
        raise ValueError("Category has products; cannot delete")
    if table == "suppliers" and (db.where("products", supplier_id=record_id)
                                 or db.where("purchases", supplier_id=record_id)):
        raise ValueError("Supplier is referenced by records; cannot delete")
    if table == "products":
        history = db.where("stock_movements", product_id=record_id)
        if (db.where("purchase_items", product_id=record_id)
                or db.where("sale_items", product_id=record_id)
                or any(m["reference_id"] != "OPENING" for m in history)):
            raise ValueError("Product has transaction history; cannot delete")
        for movement in history:
            db.all("stock_movements").remove(movement)
    db.all(table).remove(row)
    db.save()


def search(db, table, term):
    """Match by exact ID or part of the name."""
    singular = {"categories": "category", "suppliers": "supplier", "products": "product"}[table]
    term = term.strip().lower()
    if term.isdigit():
        return db.where(table, **{f"{singular}_id": int(term)})
    return [r for r in db.all(table) if term in r[f"{singular}_name"].lower()]
