"""4.4 - PRIMARY payment-status path.

The payments table is the source of truth: a ticket is paid iff it has a Success
row there (clean.payments_final is exactly that, 6000 rows). 3.4c showed the
Paid flag on tickets contradicts this on 3167 rows - which is why this path is
the primary and the flag is only the fallback.

The task FAILS ON PURPOSE when the job parameter fail_primary=true, for the 4.4
conditional-dependency demo (consolidate must still run on the fallback alone).
"""
import sys

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

if any(a.strip().lower() == "true" for a in sys.argv[1:]):
    raise RuntimeError("payments_primary: FORCED FAILURE for the 4.4 demo (job parameter fail_primary=true)")

counts = {r["Status"]: r["n"] for r in spark.table("art_exhibition.raw.payments").groupBy("Status").count().withColumnRenamed("count", "n").collect()}
paid = spark.table("art_exhibition.clean.payments_final").count()
print(f"payments_primary OK -> raw payments by status: {counts}")
print(f"payments_primary OK -> tickets with a settled (Success) payment: {paid}")
