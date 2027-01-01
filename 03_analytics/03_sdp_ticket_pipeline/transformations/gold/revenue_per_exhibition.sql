-- 3.8 – Materialized view: revenue per exhibition, FINAL SUCCESSFUL PAYMENTS ONLY.
-- payments_final (3.4) holds exactly one settled payment per ticket, so SUM(paid_amount)
-- is realised revenue — failed/retry amounts are excluded by construction.
-- It joins clean.tickets (all 8,010 tickets incl. base file) because payments only
-- cover base-file tickets (TicketIDs 1-6000): the batch tickets in the streaming
-- table have no payment records (that gap was quantified in 3.4d).
CREATE OR REFRESH MATERIALIZED VIEW art_exhibition.mart.revenue_per_exhibition
COMMENT '3.8 gold MV: realised revenue per exhibition from final successful payments'
AS
SELECT
  t.ExhibitionID,
  COUNT(p.TicketID)        AS paid_tickets,
  ROUND(SUM(p.paid_amount), 2) AS revenue_inr
FROM art_exhibition.clean.tickets t
JOIN art_exhibition.clean.payments_final p
  ON p.TicketID = t.TicketID
GROUP BY t.ExhibitionID