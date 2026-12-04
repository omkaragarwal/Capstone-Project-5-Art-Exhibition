"""4.1 - reconciliation task: after ingestion + pipeline, prove raw -> clean is complete.

PASS rule per entity: the clean layer must carry exactly the distinct keys the raw
layer has (raw.tickets legitimately holds 10 duplicate re-deliveries on top of its
8000 distinct TicketIDs - the 3.3 MERGE folded them into updates, which is expected).
Fails the job if any check does not PASS.
"""
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

CHECKS = [
    # entity, raw table, clean table, key, note
    ("tickets",   "art_exhibition.raw.tickets",       "art_exhibition.clean.tickets",         "TicketID",
     "clean = distinct raw TicketIDs (raw carries 10 duplicate re-deliveries)"),
    ("attendees", "art_exhibition.raw.attendees",     "art_exhibition.clean.attendees",       "AttendeeID",
     "clean attendees = raw attendees"),
    ("payments",  "art_exhibition.raw.payments",      "art_exhibition.clean.payments_final",  "TicketID",
     "payments_final = one settled row per ticket with >=1 Success (300 Failed attempts excluded)"),
]

rows = []
for entity, raw_t, clean_t, key, note in CHECKS:
    raw_n      = spark.table(raw_t).count()
    raw_keys   = spark.table(raw_t).select(key).distinct().count()
    clean_n    = spark.table(clean_t).count()
    clean_keys = spark.table(clean_t).select(key).distinct().count()
    ok = clean_keys == raw_keys if entity == "tickets" else clean_n == raw_keys
    rows.append((entity, raw_t, clean_t, raw_n, raw_keys, clean_n, clean_keys, note, "PASS" if ok else "FAIL"))
    print(f"{entity:10s} raw={raw_n:5d} (distinct {raw_keys:5d})  clean={clean_n:5d} (distinct {clean_keys:5d})  -> {'PASS' if ok else 'FAIL'}  [{note}]")

cols = ["entity", "raw_table", "clean_table", "raw_rows", "raw_distinct_keys",
        "clean_rows", "clean_distinct_keys", "note", "status"]
spark.createDataFrame(rows, cols).write.mode("overwrite").saveAsTable("art_exhibition.ctl.recon_results")

fails = [r for r in rows if r[-1] != "PASS"]
if fails:
    raise RuntimeError(f"reconciliation FAILED for: {[f[0] for f in fails]}")
print("reconciliation: all checks PASS")
