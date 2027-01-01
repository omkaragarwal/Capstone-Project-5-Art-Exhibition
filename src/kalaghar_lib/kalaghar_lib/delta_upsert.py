"""Generic idempotent Delta MERGE - library version of notebook cell 3.3b (02_clean_data_processing)."""
from delta.tables import DeltaTable


def upsert(spark, df, target_table, keys):
    """MERGE `df` into the existing Delta table `target_table` on the given key column(s).

    Idempotent: running it twice inserts nothing the second time (matched rows are
    updated instead). Returns a small report dict with before/after row counts.
    """
    before = spark.table(target_table).count()
    tgt = DeltaTable.forName(spark, target_table)
    cond = " AND ".join(f"t.{k} = s.{k}" for k in keys)
    (tgt.alias("t")
        .merge(df.alias("s"), cond)
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute())
    after = spark.table(target_table).count()
    return {
        "table": target_table,
        "keys": keys,
        "rows_before": before,
        "rows_after": after,
        "inserted": max(after - before, 0),
        "updated": min(before, after),
    }
