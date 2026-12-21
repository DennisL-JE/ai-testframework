CREATE TABLE decision (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 draft_id uuid REFERENCES draft,
 suite text NOT NULL,
 revision text NOT NULL,
 author text NOT NULL REFERENCES account,
 actor text NOT NULL REFERENCES account,
 action text NOT NULL CHECK(action IN ('approve','return','activate','deactivate')),
 manifest jsonb NOT NULL,
 decided timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE active_suite (
 suite text PRIMARY KEY,
 decision_id bigint NOT NULL REFERENCES decision,
 enabled boolean NOT NULL
);
CREATE TABLE status_label (
 code text PRIMARY KEY,
 label text UNIQUE NOT NULL
);
INSERT INTO status_label VALUES ('draft','Entwurf'), ('submitted','Eingereicht'), ('approved','Freigegeben'), ('returned','Zurückgegeben'), ('active','Aktiv'), ('inactive','Deaktiviert');
ALTER TABLE execution ADD COLUMN apps text[] NOT NULL DEFAULT ARRAY['SAP'];
ALTER TABLE execution ADD COLUMN decision_id bigint REFERENCES decision;
CREATE SCHEMA reporting;
CREATE VIEW reporting.laeufe AS
 SELECT run_id::text AS lauf, suite_id AS suite, state AS zustand, ready AS zeitpunkt,
 manual AS beeinflusst FROM execution WHERE channel='web';
CREATE TABLE report_link (singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),card_id int NOT NULL);
