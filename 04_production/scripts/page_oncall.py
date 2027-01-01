"""4.4 - the all_failed branch: runs ONLY when BOTH payment-status paths failed.

In production this task would call PagerDuty/Opsgenie. Here it records the page
in art_exhibition.ctl.oncall_pages so the run history proves the wiring worked.
"""
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

spark.sql("""
CREATE TABLE IF NOT EXISTS art_exhibition.ctl.oncall_pages (
    paged_at TIMESTAMP, severity STRING, message STRING
)
""")

spark.sql("""
INSERT INTO art_exhibition.ctl.oncall_pages
VALUES (current_timestamp(), 'SEV-1',
        'kalaghar_daily: BOTH payment-status paths failed - payments table AND ticket flag unreadable. On-call paged.')
""")

print("PAGE ONCALL (SEV-1): both payment-status paths failed - payments table and ticket flag are both unusable.")
