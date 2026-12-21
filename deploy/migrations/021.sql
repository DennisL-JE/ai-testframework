CREATE TABLE IF NOT EXISTS maintenance(
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 enabled boolean NOT NULL DEFAULT false,
 changed timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO maintenance DEFAULT VALUES ON CONFLICT DO NOTHING;
CREATE OR REPLACE FUNCTION reject_during_update() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (SELECT enabled FROM maintenance FOR SHARE) THEN
  RAISE EXCEPTION 'Wartungsfenster aktiv' USING ERRCODE='PT503';
 END IF;
 RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS admission_guard ON execution;
CREATE TRIGGER admission_guard BEFORE INSERT ON execution FOR EACH STATEMENT EXECUTE FUNCTION reject_during_update();
DROP TRIGGER IF EXISTS validation_guard ON validation;
CREATE TRIGGER validation_guard BEFORE INSERT ON validation FOR EACH STATEMENT EXECUTE FUNCTION reject_during_update();
DROP TRIGGER IF EXISTS ticket_guard ON followup;
CREATE TRIGGER ticket_guard BEFORE UPDATE OF decided ON followup FOR EACH STATEMENT EXECUTE FUNCTION reject_during_update();
