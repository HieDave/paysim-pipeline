"""
See what's in the finished tables.

    python look.py                 list all tables
    python look.py dim_hour        columns, types and 5 example rows
"""
import sys
import duckdb

con = duckdb.connect("warehouse/paysim.duckdb", read_only=True)
con.sql("SET search_path = 'main_marts'")
tables = [t[0] for t in con.execute(
    "select table_name from information_schema.tables "
    "where table_schema = 'main_marts' order by 1").fetchall()]

if len(sys.argv) < 2:
    print("Tables:")
    for t in tables:
        rows = con.execute(f"select count(*) from {t}").fetchone()[0]
        print(f"  {t:<24}{rows:>12,} rows")
    print("\nTo see one:  python look.py dim_hour")
    sys.exit()

name = sys.argv[1]
if name not in tables:
    sys.exit(f"No table called '{name}'. Choose from: {', '.join(tables)}")

columns = con.execute(f"describe {name}").fetchall()
samples = con.execute(f"select * from {name} limit 5").fetchall()

print(f"\n{name}\n")
print(f"  {'column':<30}{'type':<16}examples")
print(f"  {'-' * 28}  {'-' * 14}  {'-' * 40}")
for i, col in enumerate(columns):
    examples = list(dict.fromkeys(str(row[i]) for row in samples))[:3]
    print(f"  {col[0]:<30}{col[1]:<16}{', '.join(examples)}")