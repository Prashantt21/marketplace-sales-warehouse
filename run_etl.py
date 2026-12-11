"""Load every raw marketplace file into the warehouse, then print a summary."""
import argparse
import sys
from pathlib import Path

from etl.load import connect, load_file, seed_products
from generate_data import PRODUCTS


def main(raw, db):
    con = connect(db)
    seed_products(con, PRODUCTS)
    files = sorted(Path(raw).glob("*/*.csv"))
    if not files:
        sys.exit(f"No files in {raw}/. Run: python generate_data.py")
    total = unmapped = 0
    for f in files:
        n, u = load_file(con, f, f.parent.name)
        total += n
        unmapped += u
    print(f"Loaded {len(files)} files, {total} sales lines, {unmapped} unmapped lines into {db}")
    print("\nRevenue by marketplace:")
    for mkt, rev, units in con.execute(
            "SELECT marketplace, ROUND(SUM(amount)), SUM(quantity) FROM fact_sales GROUP BY 1 ORDER BY 2 DESC"):
        print(f"  {mkt:<10} Rs {rev:>12,.0f}   {units:>6} units")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--db", default="data/warehouse.db")
    a = ap.parse_args()
    main(a.raw, a.db)
