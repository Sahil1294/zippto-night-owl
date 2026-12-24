"""Run the cleaning SQL and the 12 questions. Usage: python src/build.py"""
import glob
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"


def connect():
    files = sorted(glob.glob(str(RAW / "orders*.csv*")))
    if not files:
        raise SystemExit("Put orders.csv (or the orders_part files) in data/raw/")
    con = duckdb.connect()
    con.execute(f"CREATE TABLE raw_orders AS SELECT * FROM read_csv({files!r}, all_varchar=true, header=true)")
    for name, f in [("raw_stores", "stores"), ("raw_rider_cost", "cost_rider_by_hour"),
                    ("raw_experiment", "experiment_assignment"), ("raw_customers", "customers")]:
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv('{RAW / (f + '.csv')}', all_varchar=true, header=true)")
    con.execute((ROOT / "sql" / "01_clean.sql").read_text())
    return con


def issue_log(con):
    q = lambda s: con.execute(s).fetchone()[0]
    raw, ded = q("SELECT count(*) FROM typed"), q("SELECT count(*) FROM deduped")
    clean = q("SELECT count(*) FROM clean_rows")
    rows = [
        ("Duplicate order rows (same order_id)", raw - ded, "Keep one row per order_id", raw, ded),
        ("Test orders (is_test, customer C_TEST_QA, GMV 1)", ded - clean, "Removed", ded, clean),
        ("Refunds stored as negative rows", q("SELECT count(*) FROM clean_rows WHERE status='REFUNDED'"),
         "Moved to a refunds table, joined to the original order", clean,
         clean - q("SELECT count(*) FROM clean_rows WHERE status='REFUNDED'")),
        ("Cancelled orders", q("SELECT count(*) FROM clean_rows WHERE status='CANCELLED'"), "Excluded",
         clean - q("SELECT count(*) FROM clean_rows WHERE status='REFUNDED'"), q("SELECT count(*) FROM orders")),
        ("UTC timestamps mixed with IST (legacy_pos)", q("SELECT count(*) FROM typed WHERE was_utc"),
         "Added 5h30m before any date or hour logic", raw, raw),
        ("Non-standard city spellings", q("""SELECT count(*) FROM raw_orders
             WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')"""),
         "City taken from the store master (13 spellings to 4)", raw, raw),
    ]
    return pd.DataFrame(rows, columns=["issue", "rows_affected", "fix", "rows_before", "rows_after"])


def questions(con):
    sql = (ROOT / "sql" / "02_questions.sql").read_text()
    out = []
    for block in [b for b in sql.split(";") if b.strip()]:
        lines = block.strip().splitlines()
        title = next(l for l in lines if l.startswith("-- Q"))[3:]
        query = "\n".join(l for l in lines if not l.startswith("--"))
        out.append((title, query, con.execute(query).df()))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    con = connect()
    log = issue_log(con)
    log.to_csv(OUT / "issue_log.csv", index=False)
    print(log.to_string(index=False))
    md = ["# Answer table\n"]
    for title, query, df in questions(con):
        print("\n##", title)
        print(df.to_string(index=False))
        header = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns)
        body = "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in df.astype(object).values)
        md.append(f"## {title}\n\n{header}\n{body}\n\n```sql\n{query};\n```\n")
    (ROOT / "report" / "ANSWERS.md").write_text("\n".join(md))
    for t in ["orders", "store_nights"]:
        con.execute(f"COPY {t} TO '{OUT / (t + '.parquet')}' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"COPY raw_experiment TO '{OUT / 'assignment.parquet'}' (FORMAT parquet)")
