CREATE TABLE retention (
 kind text PRIMARY KEY,
 label text NOT NULL,
 amount integer NOT NULL CHECK(amount BETWEEN 1 AND 36500),
 unit text NOT NULL CHECK(unit IN ('Tage','Jahre')),
 CHECK(unit='Tage' OR amount<=100)
);
INSERT INTO retention VALUES
 ('screens','Bildschirmaufnahmen',30,'Tage'),('logs','Technische Protokolle',30,'Tage'),
 ('requests','API-Anfragen und Antworten',30,'Tage'),('details','Detaillierte Testergebnisse',180,'Tage'),
 ('analysis','KI-Fehleranalysen',180,'Tage'),('overview','Ergebnisübersichten',2,'Jahre'),
 ('audit','Audit und Zugriffsprotokolle',180,'Tage'),('operations','Geklärte Schreibvorgänge',2,'Jahre'),
 ('receipts','Versandjournal und Importquittungen',180,'Tage'),('usage','KI- und MCP-Nutzungsprotokolle',180,'Tage'),
 ('transfer','Übertragungsdiagnose',30,'Tage'),('cause','Kurzursachen',2,'Jahre');
CREATE FUNCTION keep_for(code text) RETURNS interval LANGUAGE SQL STABLE AS $$
 SELECT CASE WHEN unit='Tage' THEN make_interval(days=>amount) ELSE make_interval(years=>amount) END
 FROM retention WHERE kind=code
$$;
CREATE FUNCTION raw_window() RETURNS interval LANGUAGE SQL STABLE AS $$
 SELECT least(keep_for('logs'),keep_for('requests'),keep_for('screens'))
$$;
CREATE TABLE expiry (
 execution_id uuid PRIMARY KEY REFERENCES execution,
 raw_at timestamptz NOT NULL,detail_at timestamptz NOT NULL,overview_at timestamptz NOT NULL,cause_at timestamptz NOT NULL,
 raw_removed boolean NOT NULL DEFAULT false,details_removed boolean NOT NULL DEFAULT false,
 overview_removed boolean NOT NULL DEFAULT false,cause_removed boolean NOT NULL DEFAULT false
);
CREATE INDEX expiry_by_day ON expiry(raw_at) WHERE NOT raw_removed;
CREATE FUNCTION register_expiry() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.ended IS NOT NULL THEN
  INSERT INTO expiry(execution_id,raw_at,detail_at,overview_at,cause_at) VALUES
  (NEW.execution_id,NEW.ended+raw_window(),NEW.ended+keep_for('details'),
   NEW.ended+keep_for('overview'),NEW.ended+keep_for('cause')) ON CONFLICT DO NOTHING;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER retention_at_end AFTER INSERT OR UPDATE OF ended ON execution FOR EACH ROW EXECUTE FUNCTION register_expiry();
INSERT INTO expiry(execution_id,raw_at,detail_at,overview_at,cause_at)
 SELECT execution_id,ended+raw_window(),ended+keep_for('details'),ended+keep_for('overview'),ended+keep_for('cause') FROM execution WHERE ended IS NOT NULL;
CREATE TABLE sweep_log(singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton), finished timestamptz NOT NULL, removed int NOT NULL);
CREATE TABLE evidence_copy (
 execution_id uuid REFERENCES expiry,
 category text NOT NULL CHECK(category IN ('Suche','Vorschau','Zwischenspeicher')),
 content text NOT NULL,
 PRIMARY KEY(execution_id,category)
);
CREATE TABLE receipt_history(
 execution_id uuid PRIMARY KEY REFERENCES execution,
 verified timestamptz NOT NULL,
 digest text NOT NULL
);
INSERT INTO receipt_history SELECT execution_id,coalesce(ended,now()),checksum FROM outcome JOIN execution USING(execution_id);
ALTER TABLE operation_intent ADD COLUMN resolved timestamptz;
CREATE OR REPLACE VIEW reporting.uebersicht AS
 SELECT e.run_id::text lauf,e.execution_id::text ausfuehrung,e.suite_id suite,e.variant_id variante,
 e.state zustand,r.verdict gesamtergebnis,r.causes ursachen,e.accepted zeitpunkt,
 to_char(e.accepted AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US')||'+00:00' zeit_iso,
 coalesce(d.revision,e.plan->>'commit') testversion,
 (SELECT string_agg((a->>'key')||' '||(a->>'version'),', ' ORDER BY a->>'key')
 FROM jsonb_array_elements(e.plan#>'{inputs,applications}') a) anwendungen,
 CASE WHEN r.causes>0 THEN 'Offen' ELSE 'Kein Befund' END analyse,
 extract(epoch from (e.ended-e.process_at))*1000 brutto_ms,
 CASE WHEN e.login_at IS NULL THEN 0
 ELSE extract(epoch from (coalesce(e.login_end,e.ended)-e.login_at))*1000 END wartezeit_ms,
 CASE WHEN e.state='Abgeschlossen' THEN
   extract(epoch from (e.ended-e.process_at))*1000-
   CASE WHEN e.login_at IS NULL THEN 0 ELSE extract(epoch from (e.login_end-e.login_at))*1000 END END netto_ms
 FROM execution e LEFT JOIN decision d ON d.seq=e.decision_id LEFT JOIN run_verdict r USING(run_id)
 WHERE e.channel='web' AND NOT EXISTS (SELECT FROM expiry x WHERE x.execution_id=e.execution_id AND (x.overview_removed OR x.overview_at<=now()));
