"""4.2 - the kalaghar_lib wheel running inside a serverless job task.

The task's environment (key: kalaghar_env in the job definition) declares the wheel
/Volumes/art_exhibition/ctl/libs/kalaghar_lib-0.1.0-py3-none-any.whl as a dependency,
so `import kalaghar_lib` works here without %run: installed, versioned, reusable by
any job or notebook. This replaces the notebook-only functions from 02_clean:
  profiling.profile            <- cell 3.1a
  delta_upsert.upsert          <- cell 3.3b
  standardise.standardise_city <- cells 3.2b/3.3
"""
import json

from kalaghar_lib import delta_upsert, profiling, standardise
from pyspark.sql import Row, SparkSession

spark = SparkSession.builder.getOrCreate()

# 1) profiling.profile on the clean tickets table
p = profiling.profile(spark.table("art_exhibition.clean.tickets"), "clean.tickets")
print("profiling.profile ->")
print(json.dumps(p, indent=2, default=str))

# 2) standardise.standardise_city through the real alias map (clean.city_map)
df = spark.createDataFrame([Row(AttendeeCity=c) for c in ["BLR", "BOM", "Madras", "Pune"]])
print("standardise.standardise_city ->")
standardise.standardise_city(df, spark.table("art_exhibition.clean.city_map")).show(truncate=False)

# 3) delta_upsert.upsert: insert -> update+insert -> idempotent re-run
spark.sql("DROP TABLE IF EXISTS art_exhibition.ctl.wheel_demo")
spark.sql("CREATE TABLE art_exhibition.ctl.wheel_demo (id INT, val STRING)")
tbl = "art_exhibition.ctl.wheel_demo"
r1 = delta_upsert.upsert(spark, spark.createDataFrame([(1, "a"), (2, "b")], "id INT, val STRING"), tbl, ["id"])
r2 = delta_upsert.upsert(spark, spark.createDataFrame([(2, "b2"), (3, "c")], "id INT, val STRING"), tbl, ["id"])
r3 = delta_upsert.upsert(spark, spark.createDataFrame([(2, "b2"), (3, "c")], "id INT, val STRING"), tbl, ["id"])
print("delta_upsert.upsert ->")
for r in (r1, r2, r3):
    print(" ", r)
print("wheel demo table:")
spark.table(tbl).show()
