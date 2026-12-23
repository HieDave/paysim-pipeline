import sys
import duckdb

path = sys.argv[1]
sql = open(path, encoding="utf-8-sig").read()
if not sql.strip():
    sys.exit(f"{path} is empty. Paste your query into it, save it, and run this again.")

con = duckdb.connect("warehouse/paysim.duckdb", read_only=True)
con.sql("SET search_path = 'main_marts'")
result = con.sql(sql)
if result is None:
    sys.exit(f"{path} has no SELECT query in it.")
result.show(max_rows=50, max_width=200)