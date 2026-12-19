-- Remove the Severity Level (issues #183 and #184, ADR 0003, which supersedes ADR 0001).
-- Run by the user only, on the disposable marikina_market_e2e database, after taking a backup. Never run by an agent.
-- Same changes as the EF migration 20261219090000_RemoveSeverityLevel, for databases without migration history.
-- Drops the ticket's saved Severity Level and the offence rule's Additional Penalty; their values are gone for good
-- (the migration's rollback brings the columns back with default values). Then marks every business's score as due,
-- so the server's score update recalculates every score with the new weights the next time it starts.
-- All or nothing: one transaction.
BEGIN;

ALTER TABLE tickets DROP COLUMN severity_level;
ALTER TABLE ordinance_penalty_tiers DROP COLUMN additional_penalty;
UPDATE businesses SET score_updated_at = TIMESTAMPTZ '2000-01-01 00:00:00+00';

-- Record the migration only where EF keeps its history, so a later `dotnet ef` run does not repeat it.
DO $$
BEGIN
    IF to_regclass('"__EFMigrationsHistory"') IS NOT NULL THEN
        INSERT INTO "__EFMigrationsHistory" (migration_id, product_version) VALUES ('20261219090000_RemoveSeverityLevel', '10.0.9');
    END IF;
END $$;

-- After: no level column is left (expect no rows).
SELECT table_name, column_name FROM information_schema.columns
WHERE table_schema = current_schema()
    AND (table_name, column_name) IN (('tickets', 'severity_level'), ('ordinance_penalty_tiers', 'additional_penalty'));

-- After: every business is due for a new score (expect 0).
SELECT COUNT(*) AS businesses_not_due FROM businesses WHERE score_updated_at > TIMESTAMPTZ '2000-01-01 00:00:00+00';

COMMIT;
