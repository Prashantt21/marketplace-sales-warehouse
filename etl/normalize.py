"""Turn one messy marketplace file into clean, standard rows."""
import csv
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

# Every header any marketplace uses, mapped to one standard column name.
ALIASES = {
    "order_id": {"order id", "order no", "order line id", "sub order no", "name"},
    "order_date": {"purchase date", "order date", "created on", "date", "created at"},
    "product_id": {"asin", "fsn", "ean", "seller sku code", "sku", "item code", "sku code",
                   "ean code", "lineitem sku"},
    "quantity": {"quantity", "qty", "units", "lineitem quantity"},
    "amount": {"item price", "final invoice amount", "selling price", "final amount", "price",
               "gmv", "total", "revenue"},
}
REQUIRED = set(ALIASES)
EXCEL_EPOCH = date(1899, 12, 30)


def _key(h):
    """'Order_ID', 'order-id' and ' Order  Id ' all become 'order id'."""
    return re.sub(r"[\s_\-]+", " ", h.strip().lower()).strip()


def map_header(row):
    """Return {standard_name: column_index} if this row looks like a header, else None."""
    found = {}
    for i, cell in enumerate(row):
        for std, names in ALIASES.items():
            if _key(cell) in names:
                found[std] = i
    return found if REQUIRED <= set(found) else None


def parse_date(value):
    v = value.strip()
    if re.fullmatch(r"\d{5}(\.0+)?", v):  # Excel serial
        return EXCEL_EPOCH + timedelta(days=int(float(v)))
    v = v[:10] if re.match(r"\d{4}-\d{2}-\d{2}", v) else v
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unrecognised date: {value!r}")


def clean_product_id(value):
    """Undo Excel damage: '8.901235E+12' style EANs lose digits, so flag them for fuzzy lookup."""
    v = value.strip()
    if re.fullmatch(r"\d(\.\d+)?E\+\d+", v, re.I):
        return "SCI:" + str(int(Decimal(v)))  # rounded value, resolved against EAN prefixes later
    return v.upper()


def parse_amount(value):
    try:
        return Decimal(value.replace(",", "").replace("₹", "").strip() or "0")
    except InvalidOperation:
        raise ValueError(f"Bad amount: {value!r}")


def read_file(path, marketplace):
    """Yield standard dicts; skips preamble lines by auto-detecting the header row."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    cols = None
    for idx, row in enumerate(rows[:10]):
        cols = map_header(row)
        if cols:
            break
    if not cols:
        raise ValueError(f"No recognisable header in {path}")
    for row in rows[idx + 1:]:
        if not any(c.strip() for c in row):
            continue
        yield {
            "marketplace": marketplace,
            "order_id": row[cols["order_id"]].strip(),
            "order_date": parse_date(row[cols["order_date"]]),
            "product_id": clean_product_id(row[cols["product_id"]]),
            "quantity": int(float(row[cols["quantity"]])),
            "amount": parse_amount(row[cols["amount"]]),
        }
