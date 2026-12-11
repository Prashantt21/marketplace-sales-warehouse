"""Load normalised rows into the warehouse with replace-by-date and an audit log."""
import sqlite3
import time
from collections import defaultdict
from pathlib import Path

from .normalize import read_file

SCHEMA = Path(__file__).resolve().parent.parent / "sql" / "schema_sqlite.sql"


def connect(db_path):
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA.read_text())
    return con


def seed_products(con, products):
    con.executemany("INSERT OR IGNORE INTO dim_product VALUES (?,?,?)",
                    [(p[0], p[1], p[2]) for p in products])
    rows = []
    for sku, _, _, asin, fsn, ean in products:
        rows += [(asin, "ASIN", sku), (fsn, "FSN", sku), (ean, "EAN", sku), (sku, "SKU", sku)]
    con.executemany("INSERT OR IGNORE INTO map_product_id VALUES (?,?,?)", rows)
    con.commit()


def resolve(con, product_id, cache):
    if product_id in cache:
        return cache[product_id]
    if product_id.startswith("SCI:"):  # EAN mangled to scientific notation: match leading digits
        digits = product_id[4:].rstrip("0")
        r = con.execute("SELECT master_sku FROM map_product_id WHERE id_type='EAN' AND external_id LIKE ?",
                        (digits + "%",)).fetchall()
        sku = r[0][0] if len(r) == 1 else None
    else:
        r = con.execute("SELECT master_sku FROM map_product_id WHERE external_id=?", (product_id,)).fetchone()
        sku = r[0] if r else None
    cache[product_id] = sku
    return sku


def load_file(con, path, marketplace):
    t0 = time.time()
    rows, unmapped, cache = [], 0, {}
    seen = set()
    for r in read_file(path, marketplace):
        sku = resolve(con, r["product_id"], cache)
        if sku is None:
            unmapped += 1
            continue
        key = (r["order_id"], sku)
        if key in seen:  # duplicate line from a re-export
            continue
        seen.add(key)
        rows.append((marketplace, r["order_id"], r["order_date"].isoformat(), sku, r["quantity"], float(r["amount"])))
    by_date = defaultdict(list)
    for row in rows:
        by_date[row[2]].append(row)
    with con:
        for d, batch in by_date.items():  # replace-by-date: reloading a day never double counts
            con.execute("DELETE FROM fact_sales WHERE marketplace=? AND order_date=?", (marketplace, d))
            con.executemany("INSERT INTO fact_sales VALUES (?,?,?,?,?,?)", batch)
        con.execute("INSERT INTO etl_audit_log(file_name, marketplace, rows_loaded, rows_unmapped, seconds) "
                    "VALUES (?,?,?,?,?)", (Path(path).name, marketplace, len(rows), unmapped, round(time.time() - t0, 3)))
    return len(rows), unmapped
