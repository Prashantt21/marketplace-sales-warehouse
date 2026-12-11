import sqlite3
from datetime import date

from etl.load import connect, load_file, seed_products
from etl.normalize import clean_product_id, map_header, parse_date
from generate_data import PRODUCTS


def test_dates_in_every_format():
    assert parse_date("2026-01-05") == date(2026, 1, 5)
    assert parse_date("05-01-2026") == date(2026, 1, 5)
    assert parse_date("46027") == date(2026, 1, 5)  # Excel serial
    assert parse_date("2026-01-05 13:20:00 +0530") == date(2026, 1, 5)


def test_header_aliases():
    assert map_header(["Order No", "Order Date", "EAN", "Qty", "Selling Price"]) is not None
    assert map_header(["Nykaa seller report", "", "", "", ""]) is None


def test_scientific_notation_ean_is_flagged():
    assert clean_product_id("8.901235E+12").startswith("SCI:")


def test_reload_does_not_double_count(tmp_path):
    f = tmp_path / "amazon_20260101.csv"
    f.write_text("order-id,purchase-date,asin,quantity,item-price\nA1,2026-01-01,B0LIP00001,2,800\n")
    con = connect(str(tmp_path / "w.db"))
    seed_products(con, PRODUCTS)
    load_file(con, f, "amazon")
    load_file(con, f, "amazon")
    assert con.execute("SELECT COUNT(*), SUM(quantity) FROM fact_sales").fetchone() == (1, 2)
