-- 3.8 – Streaming table over the ticket batch folder (Auto Loader via read_files).
-- pathGlobFilter 'tickets_batch_0[1-9].csv' takes batches 01-05 but EXCLUDES
-- tickets_batch_05_new_column.csv (the 2.2c schema-evolution demo copy: same rows
-- again, and it would duplicate every TicketID).
-- Three expectations, one per action:
--   qty_1_to_6        WARN        – rows are kept, violation is only counted/logged
--   price_positive    DROP ROW    – violating rows are removed before the write
--   attendee_required FAIL UPDATE – any violation stops and rolls back the update
CREATE OR REFRESH STREAMING TABLE art_exhibition.clean.tickets_sdp (
  CONSTRAINT qty_1_to_6     EXPECT (Qty BETWEEN 1 AND 6),
  CONSTRAINT price_positive EXPECT (Price > 0) ON VIOLATION DROP ROW,
  CONSTRAINT attendee_required EXPECT (AttendeeID IS NOT NULL) ON VIOLATION FAIL UPDATE
)
COMMENT '3.8 streaming table over ticket batches: typed cast + three expectations (warn / drop / fail)'
AS SELECT
  CAST(TicketID     AS INT)    AS TicketID,
  CAST(ExhibitionID AS INT)    AS ExhibitionID,
  CAST(ArtistID     AS INT)    AS ArtistID,
  CAST(AttendeeID   AS INT)    AS AttendeeID,
  AttendeeName,
  AttendeeCity,
  CAST(Price        AS DOUBLE) AS Price,
  CAST(Qty          AS INT)    AS Qty,
  CAST(BookingDate  AS DATE)   AS BookingDate,
  PaymentStatus,
  Channel
FROM STREAM read_files(
  '/Volumes/art_exhibition/ctl/landing/incremental',
  format => 'csv',
  header => true,
  pathGlobFilter => 'tickets_batch_0[1-9].csv'
)