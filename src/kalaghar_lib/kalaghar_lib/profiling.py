"""Reusable table profiler - library version of notebook cell 3.1a (02_clean_data_processing)."""
from pyspark.sql import functions as F


def profile(df, name="table"):
    """Summarise a DataFrame: total rows, duplicate rows and NULL counts per column.

    Returns a plain dict, so the result can be printed, logged or stored as JSON.
    """
    total = df.count()
    distinct = df.dropDuplicates().count()
    nulls = {c: df.where(F.col(c).isNull()).count() for c in df.columns}
    return {
        "table": name,
        "rows": total,
        "duplicate_rows": total - distinct,
        "null_counts": nulls,
    }
