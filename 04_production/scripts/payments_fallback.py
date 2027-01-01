"""4.4 - FALLBACK payment-status path.

Reads the Paid flag on the tickets table - best-effort only: 850 rows are
'unknown' and 3167 contradict the payments table (3.4c). If the payments table
is unreadable (primary task failed), this still gives SOME answer.

Fails on purpose when the job parameter fail_fallback=true (4.4 demo).
"""
import sys

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

if any(a.strip().lower() == "true" for a in sys.argv[1:]):
    raise RuntimeError("payments_fallback: FORCED FAILURE for the 4.4 demo (job parameter fail_fallback=true)")

flags = {r["Paid"]: r["n"] for r in spark.table("art_exhibition.clean.tickets").groupBy("Paid").count().withColumnRenamed("count", "n").collect()}
print(f"payments_fallback OK -> Paid flag distribution on clean.tickets: {flags}")
print("payments_fallback OK -> (best-effort: 3.4c showed this flag disagrees with payments on 3167 tickets)")
