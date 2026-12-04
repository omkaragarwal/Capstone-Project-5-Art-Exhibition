"""4.3 - keeps the ticket-batch Auto Loader stream RUNNING inside a continuous job.

Same stream as notebook cell 2.2 (01_raw_ingestion), with one adaptation for
serverless compute: an INFINITE ProcessingTime trigger is not supported there
(INFINITE_STREAMING_TRIGGER_NOT_SUPPORTED), so the task keeps the ingestion alive
at the APPLICATION level instead - a loop of short AvailableNow micro-runs over the
SAME checkpoint: process whatever arrived, sleep briefly, repeat. Every iteration
resumes the shared checkpoint, so no file is ever processed twice.

The job is `continuous`: a cancelled or crashed run is automatically replaced by
a fresh one - a platform-level watchdog that a notebook cannot provide.
"""
import time

from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.getOrCreate()

SOURCE_DIR = "/Volumes/art_exhibition/ctl/landing/incremental"
CHECKPOINT = "/Volumes/art_exhibition/ctl/landing/checkpoints/tickets_batches"
TARGET = "art_exhibition.raw.tickets"
POLL_SECONDS = 30


def read_once():
    """One AvailableNow pass: ingest every not-yet-seen file matching the glob, then return."""
    raw = (spark.readStream.format("cloudFiles")
           .option("cloudFiles.format", "csv")
           .option("header", "true")
           .option("nullValue", "NULL")
           .option("pathGlobFilter", "tickets_batch_0[1-5].csv")
           .option("cloudFiles.schemaLocation", CHECKPOINT)
           .load(SOURCE_DIR))

    bronze = raw.select(
        "*",
        F.col("_metadata.file_name").alias("_source_file"),
        F.col("_metadata.file_size").alias("_file_size"),
        F.col("_metadata.file_modification_time").alias("_mod_time"),
        F.current_timestamp().alias("_load_ts"))

    query = (bronze.writeStream.format("delta")
             .option("checkpointLocation", CHECKPOINT)
             .option("mergeSchema", "true")
             .trigger(availableNow=True)
             .toTable(TARGET))
    query.awaitTermination()


print(f"continuous ingestion loop on {SOURCE_DIR} (poll every {POLL_SECONDS}s; raw.tickets starts at {spark.table(TARGET).count()} rows)")
while True:
    read_once()
    time.sleep(POLL_SECONDS)
