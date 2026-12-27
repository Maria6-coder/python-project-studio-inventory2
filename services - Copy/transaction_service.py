"""Purchases, sales and stock. Every stock change creates a movement."""
from services.data_service import now
from services.master_service import number, text


def move(db, product, change, kind, reference, remarks):
    product["quantity"] += change
    db.insert("stock_movements", product_id=product["product_id"], movement_type=kind,
              quantity=change if kind == "ADJUSTMENT" else abs(change),
              reference_id=reference, movement_date=now(), remarks=remarks)


def check_items(db, items):
    """items = [(product_id, quantity, price)]; validated before anything changes."""
    if not items:
        raise ValueError("Add at least one product")
    checked = []
    for product_id, qty, price in items:
        product = db.get("products", product_id)
        qty = number(qty, "quantity", int)
        if qty == 0:
            raise ValueError("Quantity must be more than zero")
        checked.append((product, qty, number(price, "price")))
    return checked


def create_purchase(db, supplier_id, items):
    db.get("suppliers", supplier_id)
    checked = check_items(db, items)
    purchase = db.insert("purchases", supplier_id=supplier_id, purchase_date=now(),
                         total_amount=round(sum(q * c for _, q, c in checked), 2),
                         status="CONFIRMED")
    pid = purchase["purchase_id"]
    for product, qty, cost in checked:
        db.insert("purchase_items", purchase_id=pid, product_id=product["product_id"],
                  quantity=qty, unit_cost=cost, subtotal=round(qty * cost, 2))
        move(db, product, qty, "IN", f"PUR-{pid}", "Purchase")
    db.save()
    return purchase


def create_sale(db, customer, items):
    """items = [(product_id, quantity)]; price is the product's selling price."""
    customer = text(customer, "Customer name")
    checked = check_items(db, [(i, q, db.get("products", i)["selling_price"]) for i, q in items])
    needed = {}
    for product, qty, _ in checked:
        needed[product["product_id"]] = needed.get(product["product_id"], 0) + qty
    for product_id, qty in needed.items():
        stock = db.get("products", product_id)["quantity"]
        if qty > stock:
            raise ValueError(f"Insufficient stock for product {product_id}: only {stock}")
    sale = db.insert("sales", customer_name=customer, sale_date=now(),
                     total_amount=round(sum(q * p for _, q, p in checked), 2))
    sid = sale["sale_id"]
    for product, qty, price in checked:
        db.insert("sale_items", sale_id=sid, product_id=product["product_id"],
                  quantity=qty, unit_price=price, subtotal=round(qty * price, 2))
        move(db, product, -qty, "OUT", f"SAL-{sid}", "Sale")
    db.save()
    return sale


def adjust_stock(db, product_id, new_quantity, reason):
    product = db.get("products", product_id)
    new_quantity = number(new_quantity, "quantity", int)
    reason = text(reason, "Reason")
    if new_quantity == product["quantity"]:
        raise ValueError("Quantity is unchanged")
    move(db, product, new_quantity - product["quantity"], "ADJUSTMENT", "MANUAL", reason)
    db.save()
