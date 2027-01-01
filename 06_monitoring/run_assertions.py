"""6.3 - Five data assertions, run by the nightly job (run_assertions task).

Raises an error when any check is violated, so the job run goes red:
  1. no duplicate TicketIDs in clean.tickets
  2. no orphan keys (tickets -> exhibitions, payments_final -> tickets)
  3. revenue == sum of final successful payments (mart vs clean.payments_final)
  4. row counts agree between layers (raw distinct TicketIDs == clean rows)
  5. no negative amounts (clean.tickets Price/Qty, clean.payments_final paid_amount)

The task FAILS ON PURPOSE when the job parameter fail_assertions=true, for the
6.3 failing-run demo - the same pattern as fail_primary / fail_fallback in 4.4.
"""
import sys

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

if any(a.strip().lower() == "true" for a in sys.argv[1:]):
    raise RuntimeError(
        "run_assertions: FORCED FAILURE for the 6.3 demo "
        "(job parameter fail_assertions=true)")


def check(name, violating_df):
    n = violating_df.count()
    print(f"{'PASS' if n == 0 else 'FAIL'}  {name}" + (f" - {n} violations" if n else ""))
    return n


violations = 0

# 1 - no duplicate TicketIDs in clean.tickets
violations += check(
    "no duplicate TicketIDs in clean.tickets",
    spark.sql("""
        SELECT TicketID
        FROM art_exhibition.clean.tickets
        GROUP BY TicketID HAVING count(*) > 1"""))

# 2 - no orphan keys
violations += check(
    "tickets -> exhibitions has no orphan ExhibitionIDs",
    spark.sql("""
        SELECT DISTINCT t.ExhibitionID
        FROM art_exhibition.clean.tickets t
        LEFT ANTI JOIN art_exhibition.raw.exhibitions e
          ON t.ExhibitionID = CAST(e.ExhibitionID AS INT)"""))
violations += check(
    "payments_final -> tickets has no orphan TicketIDs",
    spark.sql("""
        SELECT DISTINCT p.TicketID
        FROM art_exhibition.clean.payments_final p
        LEFT ANTI JOIN art_exhibition.clean.tickets t
          ON p.TicketID = t.TicketID"""))

# 3 - revenue equals the sum of final successful payments (in INR)
violations += check(
    "revenue == sum of final successful payments",
    spark.sql("""
        SELECT mart.revenue, final.paid
        FROM (SELECT SUM(revenue_inr) AS revenue
              FROM art_exhibition.mart.revenue_per_exhibition) mart,
             (SELECT SUM(paid_amount) AS paid
              FROM art_exhibition.clean.payments_final) final
        WHERE ABS(mart.revenue - final.paid) > 0.01"""))

# 4 - row counts agree between layers
violations += check(
    "raw distinct TicketIDs == clean.tickets rows",
    spark.sql("""
        SELECT raw.n AS raw_distinct_tickets, clean.n AS clean_rows
        FROM (SELECT COUNT(DISTINCT TicketID) AS n FROM art_exhibition.raw.tickets) raw,
             (SELECT COUNT(*) AS n FROM art_exhibition.clean.tickets) clean
        WHERE raw.n != clean.n"""))

# 5 - no negative amounts
violations += check(
    "no negative amounts",
    spark.sql("""
        SELECT TicketID FROM art_exhibition.clean.tickets
        WHERE Price < 0 OR Qty < 0
        UNION ALL
        SELECT TicketID FROM art_exhibition.clean.payments_final
        WHERE paid_amount < 0"""))

if violations:
    raise ValueError(f"run_assertions: {violations} data assertion(s) failed")

print("run_assertions OK -> all 5 data assertions passed")
