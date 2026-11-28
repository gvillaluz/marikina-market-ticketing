-- Remove the old Minor/Moderate/High severity (issue #170, ADR 0001). The Severity Level replaces it.
-- Run by the user only, on the disposable marikina_market_e2e database, after apply-severity-level.sql and
-- fix-old-ticket-levels.sql. Same changes as the EF migration 20261128160000_RemoveOldSeverity.
-- Drops the ordinance's severity, the ticket's highest severity and the offence rule's old copy; their values are gone
-- for good (the migration's rollback brings the columns back empty). All or nothing: one transaction.
BEGIN;

-- Stop if old tickets were not given their level yet: their old severity would be the only record of how serious they were.
DO $$
DECLARE unranked integer;
BEGIN
    SELECT COUNT(*) INTO unranked FROM tickets t
    WHERE t.type = 'Ticket' AND t.severity_level IS NULL
        AND EXISTS (SELECT 1 FROM ticket_violations v WHERE v.ticket_id = t.id);
    IF unranked > 0 THEN
        RAISE EXCEPTION 'Old severity removal blocked: % tickets with violations have no Severity Level. Run fix-old-ticket-levels.sql first.', unranked;
    END IF;
END $$;

ALTER TABLE ordinances DROP COLUMN severity;
ALTER TABLE tickets DROP COLUMN highest_severity;
ALTER TABLE ordinance_penalty_tiers DROP COLUMN severity;

-- Record the migration only where EF keeps its history, so a later `dotnet ef` run does not repeat it.
DO $$
BEGIN
    IF to_regclass('"__EFMigrationsHistory"') IS NOT NULL THEN
        INSERT INTO "__EFMigrationsHistory" (migration_id, product_version) VALUES ('20261128160000_RemoveOldSeverity', '10.0.9');
    END IF;
END $$;

-- After: no old severity column is left (expect no rows).
SELECT table_name, column_name FROM information_schema.columns
WHERE table_schema = current_schema()
    AND (table_name, column_name) IN (('ordinances', 'severity'), ('tickets', 'highest_severity'), ('ordinance_penalty_tiers', 'severity'));

COMMIT;
