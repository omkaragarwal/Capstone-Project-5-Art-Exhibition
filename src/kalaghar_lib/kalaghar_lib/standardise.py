"""City-alias standardisation helper - library version of notebook cells 3.2b/3.3.

Works with any alias->canonical mapping table (e.g. art_exhibition.clean.city_map,
columns `alias` and `standard_city`); column names are parameters, so the helper
is not tied to one dataset.
"""
from pyspark.sql import functions as F


def standardise_city(df, city_map, src="AttendeeCity",
                     alias="alias", canonical="standard_city", out="City_std"):
    """Left-join an alias map onto df, adding `out` = canonical value, or the
    original value when the row has no mapping (never NULL)."""
    m = city_map.select(F.col(alias).alias("_alias"), F.col(canonical).alias("_canonical"))
    return (
        df.join(m, F.col(src) == F.col("_alias"), "left")
          .withColumn(out, F.coalesce(F.col("_canonical"), F.col(src)))
          .drop("_alias", "_canonical")
    )
