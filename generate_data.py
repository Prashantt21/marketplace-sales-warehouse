"""Generate synthetic, deliberately messy marketplace sales files.

Every marketplace exports sales in its own format: different headers, date styles,
product identifiers and quirks (Excel date serials, scientific-notation EANs,
blank lines above the header). This script recreates that mess with fake data so
the ETL can be demonstrated without any real company data.
"""
import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

PRODUCTS = [  # master_sku, name, mrp, asin, fsn, ean
    ("RC-LIP-001", "Matte Lipstick Ruby", 499, "B0LIP00001", "LSTFAKE0001", "8901111000001"),
    ("RC-LIP-002", "Matte Lipstick Nude", 499, "B0LIP00002", "LSTFAKE0002", "8901112000001"),
    ("RC-KAJ-001", "Smudge-proof Kajal", 249, "B0KAJ00001", "KAJFAKE0001", "8901113000001"),
    ("RC-FDN-001", "Liquid Foundation 30ml", 799, "B0FDN00001", "FDNFAKE0001", "8901114000001"),
    ("RC-SER-001", "Vitamin C Serum", 649, "B0SER00001", "SERFAKE0001", "8901115000001"),
    ("RC-SUN-001", "Sunscreen SPF50", 449, "B0SUN00001", "SUNFAKE0001", "8901116000001"),
    ("RC-NAI-001", "Nail Enamel Pack", 299, "B0NAI00001", "NAIFAKE0001", "8901117000001"),
    ("RC-MAS-001", "Volume Mascara", 399, "B0MAS00001", "MASFAKE0001", "8901118000001"),
]

# Each marketplace: (header row, which id it uses, date style, extra quirks)
FORMATS = {
    "amazon":    (["order-id", "purchase-date", "asin", "quantity", "item-price"], "asin", "iso", {}),
    "flipkart":  (["Order Id", "Order Date", "FSN", "Quantity", "Final Invoice Amount"], "fsn", "dmy", {}),
    "nykaa":     (["Order No", "Order Date", "EAN", "Qty", "Selling Price"], "ean_sci", "dmy", {"preamble": 2}),
    "myntra":    (["order_line_id", "created_on", "seller_sku_code", "quantity", "final_amount"], "sku", "serial", {}),
    "meesho":    (["Sub Order No", "Order Date", "SKU", "Quantity", "Price"], "sku_lower", "dmy", {}),
    "blinkit":   (["Order ID", "Date", "Item Code", "Units", "GMV"], "ean", "iso", {}),
    "instamart": (["ORDER_ID", "ORDER_DATE", "SKU_CODE", "QTY", "TOTAL"], "sku", "iso", {}),
    "zepto":     (["Order Id", "Order Date", "EAN Code", "Quantity", "Revenue"], "ean_sci", "dmy", {}),
    "shopify":   (["Name", "Created at", "Lineitem sku", "Lineitem quantity", "Total"], "sku", "iso_ts", {}),
}

EXCEL_EPOCH = date(1899, 12, 30)


def fmt_date(d, style):
    if style == "iso":
        return d.isoformat()
    if style == "dmy":
        return d.strftime("%d-%m-%Y")
    if style == "serial":
        return str((d - EXCEL_EPOCH).days)  # Excel serial number
    if style == "iso_ts":
        return f"{d.isoformat()} {random.randint(0, 23):02d}:{random.randint(0, 59):02d}:00 +0530"
    raise ValueError(style)


def product_id(p, kind):
    sku, _, _, asin, fsn, ean = p
    return {"asin": asin, "fsn": fsn, "ean": ean, "sku": sku, "sku_lower": sku.lower(),
            "ean_sci": f"{int(ean):.6E}"}[kind]  # 8.901235E+12: how Excel mangles long numbers


def main(days, out, seed):
    random.seed(seed)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    start = date(2026, 1, 1)
    n_files = 0
    for i in range(days):
        d = start + timedelta(days=i)
        for mkt, (header, id_kind, style, quirks) in FORMATS.items():
            path = out / mkt / f"{mkt}_{d:%Y%m%d}.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", newline="") as f:
                w = csv.writer(f)
                for _ in range(quirks.get("preamble", 0)):
                    w.writerow([f"{mkt.title()} seller report", "", "", "", ""])
                w.writerow(header)
                for j in range(random.randint(5, 25)):
                    p = random.choice(PRODUCTS)
                    qty = random.choices([1, 2, 3], [0.75, 0.2, 0.05])[0]
                    price = round(p[2] * qty * random.uniform(0.6, 0.95), 2)
                    w.writerow([f"{mkt[:3].upper()}-{d:%y%m%d}-{j:04d}", fmt_date(d, style),
                                product_id(p, id_kind), qty, price])
                if random.random() < 0.05:  # occasional duplicate line from re-exports
                    w.writerow([f"{mkt[:3].upper()}-{d:%y%m%d}-0000", fmt_date(d, style),
                                product_id(PRODUCTS[0], id_kind), 1, PRODUCTS[0][2]])
            n_files += 1
    print(f"Wrote {n_files} files for {days} days to {out}/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=31)
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    main(a.days, a.out, a.seed)
