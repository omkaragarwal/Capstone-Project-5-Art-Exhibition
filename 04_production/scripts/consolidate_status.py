"""4.4 - consolidation task.

Its dependency has run_if = at_least_one_success: it runs when the primary
(payments table) OR the fallback (ticket flag) path succeeded, and is skipped
only when both failed. It consolidates by recomputing BOTH views itself, so it
never depends on a task that may have failed:
  settled view  - from raw.payments (the primary logic)
  flag view     - from clean.tickets.Paid (the fallback logic)
and records the disagreement between the two, which is the interesting number.
"""
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

settled = spark.table("art_exhibition.raw.payments").where("Status = 'Success'").count()
flag_true = spark.table("art_exhibition.clean.tickets").where("lower(Paid) IN ('true','yes','y')").count()
flag_unknown = spark.table("art_exhibition.clean.tickets").where("Paid = 'unknown'").count()
disagree = (spark.table("art_exhibition.clean.tickets").alias("t")
            .join(spark.table("art_exhibition.clean.payments_final").alias("p"), "TicketID", "left")
            .where("(lower(t.Paid) IN ('true','yes','y') AND p.TicketID IS NULL) OR (lower(t.Paid) IN ('false','no','n') AND p.TicketID IS NOT NULL)")
            .count())

spark.sql("""
CREATE OR REPLACE TABLE art_exhibition.ctl.payment_status_summary AS
SELECT current_timestamp() AS consolidated_at,
       """ + f"{settled}" + """ AS settled_payments,
       """ + f"{flag_true}" + """ AS flag_paid_tickets,
       """ + f"{disagree}" + """ AS flag_vs_settled_disagreements,
       """ + f"{flag_unknown}" + """ AS flag_unknown_tickets
""")

print(f"consolidated payment status: settled={settled}, flag_paid={flag_true}, disagreements={disagree}, unknown_flags={flag_unknown}")
print("stored in art_exhibition.ctl.payment_status_summary")
