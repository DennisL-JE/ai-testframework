CREATE TABLE analysis_rules(
 revision bigint generated always as identity primary key,
 created timestamptz not null default now(),author text not null,
 entries jsonb not null, restored_from bigint references analysis_rules
);
INSERT INTO analysis_rules(author,entries) VALUES('Installation','[]');
CREATE TABLE finding(
 cause_id uuid primary key,execution_id uuid not null references execution,
 origin text not null,revision bigint not null references analysis_rules,
 created timestamptz not null default clock_timestamp(),finished timestamptz,
 category text,decision text,details jsonb,
 skill_revision text,model_revision integer,
 report_until timestamptz not null default clock_timestamp()+keep_for('analysis'),
 CHECK ((finished is null)=(category is null))
);
CREATE INDEX finding_queue ON finding(created) WHERE finished IS NULL;
CREATE INDEX finding_execution ON finding(execution_id);
CREATE VIEW visible_finding AS
 SELECT f.cause_id,f.execution_id,f.origin,f.revision,f.created,f.finished,f.category,f.decision,
 f.skill_revision,f.model_revision,
 CASE WHEN f.report_until>now() AND NOT x.details_removed AND x.detail_at>now() THEN f.details END details
 FROM finding f JOIN expiry x USING(execution_id)
 WHERE x.overview_at>now() AND NOT x.overview_removed AND x.cause_at>now() AND NOT x.cause_removed;
CREATE OR REPLACE VIEW reporting.uebersicht AS
 SELECT e.run_id::text lauf,e.execution_id::text ausfuehrung,e.suite_id suite,e.variant_id variante,
 e.state zustand,r.verdict gesamtergebnis,r.causes ursachen,e.accepted zeitpunkt,
 to_char(e.accepted AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US')||'+00:00' zeit_iso,
 coalesce(d.revision,e.plan->>'commit') testversion,
 (SELECT string_agg((a->>'key')||' '||(a->>'version'),', ' ORDER BY a->>'key')
 FROM jsonb_array_elements(e.plan#>'{inputs,applications}') a) anwendungen,
 coalesce((select string_agg(distinct coalesce(f.category,'In Bearbeitung'),', ' order by coalesce(f.category,'In Bearbeitung')) from visible_finding f where f.execution_id=e.execution_id),'Kein Befund') analyse,
 extract(epoch from (e.ended-e.process_at))*1000 brutto_ms,
 CASE WHEN e.login_at IS NULL THEN 0
 ELSE extract(epoch from (coalesce(e.login_end,e.ended)-e.login_at))*1000 END wartezeit_ms,
 CASE WHEN e.state='Abgeschlossen' THEN
   extract(epoch from (e.ended-e.process_at))*1000-
   CASE WHEN e.login_at IS NULL THEN 0 ELSE extract(epoch from (e.login_end-e.login_at))*1000 END END netto_ms
 FROM execution e LEFT JOIN decision d ON d.seq=e.decision_id LEFT JOIN run_verdict r USING(run_id)
 WHERE e.channel='web' AND NOT EXISTS (SELECT FROM expiry x WHERE x.execution_id=e.execution_id AND (x.overview_removed OR x.overview_at<=now()));
