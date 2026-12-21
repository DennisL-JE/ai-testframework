CREATE TABLE report_settings (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 samples integer NOT NULL DEFAULT 5 CHECK(samples in (3,5)),
 yellow integer NOT NULL DEFAULT 20 CHECK(yellow>=0),
 red integer NOT NULL DEFAULT 50 CHECK(red>yellow),
 minimum_ms integer NOT NULL DEFAULT 0 CHECK(minimum_ms>=0)
);
INSERT INTO report_settings DEFAULT VALUES;
CREATE TABLE board (
 name text PRIMARY KEY,
 title text NOT NULL,
 question integer NOT NULL UNIQUE,
 dashboard integer NOT NULL UNIQUE
);
CREATE TABLE run_verdict (
 run_id uuid PRIMARY KEY,
 verdict text NOT NULL,
 causes integer NOT NULL CHECK(causes>=0)
);
CREATE FUNCTION traffic(current_ms numeric,previous numeric[],expired boolean,
                        yellow integer,red integer,minimum_ms integer)
 RETURNS text LANGUAGE SQL IMMUTABLE AS $$
 WITH median AS (SELECT (SELECT x FROM unnest(previous) AS x ORDER BY x OFFSET 2 LIMIT 1) AS ms)
 SELECT CASE
 WHEN expired THEN 'Rot'
 WHEN cardinality(previous) IS DISTINCT FROM 5 OR ms IS NULL OR ms<=0 OR current_ms IS NULL THEN 'Grau'
 WHEN current_ms-ms < minimum_ms OR current_ms*100<=ms*(100+yellow) THEN 'Grün'
 WHEN current_ms*100<=ms*(100+red) THEN 'Gelb'
 ELSE 'Rot' END FROM median
$$;
CREATE VIEW reporting.uebersicht AS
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
 WHERE e.channel='web';
CREATE VIEW reporting.diagnose AS
 SELECT u.ausfuehrung,u.lauf,u.suite,u.zustand,e.rf_calls robot_aufrufe,0::integer keyword_wiederholungen,
 (SELECT count(*) FROM transfer t WHERE t.execution_id=e.execution_id) uebertragungen,
 (SELECT count(*) FROM outcome o WHERE o.execution_id=e.execution_id) gespeicherte_ergebnisse,
 e.error_class fehlerklasse
 FROM reporting.uebersicht u JOIN execution e ON e.execution_id=u.ausfuehrung::uuid;
CREATE VIEW report_measurement AS
 SELECT u.ausfuehrung,u.lauf,u.suite,u.variante,u.testversion,u.anwendungen,u.zeitpunkt,
 t->>'test_id' testfall,s->>'id' schritt,s->>'name' bezeichnung,
 (s->>'invocation')::int aufruf,
 (s->>'duration_ms')::numeric brutto_ms,(s->>'wait_ms')::numeric warten_ms,
 coalesce(s->>'net_ms',s->>'duration_ms')::numeric dauer_ms,(s->>'reaction_ms')::numeric reaktion_ms,
 e.error_class='Zeitgrenze erreicht' zeitgrenze, t->>'status' testergebnis,s->>'status' ergebnis,
 e.state='Abgeschlossen' and not coalesce((t->>'exit')::boolean,true) and t->>'status' in ('PASS','FAIL')
 and s->>'status' in ('PASS','FAIL') vergleichbar
 FROM reporting.uebersicht u JOIN execution e ON e.execution_id=u.ausfuehrung::uuid
 JOIN outcome o USING(execution_id)
 CROSS JOIN LATERAL jsonb_array_elements(o.tests) t
 CROSS JOIN LATERAL jsonb_array_elements(t->'steps') s;
CREATE VIEW reporting.laufzeiten AS
 SELECT m.*,h.reference_ms median_ms,
 traffic(m.dauer_ms,h.history,m.zeitgrenze,p.yellow,p.red,p.minimum_ms) ampel
 FROM report_measurement m CROSS JOIN report_settings p
 CROSS JOIN LATERAL (
  SELECT array_agg(dauer_ms) history,CASE WHEN count(*)=5 THEN percentile_disc(0.5) within group(order by dauer_ms) END reference_ms
  FROM (
   SELECT z.dauer_ms FROM report_measurement z
   WHERE (z.suite,z.variante,z.testversion,z.anwendungen,z.testfall,z.schritt,z.aufruf)=
         (m.suite,m.variante,m.testversion,m.anwendungen,m.testfall,m.schritt,m.aufruf)
     AND (z.zeitpunkt,z.ausfuehrung)<(m.zeitpunkt,m.ausfuehrung)
     AND z.vergleichbar AND z.ergebnis='PASS' AND z.testergebnis='PASS' AND z.zeitgrenze IS NOT TRUE
   ORDER BY z.zeitpunkt DESC,z.ausfuehrung DESC LIMIT 5
  ) a
 ) h;
CREATE VIEW reporting.stabilitaet AS
 WITH history AS (
  SELECT m.*,row_number() OVER (PARTITION BY suite,variante,testversion,anwendungen,testfall,schritt,aufruf
    ORDER BY zeitpunkt DESC,ausfuehrung DESC) AS n FROM report_measurement m
  WHERE vergleichbar AND zeitgrenze IS NOT TRUE
 )
 SELECT suite,variante,testversion,anwendungen,testfall,schritt,aufruf,
 min(zeitpunkt) von,max(zeitpunkt) bis,
 string_agg(ergebnis,' → ' ORDER BY n DESC) folge,
 bool_or(ergebnis='FAIL') AND bool_or(ergebnis='PASS') instabil
 FROM history CROSS JOIN report_settings WHERE n<=samples
 GROUP BY suite,variante,testversion,anwendungen,testfall,schritt,aufruf;
