# Arbeitsverlauf und Wiederaufnahme

**Stand nach M08** · [Lokaler Abschluss und Betriebsanleitung](MVP-Abschluss.md) · [Testbilanz](MVP-Testbilanz-Admin.csv) · [Offene Nachweise](Offene-Fragen.md) · [Wiederaufnahme](Wiederaufnahme.md)

**Ausgangslage bei Projektbeginn** · Nur der Plan liegt vor. Alle Teilziele, Prüfungen und Sichtprüfungen sind offen. Nächster Schritt ist der Aufruf von `python3 .AGENTS/tools/plan.py` im Projektstamm.

Pro Arbeitsabschnitt einen Eintrag ergänzen. In status.json unter tasks den Zustand und den Verweis im Feld evidence eintragen. Für blockiert den konkreten Grund im Feld reason angeben. Als evidence dient ein vorhandener relativer Dateipfad ab Projektstamm, z. B. .AGENTS/05-nachweise/T01.md. Keine personenbezogenen Daten oder Geheimnisse protokollieren.

In Kriterien.csv und Wiederholungen.csv nur die Spalten ab Testpfad pflegen. Kommagetrenntes UTF-8-CSV beibehalten. Lokal und Extern getrennt mit offen, bestanden, fehlgeschlagen oder begründet nicht erforderlich bewerten. Lokale Tests für alle Kriterien vorsehen, auch Rechen- und Vertragsprüfungen für spätere Realmessungen. Die Bestätigung durch Menschen bleibt bis zur tatsächlichen Rückmeldung offen. Die automatische Vorführung wird im Feld demo des jeweiligen Meilensteins als bestanden oder fehlgeschlagen vermerkt, die menschliche Prüfung separat im Feld sicht.

## Kopiervorlage

- Datum, Teilziel, Stand oder Snapshot und geänderte Module
- Betroffene Kriterien und Entscheidungstabellen
- Ausgeführte Befehle, Exitcodes, beobachtete Ergebnisse und Belegpfade
- Geprüfte Fehlerfälle, Wiederholung, Rechte und verbleibende Risiken
- Technische Entscheidung und Begründung
- Offene externe Belege, fehlender Zugang und konkrete Konsequenz
- Für Vorführungen Start, URL, Benutzerrolle, Testdaten, Beobachtung und Stopp
- Nächste Aktion und noch nicht gesicherte Arbeiten

## Register und Erstprüfung

Im Kriterienregister bedeutet Teilziel die Erstprüfung, „Wiederholt in“ enthält die späteren Kennungen durch Leerzeichen getrennt. Das Feld Extern bleibt unabhängig. Im Wiederholungsregister gibt es eine eigene Zeile pro Kriterium und Ziel. Laufende Prüfungen nicht als bestanden markieren, frühere Nachweise nicht überschreiben. Für lokal_ok muss jede im Plan fällige Zeile Lokal = bestanden tragen. T32 prüft alle zuvor eingeführten Kriterien erneut. Bei Übernahme eines begonnenen Projekts die Erstprüfungen über die Kriterien-ID abgleichen. Bereits abgeschlossene Ziele mit fehlenden Pflichtprüfungen und ihre abhängigen Nachfolger neu bewerten. Frühere Simulationen ersetzen integrierte Nachweise nicht. Bei fehlenden realen Betriebsnachweisen bleibt die externe Abnahme offen.

## MVP-Stufe

Das Kriterienregister enthält die Spalte Stufe mit den Werten MVP, teilweise und später. Sie folgt der [MVP-Definition](../01-soll/MVP.md), und das Prüfskript vergleicht beide. Im Wiederholungsregister steht Stufe je Zeile (MVP oder später). Ein Teilziel kann mit dem Status `mvp_ok` abgeschlossen werden, wenn alle fälligen Zeilen mit Stufe MVP oder teilweise den Nachweis tragen. Zeilen mit Stufe später sind dafür nicht nötig. Ein Teilziel ohne fällige MVP-Zeile entfällt im MVP und braucht keinen Status. Vorgänger müssen für `mvp_ok` und `aktiv` mindestens `mvp_ok` sein, für `lokal_ok` weiterhin `lokal_ok`. Nach dem MVP führt das Prüfskript den Vollausbau bis `lokal_ok` aller Teilziele fort. Wird die MVP-Definition geändert, Register und Prüfskript im selben Schritt anpassen.

## Belegprüfung

Die Federführung schließt keine späteren Kriterien ab. Jeder fällige Fall benötigt Lokal = bestanden sowie vorhandene relative Dateipfade für Testpfad und Beleg. Im UTF-8-Beleg pro Prüfung eine Zeile mit Ziel und Kriterium als getrennten Wörtern, etwa „T25 REPORT-005-A03 bestanden“ mit konkreter Beobachtung. Bei Wiederaufnahme Nachweise anhand von Teilziel und Kriterium zuordnen und geänderte Szenarien erneut prüfen. Ein früherer Beleg für eine andere Aufgabe ersetzt den aktuellen Nachweis nicht.

## 2026-12-21 · M01 / T01 in Arbeit

- Ausgangsstand ohne Anwendung. Plan konsistent mit 29 MVP-Zielen und 351 Prüfungen. T01 first NFR-007-A01, repeat leer.
- Python 3.9.6, Docker Desktop arm64, Compose 5.8.1. Keine Hostinstallation. Werkzeugimages mit uv, pnpm und Chromium erstellt. Playwright auf 1.66.0 passend zum Browser korrigiert. Internes Docker-Netz veröffentlichte keinen Port, deshalb Caddy ausschließlich an Loopback. Lokale Health-Antwort auf Port 8080 geprüft.
- Zwischenstand in apps, deploy, tests, demo, tools und README. Wiederaufnahme mit `python3 tools/dev.py check T01`. Metabase-Schlüssel und Neustart mit gleichzeitig laufendem Demoprojekt prüfen. Keine realen Systeme kontaktiert.

### [T01 bestanden](T01.md)

- Installation und zwei Prüfungen lokal grün, keine Wiederholungszeile fällig. M01 noch offen. Nächster Schritt T02 gemäß Plan, ACCESS-001-A01, ACCESS-001-A02 und ACCESS-009-A01, repeat leer. Kommando nach Umsetzung `python3 tools/dev.py check T02`.

## 2026-12-21 · M01 / T02

- T01-Snapshot af8dd68. T02 aktiv. Migration 002, Authentifizierung mit Argon2id, sitzungsbezogene Rechte aus PostgreSQL und Kontenverwaltung über Vue. Lokale Geheimnisse außerhalb von Git, RF Secret und Sperre für Bilddaten am Export. Entra-Migrationsweg im README. Echte Identitätsanbindung und KI-Ausgang noch nicht Gegenstand der lokalen Prüfung.
- Aufbaufehler beim generischen 204-Rückgabewert korrigiert. Browser zeigt Anmeldeformular und Version. Wiederaufnahme mit `python3 tools/dev.py check T02` und Kontrolle aller drei Erstprüfungen.

- [T02 bestanden](T02.md). check T02 Exit 0. Nächster Schritt T03, neun Erstprüfungen, repeat leer.

## 2026-12-21 · M01 / [T03 bestanden](T03.md)

- T02-Snapshot 529a0b7. Neun Erstprüfungen, repeat leer. check T03 Exit 0. Native Auswahl und Ergebnis-API, installierbares Paket, Git-Referenz und versionierte JSON-Verträge. Browser erhält explizit den Chromium-Pfad des fixierten Werkzeugimages. Kein Browserdownload zur Laufzeit.
- Weiter T04. Erstprüfungen EXEC-032-A01 bis A05, A08, A09, A12, A13, CREATE-011-A02, REPORT-006-A01, REPORT-008-A01, REPORT-011-A01 und A03. Wiederholung EXEC-033-A01. Echter M365-Spike ohne Zieladresse und Testkonto offen. Kein externer Schreibzugriff.

## 2026-12-21 · M01 / T04 in Arbeit

- T03-Snapshot a9bdd71. Migration 003, Webauftrag mit Git-Abgleich, Worker über private Docker-Exec-Verbindung, separater CLI-Starter und sitzungsbezogener Unix-Socket. Nur der Starter konstruiert den Docker-Aufruf aus festem Profil und Image-ID. Kein Runtime-Socket im Container. Netzwerk none, lokaler QS-A-Prozess im isolierten Netzwerk-Namensraum. Temporärer Versuchsaufbau aitf-check-1234abc0, getrennt von aitf-m01.
- Bei direkter Probe erst zu früher Navigationsbeginn und Namenskollision Sleep im Login-Keyword. Dienstbereitschaft und Import korrigiert. Lokaler API-Versuch ergab HTTP 202, zwei Listener-Schritte, zwölf erfolgreiche Livebildabrufe und PASS. Anschließend von Einzelbildern auf CDP-Screencast umgestellt. Neuer Teststand noch offen.
- Wiederaufnahme mit `python3 tools/dev.py check T04`. UI, MFA, Kontrolle, Isolation, Fehler und Wiederzustellung belegen. Vorführung erst nach erfolgreicher Regression. M365-Ziel, QS-Testkonto und separater Linux-Host noch offen.

- CDP-Bildweg im isolierten Browser geprüft. Bei parallelem Image-Wechsel konnte ein älteres Testprojekt den vormals gebundenen Digest nicht mehr starten. Testlauf meldete drei Fehler. Je Projekt jetzt ein eigenes Image-Tag zur Aufbewahrung des gebundenen Stands. Temporären Versuchsaufbau nach Auswertung entfernt. [Gesammelte Fragen](Offene-Fragen.md).

- Die ersten beiden vollständigen T04-Läufe erreichten jeweils 23 von 24 Tests. Der API-Ablauf mit 13 Sekunden MFA-Wartezeit und 12 Sekunden RF-Testtimeout bestand. Der Browser-Klick nach erneutem Öffnen traf den außerhalb des sichtbaren Bereichs liegenden Simulator nicht. Feste Bildproportion, Scrollen vor dem Klick und gesonderte Tab-Probe ergänzt. Auswirkungen der Bildposition und Regression mit check T04 weiter prüfen. Noch keine Freigabe des Meilensteins.

- Zwischenstand a79f9ca. UI-MFA nach Scrollen in der Einzelprobe erfolgreich. Neuer Tab mit sofortiger Detailnavigation veränderte den Robot-Ablauf (Timeout beim Öffnen). Neuen Tab deshalb auf der Auftragsauswahl beginnen lassen. Übernahme und Tabwechsel bestanden in der Einzelprobe. Bei mehreren großen parallelen Prüfprojekten weitere Zeitüberschreitungen. Den Teststand jetzt projektweit per Tag festhalten und vollständige Läufe nacheinander auswerten. T04 bleibt bis zur fehlerfreien Regression aktiv.

- [T04 lokal im MVP bestanden](T04.md). Snapshot 2f2fe1c, check T04 Exit 0, 25 Tests. Den ersten fehlgeschlagenen verify-Lauf durch eigene Wiederholung am Snapshot überprüfen. Echter Spike bleibt offen.

## 2026-12-21 · M02 / T05 aktiv

- Direkte Voraussetzungen T02 und T03 erfüllt. Erstprüfungen MANAGE-001-A01, MANAGE-002-A01, MANAGE-008-A01 und MANAGE-009-A01, keine Wiederholung. Katalog und Git-Adapter begonnen, noch nicht eingebunden. Nächster Befehl nach Ergänzung der UI und Tests `python3 tools/dev.py check T05`.

### [M01 automatisch bestanden](M01.md)

- Separater Snapshot 2f2fe1c. verify M01 Exit 0 mit 25 bestandenen Tests. demo M01 Exit 0, Health auf Port 8080 bereit. Sichtprüfung offen. Das Prüfprojekt wurde getrennt entfernt.
- T05 erste Teilprobe erkannte eine doppelte Keyword-Definition in v2 und mehrdeutige Beschriftungen. Gemeinsame Implementierung in basis.resource extrahiert, Versionen separat gebunden und eindeutige Formularrollen gewählt. Neue Komplettprüfung ausstehend.

- [T05 bestanden](T05.md). Prüfung des Stands 4eb2f9c einschließlich aller Vorgänger mit Exit 0. Katalog als eigener Git-Zweig ohne Laufzeitaktivierung. Nur strukturierte freigegebene Parameterwerte im Versionsverlauf.

## 2026-12-21 · M02 / T06 aktiv

- Geprüft wurden die Listen first (CREATE-009-A01, A02, CREATE-011-A01, CREATE-012-A01, CREATE-013-A01) und repeat (leer). Zweiter, unabhängiger Auftragskanal für Dry-Runs, statische Positivliste und versionierte Ressourcenprüfsummen. Robocop 9.5.1 mit uv im Container fixiert. CLI-Vorprobe mit python3 tools/dev.py validate ergab passed. Aktueller Befehl `python3 tools/dev.py check T06`. Änderungen in apps, deploy, tests, tools, requirements und zugehörigen Nachweisen.

- [T06 bestanden](T06.md). Stand 22a129c, Exit 0 mit 34 Tests einschließlich Portalprüfung, CLI und Netzprobe.

## 2026-12-21 · M02 / T07 aktiv

- Erstprüfungen MANAGE-003-A01 und MANAGE-010-A01, Wiederholung MANAGE-003-A02. T05 und T06 bestanden. Geplant sind unabhängige Git-Entwürfe mit atomarer Versionsprüfung in PostgreSQL, strukturierter Fachansicht und CodeMirror für Admins. Nach Implementierung und Browsertests mit `python3 tools/dev.py check T07` fortsetzen.

- T07 Teilprobe im separaten Docker-Projekt. Admin-Editor, erneutes Öffnen, Syntaxfehler, Schritt-ID und Messwert im nativen RF-Ergebnis bestanden. Fachanwenderprüfung traf zunächst auch den Text „Bestand prüfen“. Eindeutige Schaltflächenrolle gewählt und Einreichung sowie Schreibkonflikt erfolgreich wiederholt. Vor dem Abschluss vollständigen Lauf mit `python3 tools/dev.py check T07` auswerten. Änderungen an apps, packages/rf, demo, deploy, examples, tools/dev.py, tests und README.

- Der erste check T07 scheiterte beim zweiten Start des Seed-Containers mit Git-Exit 128. Im gleichen Container reproduziert. Temporäres Klonverzeichnis pro Start statt festem Pfad und Aufräumen beim Beenden. Zweifacher Start danach erfolgreich, weiterhin ein Katalogcommit. Vollständige Regression erneut ausführen.

- Upgradeprobe von T06 aus einem git archive von 22a129c im neuen Image a901aed. Zweimal demo/seed.sh im gleichen Container, unverändertes main, genau ein zusätzlicher Commit auf catalog, statische Prüfung erfolgreich. Beim Wiederanlauf eines unterbrochenen Tests zuerst Status und Containerliste prüfen.
- Ergänzende maschinenlesbare [T05](T05.json)- und [T06](T06.json)-Belege aus den Protokollen erzeugt. `python3 tools/evidence.py PROTOKOLL COMMIT` filtert auf Testnamen, Status und Dauer. Es verändert keine Register. Auch Fehler werden übernommen. Validiert an 29 und 34 erfolgreichen Tests, einem älteren fehlgeschlagenen T04-Lauf und zwei ungültigen Eingaben.

- [T07 bestanden](T07.md). Vollständige Wiederholung auf a901aed mit 37 Tests und Exit 0. Zusatzprobe für Kommentare, CRLF und mehrdeutige Argumente ebenfalls erfolgreich.

## 2026-12-21 · M02 / T08 aktiv

- T04 und T07 erfüllt. first und repeat geprüft. MANAGE-013-A01 entfällt im MVP. Fällig sind zehn Erstprüfungen und EXEC-032-A02, EXEC-032-A05 sowie EXEC-032-A12 als Wiederholung. Nächste Schritte sind die lokale Metabase-Vertragsprobe mit dem Schema der fixierten Installation, Freigabe und Start des exakten Git-Stands sowie `python3 tools/dev.py check T08`. M02 bleibt offen.

- T08 Zwischenstand. Freigabe, Aktivwechsel, Abbruch und Rechteverlust im isolierten Prüfprojekt in vier Tests bestanden. Reportprüfung nach Korrektur einer doppelten httpx-Kontextöffnung in zwei Tests bestanden. Konten über die installierte Metabase-API angelegt, gesperrt und reaktiviert. Direktzugriff abgemeldet abgewiesen. Im ersten Metabase-Versuch konnte Docker Desktop einen wiederverwendeten Pfad nicht einbinden. Neues eigenes Projekt mit frischen Verzeichnissen erfolgreich. Keine externen Adressen oder SMTP-Verbindung. [Grenzen des Erstzugangs und der Administratorgruppe](Offene-Fragen.md). Änderungen in apps, tools, examples, demo, deploy und tests. Nächster Befehl `python3 tools/dev.py check T08`. Gesamtprüfung und Vorführung stehen aus.

- Nach der Probe gegen die Metabase-Berechtigungsgruppen zusätzliche Sperre im veröffentlichten Berichtsportal ergänzt. Caddy prüft für die API jede Sitzung beim internen Kontodienst. Ein Test fordert auch mit der privilegierten Verwaltersitzung eine harmlose Abfrage an. Der Start muss bei ausbleibender Sperre fehlschlagen. Integrationsprüfung um Änderung der indirekten Ressource und tatsächliche Anzeige mit zwei persönlichen Sitzungen ergänzt. Stand 57bca68 wird noch separat geprüft. Danach erneut `python3 tools/dev.py check T08` für den aktualisierten Stand ausführen.

- [Vollständige Vorprobe](T08-Vorprobe.json) auf 57bca68 mit `python3 tools/dev.py check T08`, Exit 0, 43 Tests in 173,18 Sekunden. Der Browser-Proxy des beendeten Testprojekts war wegen des Compose-Profils noch aktiv. Mit dem expliziten Profil browser ausschließlich im eigenen Prüfprojekt beendet. Stopp und Aufräumen berücksichtigen dieses Profil ab 3ada9f1. Caddy-Konfiguration mit caddy validate geprüft. Erneute Gesamtprüfung auf 3ada9f1 gestartet. Beleg erst nach bestandener Prüfung abschließen.

- [T08 im lokalen MVP bestanden](T08.md). Stand 3ada9f1, Exit 0, 43 Tests inklusive der neuen Browser- und Zugriffstests. Über git archive in .local/m02-3ada9f1 isoliert. Von dort `python3 tools/dev.py verify M02` und bei Erfolg `python3 tools/dev.py demo M02` ausführen. Status der Vorführung nach Auswertung nachtragen. Menschliche Sichtprüfung und externe Belege offen.

## 2026-12-21 · M03 / T09 aktiv

- Voraussetzungen erfüllt. Erstprüfungen EXEC-017-A01, EXEC-017-A02, EXEC-018-A01, EXEC-019-A01 und EXEC-022-A01 für Web. EXEC-020-A01 folgt später. Wiederholungen EXEC-033-A01 und ACCESS-002-A02. Nächste Arbeit ist das versionierte Umgebungs- und Variantenmodell mit genau einer Kombination je Start. Nächster Gesamtbefehl nach Einbindung `python3 tools/dev.py check T09`.

- T09 Zwischenstand. Separate Git-Konfiguration, versionierte Startwerte, Admin-Masken und RF-Variablen im Modell und in beiden Runnerprofilen. Lokale Teilprobe mit echten Webläufen in QS-A und QS-B bestand einschließlich Parameterwechsel während der Ausführung und erneuter Zustellung. Die erste Browserprobe traf den Bereichswähler nicht eindeutig. Barrierefreie Beschriftung ergänzt und die drei UI- und Validierungsprüfungen erfolgreich wiederholt, einschließlich 100 / 10 / 00. Die vollständige Prüfung `python3 tools/dev.py check T09` steht aus. M02 läuft unabhängig auf dem archivierten Stand 3ada9f1. Erster verify-Abschnitt mit 25 Tests bestanden, zweiten Abschnitt und die Demo getrennt auswerten.

### [M02 automatisch bestanden](M02.md)

- 3ada9f1. verify M02 und demo M02 mit Exit 0. Zwei getrennte Prüfprojekte mit 25 und 43 Tests. Portal auf 60808, Berichtsportal auf 3000. Sichtprüfung offen.
- Die gleichzeitig angelaufene T09-Prüfung auf 08edbaa scheiterte bei der späteren Portbindung des Berichtsportals, weil beide Projekte vor dessen Start Port 3000 gewählt hatten. Das Prüfprojekt wurde abgeräumt, die Vorführung blieb erhalten. Prüfprojekte verwenden jetzt für beide lokalen Zugänge getrennte dynamische Ports. Nächster Befehl `python3 tools/dev.py check T09`.

- [T09 bestanden](T09.md). Prüfung auf 7b360f3 mit 47 Tests und Exit 0. Git-Upgrade und PostgreSQL-Teilrücksicherung separat dokumentiert. Beide laufenden Vorführungen blieben erreichbar. CLI-Probe im gebundenen Prüfimage lieferte für QS-B die getrennten Kennungen 1000, 2000, 02 und 00. Der erste Aufruf gegen ein altes, anders getaggtes Image kannte das neue Modul noch nicht.

## 2026-12-21 · M03 / T10 aktiv

- Voraussetzungen erfüllt. first mit EXEC-004-A01, EXEC-005-A01 bis A05, EXEC-007-A01, EXEC-015-A01, EXEC-016-A01 und A02, repeat mit EXEC-033-A01 und A03 geprüft. Nächster Schritt ist die Entscheidungsfunktion für Start, Warten und endgültige Blockierung. Danach Git-Editor und reale Weitergabe im Lauf. Gesamtbefehl `python3 tools/dev.py check T10`.

- T10 Zwischenstand. Gerichtete Abhängigkeiten, versionierte Scopes, echte Ausgabe der gelesenen Auftragsnummer, Herkunft und Übergabe an die Folgeausführung. Sechs Teilprüfungen in 67,68 Sekunden bestanden. Darunter QS-A und QS-B jeweils in einem eigenen Lauf, fehlendes Pflichtfeld und fehlschlagende Quelle. Beide Fälle blockierten die Folge ohne Runner und ließen die Bestandsprüfung abschließen. Separate PostgreSQL-Probe zu „Verpasst“ mit Rücknahme der Testtransaktion bestanden. Noch ausstehend ist `python3 tools/dev.py check T10`. Geändert sind apps, demo, deploy, examples, packages/rf, tests und tools.

- T10 Nachprüfung. `sh tests/upgrade/probe.sh .local/t09-f0154fe` gegen das Git-Archiv f0154fe mit Image aus 4df6167 erfolgreich. Der zweite Start erzeugte keine neuen Refs. PostgreSQL übernahm das synthetische Konto, Rücksicherung in eine leere Datenbank mit pg_restore erfolgreich. Erste separate Browserprobe mit sap, admin und team erfolgreich. Wiederholung mit absichtlich verzögerter Antwort erkannte den Beschäftigt-Zustand und den Konflikt, lief anschließend beim Wechsel zwischen Läufen ins Zeitlimit. Die Navigation verwirft jetzt veraltete Poll-Antworten. Beim gleichzeitigen Gesamtcheck in 4df6167 lief REPORT-006-A01 nach 38 Sekunden ins Zeitlimit. Der Selektor „Szenario“ für EXEC-032-A03 war mehrdeutig. Scope-Auswahl umbenannt und Vorprüfung der drei Rollen in tests/test_T10.py integriert. Bis zur Wiederholung von `python3 tools/dev.py check T10` steht der gemeinsame Stand einschließlich T04 und T08 unter Vorbehalt. Keine Änderung der Prüffristen.

- 21.12.2026 T10 Erstlauf 4df6167 mit `python3 tools/dev.py check T10` fehlgeschlagen. [51 bestanden, drei Fehler](T10-Erstlauf.json) in 339,36 Sekunden. T04 und T08 betrafen dieselbe mehrdeutige Auswahl, dazu REPORT-006-A01. Alle sieben T10-Tests bestanden. Wiederholung im isolierten Git-Archiv .local/t10-da55e39 mit demselben Befehl, Protokoll /tmp/aitf-T10b.log. T10 bleibt aktiv. Für den nächsten Schritt liegen Testentwürfe zu den T11-Fristfällen in .local/t11-draft. Keine Abnahme von T11 vor grünem T10.

- Zwischenstand 17:01. Die drei zuvor fehlgeschlagenen Prüfungen sind im neuen Lauf grün, Gesamtergebnis noch offen. Wiederaufnahme mit `tail -8 /tmp/aitf-T10b.log` und `python3 .AGENTS/tools/plan.py`. T10-Prüfnotizen in .local/T10-Beobachtungen.md. Erst nach erfolgreichem Gesamtcheck Belege und Status fortschreiben. Im getrennten Entwurf .local/t11-draft liegen Migration 009, Profile, Ausführungsgrenzen, serielle Fristentscheidung, Neustart, UI und Testentwürfe gegen da55e39. Die Listen first/repeat und die MVP-Einschränkungen für T11 sind geprüft. Stand vor der Integration mit Ruff und mypy in Docker ohne Fehler. Isolierte Vorprobe `python -m pytest -p no:cacheprovider -q tests/test_T11.py -k native_timeout` im netzlosen Werkzeugcontainer mit PYTHONPATH=/src/packages/rf:/src erfolgreich. Nach Freigabe des Vorgängers und Aktivierung von T11 mit `python3 .local/apply-t11.py` die vom Basisstand abweichenden Dateien übernehmen. Anschließend `python3 tools/dev.py check T11`. Kein Beleg für die integrierte Laufsteuerung bis zur echten Ausführung.

- 21.12.2026 [T10 bestanden](T10.md) in da55e39. `python3 tools/dev.py check T10` im Git-Archiv bestand mit 55 Tests in 318,15 Sekunden, Exit 0. Alle betroffenen Vorgänger erneut grün. Zehn erstmalige und zwei wiederholte Nachweise im MVP. Zwischenergebnisse aus dem Browser über fest zugeordnete Felder und Ausführungs-IDs übergeben, da Robot-Prozesse keine gemeinsame Sitzung haben. Manuelle und reale QS-Prüfung offen. Weiter mit T11.

## 21.12.2026 · T11 aktiv

- Voraussetzungen und Zuordnungen gemäß plan.json geprüft. Im MVP zehn Erstprüfungen und acht Wiederholungen. EXEC-003-A01 und EXEC-023-A01 auf serielle Abläufe beschränkt. EXEC-006-A03, EXEC-021-A01 und ACCESS-005-A04 im Vollausbau.
- Aus dem geprüften Entwurf in den Arbeitsbaum übernommen. Profile und Prozessgrenzen werden bei Annahme im Plan eingefroren. PostgreSQL verwaltet die Startfristen. Der Robot-Runner misst seine Dauer mit monotoner Uhr ab Prozessstart und lässt die Anmeldephase aus. Testfälle für die Fristgrenze und das Verhalten bei ausgebliebenem Ergebnis nutzen zurückgerollte Transaktionen. Geänderte Module in apps, packages/rf, deploy, demo, tests, tools und examples sowie README. `TARGET_IMAGE=aitf-check-a011bbbb:runner sh tests/upgrade/probe.sh .local/t10-da55e39` erfolgreich. Wiederholter Git-Start unverändert, Migration 009 und pg_restore in leere Datenbank erhalten die Zuordnung SAP.
- Integrierte Vorprüfung im separaten Compose-Projekt aitf-check-a011bbbb mit `python -m pytest -p no:cacheprovider -sq tests/test_T11.py` im Testcontainer. Protokoll /tmp/aitf-q11.log prüfen. Vor Abschluss `python3 tools/dev.py check T11` ausführen.

- Vorprüfung bba8d9e ergab 10 bestanden, 1 fehlgeschlagen in 133 Sekunden. Startgrenze des laufenden Prozesses löste aus, aber ein unvollständiges Ausgabepaket überschrieb den Abbruchgrund mit „Ergebnis unlesbar“. Die Ergebnisübernahme läuft nun in einer eigenen Untertransaktion. `python -m pytest -p no:cacheprovider -sq tests/test_T11.py -k 'incomplete_xml or no_result'` mit eingebundenem Korrekturstand im Testcontainer bestand zweimal. Der fehlgeschlagene durchgängige Fall wird im Gesamtcheck wiederholt. Nächster Befehl `python3 tools/dev.py check T11`, Protokoll /tmp/aitf-T11.log.

- T11 Gesamtprüfung auf Git-Archiv .local/t11-d157ed3 gestartet, Log /tmp/aitf-T11.log. Zur Wiederaufnahme `tail -8 /tmp/aitf-T11.log`, dann `python3 .AGENTS/tools/plan.py`. Notizen für die spätere Zuordnung in .local/T11-Beobachtungen.md erst mit dem endgültigen Stand abgleichen. T11 bleibt aktiv.
- Getrennter Entwurf zur nächsten CLI-Prüfung in .local/t12-draft. Zuordnungen first und repeat von T12 geprüft. MVP-Umfang nur EXEC-009-A01 und ACCESS-004-A01, alle Wiederholungen im Vollausbau. Vorproben mit dem temporär erweiterten App-Image aitf-offline:d157ed3 und Git-Commit d157ed3. Bestandsprüfung in QS-A und Kundenprüfung in QS-B jeweils Exit 0 ohne Netzwerk. Unbekannte Suite abgewiesen. Die Prüfsummen aller drei Dateien des ersten Pakets und beide Laufkennungen stimmten. Verwende nach T11 tools/dev.py, tools/robot_cli.py, apps/runner/offline.py und tests/test_T12.py aus dem Entwurf, übernehme README-section.md ins Handbuch und prüfe mit `python3 tools/dev.py check T12`. Die drei Browseraufrufe und die Integration sind noch offen.

- 21.12.2026 [T11 bestanden](T11.md). `python3 tools/dev.py check T11` im Git-Archiv d157ed3 bestand mit 67 Tests in 436,58 Sekunden, Exit 0. Erstprüfungen und Wiederholungen einschließlich Zeitgrenze bei unvollständiger Ausgabe und kontrolliertem Neustart grün. Keine parallelen regulären Prozesse. Weiter mit T12.

## 21.12.2026 · T12 aktiv

- MVP-Prüfpfade für EXEC-009-A01 und ACCESS-004-A01 nach Abgleich mit plan.json und den beiden Registern. Die Katalog-Suites nutzen die zugelassenen RF-Ressourcen. Die beiden verwalteten Browserreferenzen nutzen die bestehende lokale Anmeldung mit CDP. Der CLI-Starter übergibt einen ZIP-Export einer konkreten Git-Fassung an einen unprivilegierten Container ohne Netzwerk. Keine Anbindung an Verwaltung, KI, echte Anmeldedaten oder QS.
- Neue Module tools/robot_cli.py, apps/runner/offline.py und tests/test_T12.py. tools/dev.py führt vor dem Start des Prüfprojekts die fünf isolierten Aufrufe gegen eine temporäre Git-Kopie aus. Das Testprojekt vergleicht die Pakete mit der Git-Fassung. Keine Migration. Ruff und mypy fehlerfrei. `python3 tools/dev.py check T12` im Git-Archiv, Protokoll /tmp/aitf-T12.log. Danach M03 prüfen.

- Zwischenstand T12 auf 6a3d694. Alle fünf Aufrufe der CLI in Containern ohne Netzwerk lieferten vor dem Start des Testportals achtmal PASS. [Git- und Paketzuordnung der CLI](T12-CLI.json) aus dem temporären Prüfordner mit Prüfung der Kennungen und aller 15 Prüfsummen erzeugt. `tail -8 /tmp/aitf-T12.log` zeigt den laufenden Gesamtcheck. Nach Abschluss `python3 .AGENTS/tools/plan.py` und bei Erfolg im Archiv .local/m03-6a3d694 mit `python3 tools/dev.py verify M03` fortfahren, dann `python3 tools/dev.py demo M03`.
- T13 hat T08 als direkte Voraussetzung. Die Entwürfe für die nächste unabhängige Strecke liegen in .local/t13-draft auf Basis von 6a3d694. Tests und Änderungen in apps, demo, tools, examples, packages/rf und README. Vorprobe der Zeitmessung mit den fünf nativen XML-Ausgaben von T12 in einem isolierten Container. Beim Schritt S01 der Auftragsprüfung 6131,454 ms Gesamtzeit und 124,359 ms Reaktion einschließlich Abzug der im damaligen Stand noch zwischen Klick und Messung liegenden Testpause. Die Fehlerfälle der neuen Fassung müssen noch durch den Browser. Keine Statusänderung für T13 bis zur Übernahme.

- 21.12.2026 [T12 bestanden](T12.md). `python3 tools/dev.py check T12` auf 6a3d694 mit Exit 0. 69 Tests in 423,37 Sekunden und alle CLI-Proben erfolgreich. Beide fälligen MVP-Teilkriterien belegt. Keine Übernahme externer CI-Ergebnisse.
- M03 auf Git-Archiv 6a3d694 mit fixierten Abhängigkeiten. Gesamtverifikation im Ordner .local/m03-6a3d694 mit `python3 tools/dev.py verify M03`, Protokoll /tmp/aitf-verify-M03.log. Bei Erfolg Vorführung mit `python3 tools/dev.py demo M03` in demselben Ordner starten. M01 und M02 bleiben unberührt.

## 21.12.2026 · T13 aktiv

- Voraussetzungen erfüllt. first und repeat geprüft. Im MVP EXEC-011-A01, EXEC-012-A01, EXEC-014-A01, REPORT-010-A01 sowie MANAGE-003-A02. Keine Ausnahmen für sichtbare Fehlermeldungen und keine freiwillige Vorprüfung. T13 ermittelt die Reaktionszeit aus den nativen RF-Aufrufen und der Schrittkennung aus Git. Die Browserreferenz prüft die Nummer und vergleicht sie mit einer lokalen CPI-Antwort und der lokalen Salesforce-Auskunft.
- `TARGET_IMAGE=aitf-probe:t13 sh tests/upgrade/probe.sh .local/m03-6a3d694` mit erfolgreicher Git-Aktualisierung und DB-Teilrücksicherung. Format, Ruff und mypy fehlerfrei vor der Verfeinerung der Diagnose. Direkte RF-Läufe über /tmp/aitf-signal.sh in kurzlebigen Offline-Containern. Nummer leer und aktive Fehlermeldung führten zu FAIL und NOT RUN. Die abweichende Nummer 0000 trotz HTTP 200 führte nach erfolgreichem Lesen von 4711 zum Fehlschlag. Positiver Durchlauf mit 6179,395 ms Gesamtdauer und 155,289 ms Reaktion. Bei ausbleibender Navigation bisher nur Test-Timeout. Explizites Warten auf das Zielfeld ergänzt.
- Wiederaufnahme mit `tail -5 /tmp/aitf-verify-M03.log` für den weiterhin getrennten Meilensteinstand 6a3d694. Nach dem ersten Durchlauf erneute Vorprüfung von T13 mit /tmp/aitf-s13b.log und /tmp/aitf-q13.log im Projekt aitf-check-a013bbbb. Die Gesamtprüfung `python3 tools/dev.py check T13` bleibt ausstehend.

- T13 Zwischenstand. Im aktualisierten Offline-Browserlauf mit expliziter Feldprüfung meldete die ausbleibende Navigation „Auftragsfeld fehlt“ und das leere Feld „Auftragsnummer ist leer“, beide ohne REST-Aufruf. Normalfall zweimal PASS, UI insgesamt 6194,419 ms mit 161,253 ms Reaktion, REST 14,05 ms mit 11,715 ms Reaktion. Zwischenzeitlich Aufruffolge und Prüfung erlaubter Erfolgssignale ergänzt. Die erste integrierte Vorprobe hatte noch das Image vor dieser Ergänzung, die Tests dagegen schon den neuen Stand. Zwei bestanden, zwei fehlgeschlagen wegen fehlender Aufruffolge und nicht importierbarer Funktion signal. Temporäres Projekt entfernt. Erneut mit Image und Tests aus identischem Archiv prüfen. Vorheriger Prüfsatz im ersten Projekt von verify M03 mit 25 Tests in 133,87 Sekunden bestanden.

### 21.12.2026 · T13 und M03, Zwischenstand

- Vier T13-Prüfungen aus dem einheitlichen Git-Stand 3c2f1f8 im eigenen Docker-Projekt mit pytest und Chromium bestanden in 58,70 s, siehe /tmp/aitf-q13c.log. T13 bleibt bis zur Gesamtprüfung aktiv. Die Vorführung M03 arbeitet separat auf 6a3d694. In verify M03 sind die ersten zwei Projekte mit 25 und 43 Tests grün. Dritter Prüfsatz läuft noch.
- Getrennter Vorentwurf in .local/t14-draft. Geschäftsschlüssel in PostgreSQL vor Ausführung, eigener synthetischer Zielbestand pro Umgebung. Ein fehlender Eintrag ist von nachgewiesener Nichtausführung zu unterscheiden. Nur letztere erlaubt den erneuten Versand beim manuellen Neustart. Kein automatischer Retry. Migration aus der Kopie .local/t13-3c2f1f8 mit TARGET_IMAGE=aitf-check-a014aaaa:runner und sh tests/upgrade/probe.sh ../t13-3c2f1f8 durchlaufen. Git-Aktualisierung zweimal, das alte Konto war nach SQL-Update und Rücksicherung lesbar. Kein Eingriff in bestehende Vorführungen.
- Wiederaufnahme über `tail -5 /tmp/aitf-verify-M03.log /tmp/aitf-demo-M03.log /tmp/aitf-T13.log /tmp/aitf-q14a.log`. Die Prüfung von T13 aus .local/t13-3c2f1f8 ist nach dem Start der M03-Demo vorgemerkt. Falls noch kein Prozess läuft, aus diesem Verzeichnis `python3 tools/dev.py check T13` ausführen. Keine Statusänderung für T14 vor T13-Abschluss.

### 21.12.2026 · M03 im MVP-Umfang vorführbar

- [M03](M03.md) · In .local/m03-6a3d694 endeten `python3 tools/dev.py verify M03` und `python3 tools/dev.py demo M03` mit 0. Alle 137 Tests grün. Portal http://127.0.0.1:63115, Health-Abfrage auch bei M01 und M02 erfolgreich. Alle drei Sichtprüfungen offen.
- T13-Gesamtprüfung mit `python3 tools/dev.py check T13` im Archiv 3c2f1f8 gestartet. Weiter mit `tail -5 /tmp/aitf-T13.log`.
- T14-Vorprobe in .local/t14-draft. Zwei Tests bestanden, der Browser las nach „Test starten“ noch die vorige Bestellreferenz. Datenbankabgleich zeigte für Start und Neustart die gleiche neue Referenz. Synchronisation auf die vom POST zurückgelieferte Ausführungs-ID umgestellt. Browser und zusätzliche RF-Sperrprobe „unbekannte Referenz“ anschließend beide grün, 7,00 Sekunden. Bei verlorener Antwort, fachlicher Ablehnung, verspäteter und unklarer Wirkung je ein Versand. Nur nach bestätigter Nichtausführung zwei.
- T15-Vorprobe in .local/t15-draft auf Basis des T14-Entwurfs. Migration 011, lesende Proben in der separaten Warteschlange und Liste für manuelle Bereinigung. Zwei pytest-Browserfälle bestanden in 13,46 s, im Testprojekt nach Abschluss kein RF-Container mehr vorhanden. DB zeigte ein Probenergebnis und zwei erzeugte Objekte mit einer Bestätigung. Upgrade-Probe aus dem T14-Entwurf mit Git und Rücksicherung erfolgreich. Die Wegwerfprojekte beider Vorproben wurden nach der Prüfung abgebaut. Entwürfe erst nach erfolgreicher Prüfung ihrer Vorgänger übernehmen und vollständig prüfen.

### 21.12.2026 · Wiederaufnahme ab T13

- Die Docker-VM meldete bei vier gleichzeitig laufenden Metabase-Instanzen 838668 KiB verfügbaren Speicher. Im Minutenmittel stand die Verarbeitung wegen Speichermangel zeitweise zu rund 39 Prozent vollständig still. Die selbst gestarteten Projekte M01 und M02 hatten keine aktiven Portalsitzungen oder wartenden bzw. laufenden Ausführungen. Mit `python3 tools/dev.py stop M01` und `python3 tools/dev.py stop M02` in ihren jeweiligen Archiven gestoppt. Als das Netz des T16-Wegwerfprojekts wegen ausgeschöpfter Docker-Subnetze nicht mehr angelegt werden konnte, beide gestoppten Projekte mit Compose down ohne -v abgebaut. Alle acht benannten Datenvolumes per docker volume ls bestätigt. Wiederstart aus .local/m01 bzw. .local/m02-3ada9f1 mit dem jeweiligen Demo-Befehl. Für die laufende Vorführung M03 bleibt http://127.0.0.1:63115 verfügbar.
- Erster Durchlauf T13 im Archiv 3c2f1f8 noch aktiv. Fehlgeschlagene MFA-Wiederverbindung im T04-Test. Laut DB Anmeldung 16:45:06 UTC, Frist bis 16:45:26, tatsächlicher Abschluss 16:53:49. Gemessene pytest-Dauer lediglich 15,532 Sekunden. Keine Frist verändert. Unveränderte Gesamtwiederholung im Anschluss eingeplant. `tail -6 /tmp/aitf-T13.log /tmp/aitf-T13b.log` und beim Wiederaufnehmen die laufenden Prozesse prüfen.
- Getrennte Git-Stände für die Weiterarbeit. Erst nach erfolgreicher Gesamtprüfung des jeweiligen Vorgängers das nächste Ziel aktivieren und mit `git cherry-pick 53f20b5` für T14, danach e045866 für T15 und b79cbad für T16 übernehmen. Vor jeder Übernahme lokale Änderungen prüfen. Die lokalen Verweise refs/aitf/t14 bis refs/aitf/t16 sind ausschließlich Vorentwürfe. In keinem dieser Stände ist ein Ziel als bestanden eingetragen.
- T15-Abbruchprobe in der Docker-Vorprüfung des T16-Entwurfs bestanden in 2,41 Sekunden. Nach dem manuellen Abbruch trotz fehlender Antwort beide Datensätze in der Admin-Liste. T16-Ausfallprobe in einem eigenen Projekt mit tools.faults.loss und pytest bestanden in 10,95 Sekunden. Ein RF-Container während der Anmeldung beendet, Ursache im Browser angezeigt, abhängige Suite ohne RF blockiert, unabhängige erfolgreich. Ein zweiter Scope verpasste das Fenster. Neustart mit neuen Kennungen, Zugriff über alte Sitzung abgewiesen. Upgradeprobe aus T15 mit Kontorücksicherung durchgeführt. Noch ausstehend sind die kumulativen Prüfungen T14 bis T16 und die M04-Vorführung.

### 21.12.2026 · T13 – erneute Gesamtprüfung und isolierte Vertragsproben

- [Erster Gesamtversuch T13](T13-erster-Lauf.json) mit 72 bestandenen Prüfungen und einer fehlgeschlagenen MFA-Wiederverbindung in 421,15 Sekunden. Die verspätete Eingabe wurde mit HTTP 403 abgewiesen. Der zweite Versuch auf demselben Archiv 3c2f1f8 hat den betreffenden Fall bei unveränderter Frist in 26,252 Sekunden bestanden. `tail -5 /tmp/aitf-T13b.log` vor dem Abschluss prüfen. Keine Freigabe allein wegen der Einzelwiederholung.
- T17-Vorentwurf c8ca439 in refs/aitf/t17, aufbauend auf b79cbad. Echte RF-Setups, Teardowns, SKIP und Abbruchfolgen. Browser zeigte jede der beiden Abbruchfolgen doppelt. Zusätzliche Textausgabe entfernt, alle vier Prüfungen mit unveränderten Erwartungen in 29,17 Sekunden grün. Upgrade-Probe mit T16 und Rücksicherung bestanden. Noch keine kumulative Abnahme.
- T18-Vertragsprobe in der separaten Instanz aitf-mcp18-test mit demselben Metabase-Digest und ohne externen Netzwerkzugriff. Normale Sitzung am MCP-Endpunkt mit HTTP 401 abgewiesen. OAuth-Registrierung 201, Anmeldung im lokalen Chromium als separates technisches Konto, Zustimmung nur für agent:content:read und agent:query:run. Erster Test der Rückleitung mit Browserinterception lief in ein Zeitlimit. Mit echtem Loopback-Empfänger und geprüftem state gelang der Austausch. MCP 2025-03-26 über Streamable HTTP, 21 Werkzeuge. Zweifache Erneuerung und Suche ohne Browser im leeren Bestand erfolgreich. execute_query, execute_sql und question_write am lokalen Client abgewiesen. Container, temporärer Geheimnisspeicher und Netz nach der Probe entfernt. Keine produktive OAuth-Einrichtung. Interner TLS-Aufruf und gefilterte Referenzfrage noch zu prüfen.
- .local/t18-draft enthält Entwurf der Migration 012, vier Lesesichten und Dashboard-Einrichtung. Die erste Probe verwendete das T13-Image ohne booking.robot. Wiederholung mit TARGET_IMAGE=aitf-check-a018aaaa:runner und `sh tests/upgrade/probe.sh ../t17-draft` bestand inklusive Altkonto. Für die integrierte Vorprüfung /tmp/aitf-start18.log lesen. T14 bis T18 bleiben bis zur jeweiligen kumulativen Prüfung offen.

### 21.12.2026 · T13 im MVP abgeschlossen

- [T13](T13.md) · `python3 tools/dev.py check T13` in .local/t13-3c2f1f8 mit Exit 0. Alle 73 Tests in 427,80 Sekunden bestanden. Einschließlich unveränderter MFA-Wiederverbindung. Vier Erstprüfungen und eine Wiederholung belegt. Nur örtliche Simulatoren.

### 21.12.2026 · T14 aktiv

- Vorentwurf 53f20b5 übernommen. Erstprüfungen EXEC-027-A01 im MVP-Teilumfang sowie A02 und A03 fällig. Keine Wiederholungen. EXEC-026 folgt im Vollausbau. Nächste Gesamtprüfung mit `python3 tools/dev.py check T14` aus dem neuen Git-Archiv. Fortschritt in /tmp/aitf-T14.log.

### 21.12.2026 · T14 im MVP abgeschlossen

- [T14](T14.md) · `python3 tools/dev.py check T14` im Archiv b8df84a mit Exit 0. 77 Tests in 465,26 Sekunden. Drei Erstprüfungen belegt.
- Isolierter T18-Entwurf c7b4ba6. Nach Korrektur der Leserechte am öffentlichen CA-Zertifikat und der Parameter für get_content fünf Prüfungen in 18,61 s bestanden. Die gefilterte MCP-Frage über internes TLS enthielt die neue Ausführung für Abgeschlossen und schloss sie für Verpasst aus. Rechte und CSV mit zwei Metabase-Konten geprüft. Migration 012 mit Rücksicherung aus T17 erfolgreich.
- T19-Entwurf 8f0ea22. Zwei Prüfungen in 6,83 s. Der erzwungene Durchlauf mit python -m apps.worker.retention --restore bereinigte einen abgelaufenen Belegsatz im separaten Projekt. Migration 013 mit Rücksicherung aus T18 erfolgreich. Beide temporären Prüfprojekte wieder entfernt. Für T18 und T19 bleiben kumulative Abnahmen offen. Vorarbeit für T21 in .local/t21-draft, SDK nur im Docker-Image aitf-tools:t21.

### 21.12.2026 · T15 aktiv

- Entwurf e045866 übernommen. EXEC-030-A02 und CREATE-014-A01 im MVP-Umfang fällig, keine Wiederholungen. Für die Wiederaufnahme `tail -5 /tmp/aitf-T15.log` und den laufenden Prozess prüfen. Gesamtbefehl `python3 tools/dev.py check T15` aus dem Archiv des Aktivierungscommits.

### 21.12.2026 · Zwischenstand zur Wiederaufnahme während T15

- T15 im Archiv .local/t15-3577cc2 läuft, letzter beobachteter Test REPORT-011-A02 mit EXEC-033-A03 grün. Für die Wiederaufnahme zuerst `tail -5 /tmp/aitf-T15.log` und Prozessstatus prüfen. T16 nach Erfolg mit b79cbad übernehmen, danach M04 verifizieren. Die lokalen Referenzen refs/aitf/t17, t18 und t19 bauen nacheinander darauf auf. Immer nur den jeweiligen einzelnen Commit übernehmen.
- Isolierte T21-Vorarbeit ea9e153 auf Stand 8f0ea22. Die [Amber-Dokumentation](https://developers.ambersearch.de/api-reference/openai/introduction) bestätigt /api/beta/openai/v1 ohne Werkzeuge. Das OpenAI-SDK 3.74.1 im separaten Docker-Image aitf-tools:t21 gegen den lokalen Simulator eingesetzt. Keine echte Modellanfrage. Die Probe mit Migration 014 und Git-Update aus T19 sowie Altkonto nach Rücksicherung bestand.
- In der ersten Vorprüfung hatte der Test beim Benutzerwechsel noch die alte Sitzung. Bei der Fehlermeldung erschien das lokale synthetische Testkennwort im Playwright-Fehlertext. Das temporäre Protokoll wurde bereinigt. Cookies im Test explizit getrennt und die Prüfung auf die richtige Zugangszeile eingegrenzt. pytest maskiert registrierte Werte jetzt auch im Fehlertext. Absichtlich fehlschlagender Test mit Marker im Wegwerfcontainer bestätigte die Maskierung. In den geprüften temporären Logs der Dienste und Testläufe a, c, d und e waren anschließend keine der vier geschützten Testzeichenketten enthalten.
- `python -m pytest -p no:cacheprovider -sq tests/test_T21.py` im Prüfprojekt aitf-check-a021aaaa. Acht Prüfungen in 27,89 Sekunden grün. Vor und nach MFA getrennt geprüft, Browserbild beim zweiten Versuch nach dem Sperren nicht mehr empfangen. Bei ausgefallenem Modell bestand die reguläre RF-Bestandsprüfung. T21 bleibt bis zur kumulativen Prüfung offen. Die getrennte Fortsetzung für T22 liegt in .local/t22-draft. Drei Erstprüfungen und ACCESS-002-A02 als Wiederholung vorgesehen.

### 21.12.2026 · T15 im MVP abgeschlossen

- [T15](T15.md) · `python3 tools/dev.py check T15` in .local/t15-3577cc2 endete mit Exit 0. 80 Tests in 510,06 Sekunden. Die manuelle Bestätigung blieb bei Wiederholung unverändert. Auch nach Abbruch waren beide Datensätze sichtbar. Belege der getrennten Probe waren mit gültigen Prüfsummen abrufbar.

### 21.12.2026 · T16 aktiv

- Entwurf b79cbad übernommen. Erstprüfungen NFR-004-A01 und NFR-006-A01 im Teilumfang. Wiederholungen EXEC-032-A04 und A08, EXEC-033-A01 bis A03 und REPORT-011-A01. Die spätere Abnahme gegen den tatsächlichen Modellsimulator bleibt T21 zugeordnet. Ausfallprobe ausschließlich im Wegwerfprojekt. Wiederaufnahme mit `tail -6 /tmp/aitf-T16.log` und Prozessprüfung, Gesamtbefehl `python3 tools/dev.py check T16` im Archiv des Aktivierungscommits. Nach Erfolg verify M04.

### 21.12.2026 · Vorarbeiten für M06 während der Prüfung von T16

- T22 in refs/aitf/t22, 6528c22. Zwei Vorprüfungen in 3,78 s mit Git und Browser. Alte und neue Agentenzuordnung lieferten unterschiedliche Quellenstände. Der technische Lesezugang erhielt 403 beim Abruf eines gesperrten Dokuments, der lokale Dienst 405 beim Schreibversuch. Die Erstinitialisierung des Zweigs skills war bei der zweiten Ausführung unverändert. Rücksicherung des Altkontos erfolgreich.
- T23 in refs/aitf/t23, d2e5e53. Playwright Codegen mit Python-Ausgabe in einem netzlosen Container und Xvfb getestet. Für die Schaltfläche „Bestätigen“ entstand ein Rollen-Locator mit click(). Die interaktive Aufnahme verwendet die öffentliche Playwright-Schnittstelle und eine begrenzte Aktionsliste. Der erste RF-Start suchte Chromium 1255. Im vorgegebenen Image ist 1259 installiert. Beim Imagebau den vom installierten Playwright ermittelten Browserpfad verlinkt. Die Wiedergabe bestand, die Auswertung musste RF-Nachrichten von den geprüften Keyword-Aufrufen trennen. Im Anschluss beide Fälle mit unveränderter Reihenfolge grün. Migration 015 aus T22 und Rücksicherung erfolgreich.
- Gemeinsame Vorprüfung unter aitf-check-a023aaaa mit `python -m pytest -p no:cacheprovider -sq tests/test_T21.py tests/test_T22.py tests/test_T23.py` und Codegen-Probe. Alle zwölf Prüfungen in 35,77 s bestanden. Keine menschliche Sichtprüfung und kein Nachweis auf einem fremden Zielsystem. T21 bis T23 bleiben bis zu ihren kumulativen Abnahmen offen.
- Weiter mit `tail -6 /tmp/aitf-T16.log` und der Prozessprüfung. T16 läuft im Git-Archiv 51722e3. Die Vorarbeit in .local/t24-draft enthält zunächst nur die in Docker erstellte Lockdatei für die Dokumentenextraktion. Neun Erstprüfungen und 13 Wiederholungen laut plan.json. Abnahmen und Einzelbelege noch ausstehend.

### 21.12.2026 · T16 im MVP abgeschlossen, M04 in Prüfung

- [T16](T16.md) · `python3 tools/dev.py check T16` in .local/t16-51722e3 endete mit Exit 0. 81 Tests grün. Zwei Erstprüfungen und sechs Wiederholungen im MVP-Umfang belegt.
- M04 auf demselben Quellstand 51722e3 in .local/m04-51722e3. `python3 tools/dev.py verify M04` mit vier aufeinanderfolgenden Docker-Projekten, bei Erfolg anschließend `python3 tools/dev.py demo M04`. Bei Wiederaufnahme zuerst Prozessstatus und `tail -5 /tmp/aitf-verify-M04.log /tmp/aitf-demo-M04.log` prüfen. Für die kumulative T17-Prüfung danach c8ca439 übernehmen. Vor T21 die Positivliste in tools/evidence.py um die beiden festen pytest-Parameter True und False ergänzen.

### 21.12.2026 · M04 – Wiederholung erforderlich

- [Erster Lauf](M04-erster-Lauf.json) von `python3 tools/dev.py verify M04` aus .local/m04-51722e3 endete mit Exit 1. 25 und 43 bestandene Tests, dann 68 bestanden und ein Fehler im T09-Variantenfall. Für Variante A waren Parameterstand, SAP-Zuordnung und Nummer 4711 richtig. Das RF-Ergebnis war FAIL. Die gesamte Messung einschließlich Start dauerte 5,203 s, kürzer als die beiden Wartezeiten der erfolgreichen RF-Suite. Während der Prüfung sprang die beobachtete Rechnerzeit von 20:02 auf 20:23. Ursache nicht gesichert. T09 war auf demselben Stand in check T16 grün. T09 und die Folgekette werden vor weiterer Abnahme auf Regression geprüft. M04 bleibt offen.
- Unveränderte Wiederholung mit `python3 tools/dev.py verify M04` aus demselben Archiv. Nächste Prüfung `tail -5 /tmp/aitf-verify-M04b.log`. Bei Erfolg startet die lokale M04-Demo automatisch. Keine Prüffrist oder Erwartung geändert.

### 21.12.2026 · Wiederaufnahme M04 und unabhängige Vorprüfungen

- T09 auf 51722e3 im frischen Projekt aitf-check-a009cccc mit `python -m pytest -p no:cacheprovider -sq tests/test_T09.py -k EXEC_017_A01` wiederholt. Ein Fall in 19,15 s bestanden, drei abgewählt. Die zweite M04-Serie meldete nach 25 erfolgreichen Tests einen T04-Fehler im zweiten Projekt. Messung aus event und execution im Projekt aitf-check-2309c80c ergab Browseransicht nach 3,305 s, ersten Schritt nach 15,513 s und Abschluss nach 23,319 s. M03 und das temporäre T25-Projekt mit erhaltenen Volumes gestoppt. Wiederstart der M03-Demo in .local/m03-6a3d694 mit `python3 tools/dev.py demo M03`.
- T24 als Vorarbeit in refs/aitf/t24 (7fc17e7). pip-Lock mit Hashes ergänzt. In .local/t24-draft liefen `TARGET_IMAGE=aitf-check-a024aaaa:runner sh tests/upgrade/probe.sh ../t23-draft` mit Migration 016 und Rücksicherung sowie `python -m pytest -p no:cacheprovider -sq tests/test_T24.py` im Compose-Testdienst. Sechs Fälle in 100,65 s grün, Ruff und mypy über 67 Dateien bestanden. Doppelzählung im Live-Listener korrigiert. Word mit eingebettetem Bild, PDF, PNG, OpenAPI, Freitext, Confluence und Aufzeichnung lokal geprüft. Abgelehnte Buchung ohne Journal, bestätigte Buchung im Simulator, fehlendes Löschwerkzeug sperrt. Begrenzte Auftragsschablonen und manuell zu bestätigende Bildwerte. Noch keine kumulative Abnahme.
- T25 in .local/t25-draft, Daten in aitf-check-a025aaaa. Erster echter OAuth-MCP-Abruf der Laufübersicht mit einer stock-Ausführung. Lokales MiniLM mit geprüften Gewichten, zwei semantisch verwandte Kundenbegriffe erreichten Kosinus 0,709 gegenüber 0,186 für Uhrzeit. Suchindex und RF-Graph begonnen. Weiter mit API, Webansicht und Testfällen. Status bleibt bei T16 bis zur nächsten Prüfung.

### 21.12.2026 · M04 – dritter Durchlauf auf 51722e3

- [Zweiter Lauf](M04-zweiter-Lauf.json) von `python3 tools/dev.py verify M04` endete mit Exit 1. Nach 25 erfolgreichen Prüfungen folgten 41 Erfolge und zwei fehlende Live-Bilder. Chromium zeigte nach fünf Sekunden weiterhin den geschützten Platzhalter in den T04-Fällen EXEC-032-A01 und EXEC-032-A03. Drei gleichzeitig gestartete Projekte und zeitversetzte Ereignisse wurden beobachtet. Ein ursächlicher Zusammenhang ist nicht belegt.
- Ohne zusätzliche Testprojekte auf demselben Stand erneut `python3 tools/dev.py verify M04` in .local/m04-51722e3 gestartet. Erste zwei Prüfgruppen mit 25 und 43 Erfolgen beendet. Bei Wiederaufnahme zuerst `tail -5 /tmp/aitf-verify-M04c.log` und Prozessstatus prüfen. Bei Exit 0 der Regression startet `python3 tools/dev.py demo M04`. Die Sichtprüfung bleibt offen.

### 21.12.2026 · M04 – Wiederanlauf des Prüfwerkzeugs

- [Dritter Lauf](M04-dritter-Lauf.json) mit 25, 43 und 69 bestandenen Tests. Vor dem Start der vierten Gruppe (noch kein Runner-Tag) verdeckte das Aufräumen mit „No such image“ die ursprüngliche Ursache. Gesamtbefehl Exit 1. Der Entfernen-Befehl läuft künftig erst nach dem Erzeugen der projektspezifischen Markierung. Unveränderte Testfälle und Fristen. Für die T21-Protokolle akzeptiert der Nachweisfilter zusätzlich die beiden Parameter True und False.
- Vollständige Prüfung im Archiv .local/m04-<Commit dieser Änderung> mit `python3 tools/dev.py verify M04`. Unter macOS fördert der nur für diesen Prüfprozess aktive Ruhezustandsschutz einen ununterbrochenen Lauf. Status mit `tail -5 /tmp/aitf-verify-M04d.log`, danach automatisch `python3 tools/dev.py demo M04`. Bei Erfolg M04.md und Status nachziehen.

### 21.12.2026 · T25 – Vorprüfung auf eb3b9d1

- Eigener Git-Stand refs/aitf/t25, Docker-Projekt aitf-check-a025aaaa mit echter lokaler Metabase und lokalem Modell-Simulator. `TARGET_IMAGE=aitf-check-a025aaaa:runner sh tests/upgrade/probe.sh ../t24-draft` prüfte Git, Migration 017 und Rücksicherung mit legacy. Ruff, mypy über 70 Dateien und Imagebau mit vue-tsc bestanden. Die erste Browserprüfung suchte die Auswahlliste über ein unzutreffendes Label, korrigiert auf Rolle und Namen. `python -m pytest -p no:cacheprovider -sq tests/test_T25.py` in der Compose-Testumgebung ergab sechs bestandene Fälle in 18,37 s.
- Echte lokale Embeddings, geänderte Salesforce-Regel und verschachtelter Aufruf in einer temporären Kopie. Zwei Rollen mit demselben Metabase-Ergebnis einschließlich Folgefilter QS-A. Dialogübernahme gesperrt, simulierte Nichterreichbarkeit im MCP-Client und im Browser, keine schreibenden Werkzeuge oder Bilder. Auswertung begrenzt auf 50 Zeilen mit sichtbarem Hinweis. Der Modell-Simulator erkennt den lokalen Wortschatz für Kundenreferenzen, Läufe, Fehler, Zeitfenster und Varianten. Weitere Formulierungen und echte Systeme bleiben offen.
- T27 wird bis zur regulären Abnahme separat in .local/t27-draft vorbereitet. Nächster Integrationsschritt bleibt M04, Log /tmp/aitf-verify-M04d.log. T17 bis T25 erst nach jeweiliger kumulativer Prüfung als mvp_ok eintragen.

### 21.12.2026 · Nachprüfung T13 im Zuge der Fehleranalyse

- Bei wrong-object meldete RF korrekt FAIL, die Übernahme kopierte jedoch den Eingabewert 4711 auch in die Ist-Spalte der REST-Antwort. Der T13-Prüfentscheid und die bestehenden Nachweise für die Folgeausführungen bleiben zutreffend. Die zusätzliche Istwertdarstellung wird auf dem korrigierten Stand separat nachgewiesen. Das unveränderte Archiv b31a605 der laufenden M04-Prüfung enthält diese Anzeigekorrektur noch nicht.
- Die lokale Zielsimulation schreibt nur fachliche Auftragssignale nach business.jsonl im Arbeitsverzeichnis der jeweiligen Ausführung. Die Übernahme ordnet den Antwortwert der passenden CPI-Anfrage zu und lässt ihn bei fehlenden Belegen leer. tests/test_T13.py fordert nun explizit 4711 als UI- und 0000 als REST-Istwert. Gegenprobe mit tests/test_T27.py und tests/test_T13.py in aitf-check-a027aaaa, Fortschritt in /tmp/aitf-q27b.log. Kumulative Wiederholung in T17.

### 21.12.2026 · T17 aktiv – Ursachen und Gesamtergebnis

- Stand d28561e enthält den Entwurf c8ca439 zusammen mit der T13-Anzeigekorrektur. Laut plan.json sechs Erstprüfungen REPORT-007-A01 bis A03 und REPORT-012-A01 bis A03 sowie drei MVP-Wiederholungen EXEC-033-A02, EXEC-033-A03 und REPORT-011-A02. ACCESS-005-A05 gehört zum Vollausbau. Die historische Vorprüfung ist oben dokumentiert.
- Zur Wiederaufnahme zuerst `tail -5 /tmp/aitf-verify-M04d.log`. Die M04-Demo und der Nachweis zu b31a605 stehen vor der nächsten kumulativen Prüfung. Anschließend `cd .local/t17-d28561e && caffeinate -i python3 tools/dev.py check T17` mit Protokoll /tmp/aitf-T17.log. Kein gleichzeitiges Überschreiben der gemeinsamen Docker-Images. Bei Fortschritt mit T27 beachten, dass der Git-Stand c630265 bereits die Änderungen aus .local/t13-cpi.patch enthält.

### 21.12.2026 · T13 nachgeprüft und T27 als Vorarbeit gesichert

- Stand 3065594 in refs/aitf/t27. Datenbankmigration 018 und Git-Aktualisierung mit `TARGET_IMAGE=aitf-check-a027aaaa:runner sh tests/upgrade/probe.sh ../t25-draft` samt Rücksicherung und legacy bestanden. Das lokale Modell erwartete bei belegbasierter Analyse anfangs ein optionales Fragefeld. Korrigiert und die Fälle wiederholt.
- [Sieben T27-Fälle](T27-Vorpruefung.json) in 83,69 s mit `python -m pytest -p no:cacheprovider -sq tests/test_T27.py`. Geprüft wurden u.a. Ursachenentkopplung, Konflikt, Schutz der Anmeldephase, gekapselter Bildbeleg, Git, Simulatorprotokolle und Metadaten, historische Regelprüfung und Rücknahme, Rechtevergleich im Browser sowie langsamer Anbieter und Fehler beim Quellenabruf. Noch keine reguläre Abnahme. Reale Lesequellen offen.
- Beim kombinierten Vorlauf bestand die neue falsche-Objekt-Prüfung, die anschließende Bestandsprüfung scheiterte an einer durch meinen vorzeitigen Neubau entfernten Image-ID. Das Starterprotokoll bestätigte „No such image“. Künftig erst nach dem letzten Test des Projekts seine Image-Markierung wechseln. [Alle vier T13-Tests](T13-Nachpruefung.json) mit unverändertem Image durch `python -m pytest -p no:cacheprovider -sq tests/test_T13.py` in 47,10 Sekunden bestanden. Dabei explizit 4711 und 0000 im selben Testfall nachgewiesen.
- M04-Gruppe eins und zwei im aktuellen Wiederholungslauf grün. T28-Vorarbeit in .local/t28-draft mit getrenntem lokalem Jira-Leser und Schreibdienst. Bei Wiederaufnahme zuerst `tail -4 /tmp/aitf-verify-M04d.log` und `tail -4 /tmp/aitf-build28.log` prüfen. T17 ist aktiv.

### 21.12.2026 · T28 – getrennte Folgeaktionen und lokales Jira

- Vorarbeit bb67bd1 unter refs/aitf/t28. `TARGET_IMAGE=aitf-check-a028aaaa:runner sh tests/upgrade/probe.sh ../t27-draft` prüfte Migration 019 und Rückweg. `python -m pytest -p no:cacheprovider -sq tests/test_T28.py` ergab [vier Erfolge](T28-Vorpruefung.json) in 25,64 s. Der bestätigte Entwurf änderte genau den Diagnosezusatz in managed/demo.robot, bestand die isolierte Prüfung und hatte keine Freigabe. Die abgelehnte Fassung änderte keinen Git-Verweis.
- Im Browser war die Neuanlage bei gesperrtem Zugang deaktiviert. Das Labor lieferte nur offene Ähnlichkeitstreffer. Nach Einzelentscheidungen wurden eine Verknüpfung und ein Kommentar an LAB-1 sowie LAB-4 neu angelegt. Wiederholte Bestätigungen blieben ohne zusätzliche Wirkung. Der Übergabeauftrag erschien erst nach Bestätigung im lokalen Entwicklungseingang. Keine externe Übermittlung. Die geprüften Jira-Cloud-v3-Verträge sind im README des Entwurfs verlinkt. Externe Projektdaten und Freigaben bleiben offen.
- M04 auf b31a605 erreichte 25, 43 und 69 Erfolge, vierte Gruppe in Arbeit. T29 als unabhängiger Entwurf in .local/t29-draft. Die MVP-Definition beschränkt die Erstprüfung auf das Sicherungsskript mit Wiederherstellungsanleitung. Die 17 Wiederholungen von T29 sind sämtlich später.

### 21.12.2026 · T29 – kalte Sicherung und unabhängige Rücksicherung

- Stand e1d173f unter refs/aitf/t29. [Manifestprüfung](T29-Vorpruefung.json) mit `python -m pytest -p no:cacheprovider -sq tests/test_T29.py` im netzlosen Container. Der Zugriff auf ein zu weit geöffnetes Verzeichnis sowie beschädigte und unvollständige Sicherungen wurde abgelehnt. Ruff und mypy über 80 Dateien grün.
- Im laufenden Prüfprojekt verweigerte stopped die Sicherung. Nach erfolgreicher stock-Prüfung und `docker compose --profile browser stop` im eigenen Namensraum die Funktionen save und restore aus tools.backup mit den Projekten aitf-check-a029aaaa und aitf-check-a029bbbb aufgerufen. Acht Volumes, 16 Schlüsseldateien und 10 Konfigurations- und Lockdateien. `python3 tools/backup.py verify check-a029aaaa` bestätigte die Prüfsummen. Im neuen Projekt waren fünf Metabase-Fragen vorhanden. Git-Prüfung und Fristabgleich grün. Ein zweiter Restore in dasselbe Ziel wurde abgewehrt.
- Erneute direkte DB-Abfrage im Ziel lieferte 64235a63-3df0-4b22-b158-34875b5ab04c, Aufrufzähler 1, RF PASS, 0 aktive Suites, 0 Sitzungen und gesperrtes Jira-Schreiben. Die temporären Prüfbestände mit lokalen Geheimnissen anschließend entfernt. Bei der Vorbereitung war der Docker-Adresspool erschöpft. Nur beendete eigene Prüfprojekte entfernt und die gestoppte M03-Demo mit erhaltenen Volumes per Compose down freigegeben.
- T30-Vorarbeit in .local/t30-draft. Nächster Status über `tail -4 /tmp/aitf-q30a.log` und `tail -4 /tmp/aitf-verify-M04d.log`. Die T17-Prüfung wird nach M04 im Archiv .local/t17-d28561e gestartet.

### 21.12.2026 · T30 – Ausfallprobe mit laufendem RF-Prozess

- Entwurf d4c88b4 in refs/aitf/t30. Migration 020, Git-Upgrade und Rücksicherung mit `TARGET_IMAGE=aitf-check-a030aaaa:runner sh tests/upgrade/probe.sh ../t29-draft` bestanden. Im isolierten Projekt aitf-check-a030aaaa über tools.faults.restart und `python -m pytest -p no:cacheprovider -sq tests/test_T30.py` den [Dienstneustart](T30-Vorpruefung.json) in 12,95 s geprüft. API-Prozess während des RF-Laufs beendet, Docker-Neustartzähler um eins erhöht. Gleicher Container healthy. service_event enthielt Ausfall, Start und Erreichbarkeit. Browserrolle und Ausfallanzeige geprüft, Sitzung und Ausführungs-ID erhalten, ein RF-Aufruf mit PASS. Keine Monats- oder Skalierungszusage.
- T32 in .local/t32-draft. `TARGET_IMAGE=aitf-check-a032aaaa:runner sh tests/upgrade/probe.sh ../t30-draft` setzte Migration 021 auf und stellte legacy wieder her. Runtime-Probe mit separater Startblockade, Auslaufen, Sicherung und Update des T30-Prüfprojekts, Fortschritt /tmp/aitf-upgrade32.log. Laufende M04-Prüfung in /tmp/aitf-verify-M04d.log, danach T17 check im Archiv d28561e. Keine reguläre Abnahme für die Entwürfe.

### 21.12.2026 · T32 – Update des laufenden Prüfprojekts

- Stand 8462e9e unter refs/aitf/probe32. Im Projekt aitf-check-a030aaaa auf d4c88b4 bei aktivem Browserlauf tools.update.update mit dem neuen Image aufgerufen. Neue Starts gesperrt, Bestand auslaufen lassen, Projekt gestoppt. Acht Volumes und die lokalen Schlüssel und Konfiguration gesichert und geprüft. Migration 021.sql im API-Protokoll. Alle 21 Migrationen, Installationskennung und Anzahl der Ausführungen verglichen, Wartungsfenster aufgehoben. Der begonnene Lauf endete als Abgeschlossen mit einem Aufruf und PASS.
- [Zwei Prüfungen](T32-Vorpruefung.json) in 10,58 s mit `python -m pytest -p no:cacheprovider -sq tests/test_T29.py tests/test_T32.py`. 503 für neuen Auftrag im Wartungsfenster, unveränderter Abschluss der laufenden Ausführung und Ablehnung einer manipulierten Migrationsprüfsumme innerhalb einer zurückgerollten Transaktion geprüft. Eigenes Testprojekt und die temporäre Sicherung samt Schlüsseln nach der Probe entfernt.
- In .local/t32-draft wird die Herkunft des gesicherten Konfigurationsstands explizit gemacht. Die Vorprüfung gilt für den Stand vor dieser Erweiterung. Keine automatische Rückkehr im MVP. Keine Echtanbindung oder Freigabe.

### 21.12.2026 · M04 – vierte Gesamtprüfung bestanden, T17 läuft

- [M04](M04.md) auf b31a605. `caffeinate -i python3 tools/dev.py verify M04` und `python3 tools/dev.py demo M04` mit Exit 0. Alle 218 Testausführungen bestanden. Bereitschaft und Port mit urllib sowie docker port geprüft. Sichtprüfung offen. Für die korrigierte Istwertanzeige aus c630265 ist die folgende Regression maßgeblich.
- T17 auf d28561e läuft im Archiv .local/t17-d28561e mit `caffeinate -i python3 tools/dev.py check T17`. Nächster Befehl `tail -5 /tmp/aitf-T17.log`. Nach erfolgreichem Exit `python3 .local/collect.py T17 /tmp/aitf-T17.log d28561e`. Prüfungen T18 und folgende bleiben bis zum jeweiligen Nachweis offen.

### 21.12.2026 · Zwischenstand der lokalen MVP-Prüfung

- [Wiederaufnahme](Wiederaufnahme.md) mit Git-Ständen, Vorgehen nach Unterbrechung und lokaler Prüfsteuerung. Die Testauswahl aus dem vollständigen Entwurf dient als zusätzliche Kontrolle gegen fehlende Prüfungen. Die Prüfung der Zuordnungen mit Python ergab 351 fällige Zeilen. In den bisherigen Protokollen T16 und M04 wurden alle 81 bzw. 218 erwarteten Testnamen wiedererkannt. Die Falltexte werden erst nach dem erfolgreichen Lauf mit den jeweiligen Messergebnissen verknüpft.
- Stand 2a07235 in refs/aitf/t32 mit Abgleich der SHA-256 vor dem Wechsel sowie mit explizitem bisherigen Konfigurationsverzeichnis und Freigabe nach manueller Prüfung. [Freigabeprobe](T32-Freigabeprobe.json) mit `python -m pytest -p no:cacheprovider -sq tests/test_T32.py -k unlock` in Docker ohne Netz. Eine Prüfung bestanden, eine bewusst nicht ausgewählt. Erster Versuch mit fehlender Anwendung, verändertem Schema und offenem Auftrag jeweils verweigert.
- Git-Zweig mvp-kandidat b4da7b3 in .local/mvp-kandidat vereinigt die Entwürfe mit den bereits auf main eingeführten Korrekturen. Isolierter Docker-Build mit dem Werkzeugimage aitf-tools:rc32 und dem Anwendungsimage aitf-candidate:b4da7b3. Ruff über 127 Dateien, mypy über 82 Dateien und uv pip check grün. `python -m pytest -p no:cacheprovider --collect-only -q tests` fand 131 Tests. Keine Aussage über das Bestehen der Gesamtsuite. Sequenzielle Übernahme mit git merge-tree vorab geprüft, Endbaum identisch.
- M04 hatte weder Sitzungen noch Ausführungen. Über stop M04 und Compose down ohne Volume-Löschung angehalten. Zweite Upgrade- und Rückkehrprobe mit aitf-check-b030aaaa und aitf-check-b032bbbb. Zum Fortsetzen zuerst `tail -5 /tmp/aitf-rc32-check.log` und `tail -5 /tmp/aitf-T17.log` prüfen. Die T17-Prüfung läuft weiter auf d28561e.

### 21.12.2026 · T18 und T32 – Fehler beim Versionswechsel aus Git

- Der zweite Lauf mit dem vollständigen Git-Archiv b4da7b3 scheiterte nach der Migration beim Kopieren des internen Zertifikats. Die RF-Ausführung 7a855620-00d4-408e-a35c-e71f54bc5c1a war bereits mit einem Aufruf und PASS abgeschlossen, die Startsperre weiter aktiv. Caddy meldete deaktiviertes HTTPS. Vergleich der tatsächlich eingebundenen Datei und der Entwurfsverzeichnisse per git hash-object zeigte, dass der ursprüngliche Snapshot c7b4ba6 die Änderung in deploy/report.Caddyfile nicht enthielt. Alle vorherigen isolierten TLS-Proben hatten den richtigen Inhalt aus dem jeweiligen Entwurfsverzeichnis eingebunden.
- Korrektur 51108cf in refs/aitf/t18tls für die Übernahme auf main, integrierter Kandidat 1f59af3. Die neue Prüfsteuerung unter refs/aitf/pruefkette übernimmt diesen korrigierten T18-Stand. Sequenzieller Vergleich aller folgenden Änderungen mit git merge-tree ergibt den gleichen Quellbaum wie der korrigierte Kandidat. Die älteren Snapshots bleiben zur Nachvollziehbarkeit erhalten.
- Rückkehr aus der Sicherung ins leere Projekt aitf-check-b032bbbb. Fortschritt `tail -5 /tmp/aitf-rc32-fix.log` und `tail -5 /tmp/aitf-T17.log`. T17 mit korrigiertem CPI-Istwert bisher fehlerfrei bis T13. Maßgeblich bleibt der vollständige Exit.

### 21.12.2026 22:34 · T17 · [Lokaler MVP-Nachweis](T17.md)

- `python3 tools/dev.py check T17` im Archiv d28561e, Exit 0. [85 Tests](T17.json) in 522,57 Sekunden. 6 Erstprüfungen und 3 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T18.

### 21.12.2026 · T32 – manuelle Rückkehr und erneutes Update aus Git

- Nach dem Fehler im Zertifikatszugriff blieb die Wartungssperre aktiv. Im bisherigen Stand mit tools.backup.restore die Sicherung probe32b in aitf-check-b032bbbb eingespielt. Git und Fristen geprüft. Nach Neustart mit dem bisherigen Anwendungsimage keine aktive Suite und weiterhin gesperrte Starts. Identische Ausführung 7a855620-00d4-408e-a35c-e71f54bc5c1a, Lauf 5476d60f-ee09-4b03-9a7d-f1e57d56c6da, Variante QS-A/1000/1100/01/00 und Sitzung 87204593-cd83-4462-b573-702858c29196. Abgeschlossen mit genau einem Aufruf und PASS. tools.update.release prüfte alle 20 bisherigen Migrationen vor Aufhebung der Sperre.
- Mit tools.update.update die zurückgesicherte Demo erneut gesichert und auf 1f59af3 aktualisiert. Start, internes Zertifikat und die Prüfung aller 21 Migrationsprüfsummen erfolgreich. Nach Ende der Wartung dieselben vier Kennungen und ein Aufruf mit PASS. Exit 0. Beide eigenen Testprojekte und ausschließlich ihre Sicherungen einschließlich Schlüssel nach Kontrolle der Zuordnung entfernt. Das war eine manuelle Wiederherstellung, kein automatischer Rollback.
- [T17](T17.md) abgeschlossen. Nächster Befehl `caffeinate -i python3 .local/pipeline.py T18 M05`. Diese Kette endet nach der Demo oder beim ersten Fehler. Weiter mit `tail -6 /tmp/aitf-kette05.log` und dem dort genannten Einzelprotokoll.

### 21.12.2026 22:34 · T18 aktiv · Dashboard und Trends

- Entwurf 51108cf übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 9 Erstprüfungen und 2 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T18` ausführen. Fortschritt über `tail -5 /tmp/aitf-T18.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 21.12.2026 22:35 · T18 · Prüfung unterbrochen

- Stand f1cda89, `python3 tools/dev.py check T18` Exit 1. Kein grüner Abschluss. Nächster Schritt `tail -30 /tmp/aitf-T18.log`. Fehler prüfen, Originalprotokoll aufbewahren und nach der Korrektur den vollständigen Befehl im neuen Archiv wiederholen.

### 21.12.2026 · T18 – Zugriffsrechte im Prüfarchiv

- Im ersten Versuch f1cda89 scheiterte die isolierte CLI-Prüfung vor der ersten Testgruppe. Die Diagnose im selben Containerprofil meldete fehlenden Import von apps.runner.offline. Die Datei war vorhanden. Das Verzeichnis /src/apps/runner war für UID 1000 nicht lesbar. Ursache war umask 077 im neuen lokalen Prüfhelfer, das auch für die Zip-Extraktion galt. Der Helfer schützt nun den Archivstamm und das Rohprotokoll getrennt. Quellverzeichnisse und Build-Kontext erhalten die regulären Leserechte. Keine Änderung am Runner oder Test.
- Erstes Protokoll unter /tmp/aitf-T18-f1cda89.log. Wiederholung im neuen Archiv mit `python3 tools/dev.py check T18` und `tail -5 /tmp/aitf-T18.log`. Im Erfolgsfall weiter mit T19 und M05, Steuerprotokoll /tmp/aitf-kette05b.log.

### 21.12.2026 22:45 · T18 · [Lokaler MVP-Nachweis](T18.md)

- `python3 tools/dev.py check T18` im Archiv b6a9481, Exit 0. [90 Tests](T18.json) in 493,89 Sekunden. 9 Erstprüfungen und 2 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T19.

### 21.12.2026 22:45 · T19 aktiv · Fristen und Verdichtung

- Entwurf 8f0ea22 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 3 Erstprüfungen und 0 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T19` ausführen. Fortschritt über `tail -5 /tmp/aitf-T19.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 21.12.2026 22:56 · T19 · [Lokaler MVP-Nachweis](T19.md)

- `python3 tools/dev.py check T19` im Archiv f8c04a7, Exit 0. [92 Tests](T19.json) in 525,84 Sekunden. 3 Erstprüfungen und 0 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach M05.

### 21.12.2026 22:56 · M05 · Automatische Vorführung

- Stand 9361dad. Im Git-Archiv `python3 tools/dev.py verify M05`, bei Erfolg `python3 tools/dev.py demo M05`. Fortschritt über `tail -5 /tmp/aitf-M05.log`. Die Sichtprüfung bleibt offen.

### 21.12.2026 23:28 · M05 · [Vorführung](M05.md)

- Stand 49e43cf, `python3 tools/dev.py verify M05` und `python3 tools/dev.py demo M05`, beide Exit 0. [310 Testausführungen](M05.json) grün. Portalbereitschaft und Loopback-Port geprüft. Sichtprüfung offen. Nächster Befehl `python3 .AGENTS/tools/plan.py`.

### 21.12.2026 · Drei Leseverträge und ergänzter Kandidat für T27

- Ergänzung 3b09aa2, für T27 zusammengeführt in 81903b3 unter refs/aitf/t27qs. Der aktuelle lokale MVP-Kandidat ist 37277fd. Bei diesem Stand nutzt `apps.worker.analysis.process` optional eine betreiberseitig zugeordnete Quelleninstanz. Die Demo besitzt keinen externen Umschalter. Die gesonderte Leseprobe `python -m tools.probe_sources` prüft nur den Zugang zur zugeordneten Ausführung ohne Modellaufruf. Ihre Ausgabe enthält die drei Quellennamen und den Prüfstatus. Details im Kandidaten unter docs/QS-Lesezugriffe.md.
- [SAP Application Log](https://help.sap.com/docs/ABAP_PLATFORM_NEW/addb96cd90c945dfb3182865363bbc47/4e2106b735d44180e10000000a15822b.html) über strukturierte Meldungen und Kopfzeilen im lokalen Austauschformat. Die Bereitstellung eines firmenseitigen Exports bleibt offen. [CPI](https://help.sap.com/docs/cloud-integration/sap-cloud-integration/query-options) über die MessageGuid der betroffenen Anfrage und [Salesforce](https://developer.salesforce.com/docs/platform/api-rest/guide/resources-sobject-describe.html) über sObject Describe mit einem zugelassenen Feld. Identitätsprüfung, feste Dienste, getrennte Lesereferenzen, ausschließlich GET und keine Umleitungen. Keine Produktivverbindung, kein Nachweis eines Firmenvertrags.
- Docker-Build des Git-Archivs 37277fd. Ruff über 129 Dateien, mypy, uv pip check und die Testsammlung erfolgreich. Alle 132 Testnamen entsprachen der erwarteten Auswahl. [Lokale Vertragsprüfung](T27-Leseprobe.json) mit `python -m pytest -p no:cacheprovider -sq tests/test_T27.py -k qs_readers` im netzlosen Container. Eine Prüfung bestanden und sieben abgewählt. Fehlende, falsche und abgelaufene Zuordnungen, Umleitung, falscher Antworttyp und Trennung der beiden Lesekonten geprüft. Die reguläre T27-Prüfung wird sämtliche Fälle erneut ausführen.

### 21.12.2026 · T32 – überarbeitete Laufansicht

- Lokaler Kandidat cd63645, Übernahme von T32 über refs/aitf/t32ui 40dfaab. Testvorbereitung, Administration und Berichte getrennt gruppiert. Aktuelles Ergebnis direkt unter den Startdaten. Leere Laufansicht als [Desktop](T32-Desktop.png) und [Mobilansicht](T32-Mobil.png) im isolierten Projekt aitf-check-c032aaaa mit Chromium geprüft. Testkatalog, Entwürfe, KI-Zugänge, Skills, Dienstzustand und Eingabedialoge ohne horizontalen Seitenüberlauf bei 390 und 1440 Pixeln, keine JavaScript-Seitenfehler. Die sichtbare Adresse admin@portal.invalid ist synthetisch.
- [Browserprüfungen](T32-Browser.json) und [geführte Probe](T32-Probe.json) mit `python -m pytest -p no:cacheprovider -sq` und den einzeln aufgeführten Tests. Erfolgreiche simulierte MFA nach Schließen und erneutem Öffnen, Livebild, erlaubte Steuerung und SKIP nach Ablehnung der simulierten Anlage. Die frühen Layoutdurchläufe wurden durch eine zusätzliche Lade- und Fehlerprüfung ergänzt. Dabei zunächst im Prüfharness einen bereits verarbeiteten Playwright-Aufruf beantwortet. Die Prüfung erfasst den Ladezustand nun direkt vor der einmaligen 503-Antwort.
- [Erweiterte Layoutprüfung](T32-Layout.json) mit allen drei Konten bei 390, 768 und 1440 Pixeln, Tastaturbedienung und erneutem Verbindungsaufbau grün. Das Testprojekt und seine temporären Schlüssel entfernt. Vollständiger Docker-Build einschließlich Vue-Typprüfung, Ruff, mypy, uv pip check und pytest-Sammlung mit 133 Testnamen auf cd63645 grün. Die kumulative T32-Prüfung steht separat an.

### 21.12.2026 23:28 · T21 aktiv · Zentraler KI-Zugang

- Entwurf ea9e153 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 10 Erstprüfungen und 2 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T21` ausführen. Fortschritt über `tail -5 /tmp/aitf-T21.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 21.12.2026 23:38 · T21 · Prüfung unterbrochen

- Stand b4732bf, `python3 tools/dev.py check T21` Exit 1. [Bisherige Testereignisse](T21-Fehllauf-b4732bf.json). Kein grüner Abschluss. Nächster Schritt `tail -30 /tmp/aitf-T21.log`. Fehler prüfen, Originalprotokoll aufbewahren und nach der Korrektur den vollständigen Befehl im neuen Archiv wiederholen.

### 21.12.2026 23:39 · M05 · Ressourcen für weitere Prüfungen freigegeben

- Vorführung ohne Sitzung, Ausführung oder Validierung mit `python3 tools/dev.py stop M05` und Compose down ohne Entfernen der Volumes beendet. Die Daten und lokalen Schlüssel bleiben erhalten. Wiederstart im Archiv 49e43cf mit `python3 tools/dev.py demo M05`. Für die weitere Prüfung `tail -5 /tmp/aitf-fortsetzung.log` lesen.

### 21.12.2026 · T21 – Wiederholung nach Befund im Entwurf

- Bei b4732bf 99 von 100 Prüfungen grün. Der Browserfall CREATE-014-A01 erlaubte die Umgebungsauswahl nach erfolgreicher Validierung noch während des Nachladens. Die Aktualisierung setzte diese Auswahl zurück, „Probe starten“ blieb deaktiviert. Quellprobe und Freigaberegeln waren unverändert. Keine unbeabsichtigte Ausführung. Die historischen Belege bis M05 gelten für die dort genannten Durchläufe. Für die korrigierte T15-Bedienung ist eine vollständige neue Regression erforderlich. Das aktive Ziel bleibt offen.
- Korrektur c940d44 setzt die Auswahl vor dem Laden und beim Dokumentwechsel zurück und sperrt das Auswahlfeld während der Aktualisierung. Der Test kontrolliert jetzt unmittelbar bei Abruf der Parameter die Sperre, danach den gewählten Wert und die freigeschaltete Startaktion. Keine Frist oder bisherige Assertion entfernt. Lokaler Gesamtentwurf fdd6f43.
- Erstes Protokoll /tmp/aitf-T21-b4732bf.log, erneute vollständige Prüfung über `caffeinate -i python3 -u .local/fortsetzen.py T21`. Zuerst `tail -5 /tmp/aitf-fortsetzung.log` und `tail -5 /tmp/aitf-T21.log` prüfen. Der Helfer übernimmt die nächste Aufgabe nur bei Exit 0 und vollständig abgeglichenen Testnamen. Er endet spätestens mit M08 und beginnt keinen Vollausbau.

### 21.12.2026 23:49 · T21 · [Lokaler MVP-Nachweis](T21.md)

- `python3 tools/dev.py check T21` im Archiv 3f18c83, Exit 0. [100 Tests](T21.json) in 510,98 Sekunden. 10 Erstprüfungen und 2 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T22.

### 21.12.2026 23:49 · T22 aktiv · Skills und kontrollierte Werkzeuge

- Entwurf 6528c22 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 2 Erstprüfungen und 1 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T22` ausführen. Fortschritt über `tail -5 /tmp/aitf-T22.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 21.12.2026 23:59 · T22 · [Lokaler MVP-Nachweis](T22.md)

- `python3 tools/dev.py check T22` im Archiv 6585471, Exit 0. [102 Tests](T22.json) in 514,46 Sekunden. 2 Erstprüfungen und 1 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T23.

### 21.12.2026 23:59 · T23 aktiv · Browseraufzeichnung und Anmeldeübergabe

- Entwurf d2e5e53 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 2 Erstprüfungen und 1 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T23` ausführen. Fortschritt über `tail -5 /tmp/aitf-T23.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 00:10 · T23 · Prüfung unterbrochen

- Stand 99519d8, `python3 tools/dev.py check T23` Exit 1. [Bisherige Testereignisse](T23-Fehllauf-99519d8.json). Kein grüner Abschluss. Nächster Schritt `tail -30 /tmp/aitf-T23.log`. Fehler prüfen, Originalprotokoll aufbewahren und nach der Korrektur den vollständigen Befehl im neuen Archiv wiederholen.

### 22.12.2026 · T23 – Direktlink zur betroffenen Ausführung stabilisieren

- Nachtrag zur ersten Korrektur. [Drei Wiederholungen von CREATE-014-A01](T15-Nachtest.json) mit `python -m pytest -p no:cacheprovider -sq tests/test_T15.py::test_CREATE_014_A01` in aitf-check-b015cccc auf fdd6f43. Alle bestanden, ebenso die vollständigen Prüfungen T21 und T22. Projekt und Schlüssel entfernt.
- In 99519d8 bestanden 103 von 104 Tests einschließlich Aufzeichnung und Wiedergabe. Die aggregierte Zahl der zwei Abbruchfolgen in T17 stimmte, der Browser fand aber im ausgewählten Detail keine Kennzeichnungen. Die bisherige Aktualisierung schrieb nach dem Warten auf eine Antwort ihre eigene Kennung zurück in die URL, auch wenn inzwischen per Direktlink auf ein anderes Mitglied desselben Scopes gewechselt wurde. Die gespeicherten RF-Daten waren korrekt. Die bisherigen Nachweise für den Zeitpunkt der Darstellung sind deshalb um einen Navigationswechsel zu ergänzen. Die übrigen Kriterien bleiben unverändert.
- Korrektur f967a80 prüft sowohl Navigationsfolge als auch URL bei der Übernahme. Wechsel per Hash und direkte UUID-Ziele auch außerhalb der letzten 50 Läufe berücksichtigt. Die T17-Prüfung wechselt während der tatsächlich laufenden Abfrage zurück zur ursächlichen Suite und vergleicht Kennung und beide Abbruchfolgen. Gesamtentwurf a364bdf. Vorprobe /tmp/aitf-fix17.log.
- Erstlauf /tmp/aitf-T23-99519d8.log. Vollständige Wiederholung über `caffeinate -i python3 -u .local/fortsetzen.py T23`. Für die Wiederaufnahme zuerst `tail -5 /tmp/aitf-fortsetzung.log` und `tail -4 /tmp/aitf-T23.log` lesen. Kein Zurücksetzen oder Entfernen einer Testbedingung.

### 22.12.2026 00:21 · T23 · Navigationswechsel bei laufender Aktualisierung

- [Erster Versuch](T17-Navigation-erster-Versuch.json) auf a364bdf. In der zweiten Probe zeigte der Browser tatsächlich die blockierte Nachfolge statt der per URL angeforderten Ursache. Die zusätzliche Prüfung der Kennung allein genügte nicht. Seit eadb594 setzen nur explizite Auswahlen den URL-Anker. Die Aktualisierung verwirft verspätete Antworten und lässt die Adresse unverändert.
- [Vier erfolgreiche Prüfungen](T17-Navigation.json) im Gesamtentwurf 3fd7261 mit `python -m pytest -p no:cacheprovider -sq tests/test_T17.py::test_REPORT_007_A01_EXEC_033_A02_EXEC_033_A03`. Außerdem 16 erfolgreiche Direktaufrufe über Chromium in neuen Seiten mit sofortigem Neuladen. URL, Kennung, eine Ursache, beide Abbruchfolgen und der blockierte Eintrag stimmten jeweils. Probeprojekt aitf-check-b017cccc samt eigenen Schlüsseln entfernt.
- [Zwischenstand 1a1a344](T23-Zwischenstand.json) mit `python3 tools/dev.py check T23` ergab 104 erfolgreiche und 0 fehlgeschlagene Prüfungen. Inzwischen lag die weitergehende Korrektur vor. Kein Abschluss auf dem veralteten Stand. Originalprotokolle unter /tmp/aitf-T23-1a1a344.log und /tmp/aitf-fortsetzung-1a1a344.log.
- T23 bleibt aktiv. Vollständige Wiederholung mit `caffeinate -i python3 -u .local/fortsetzen.py T23`. Den Fortschritt in /tmp/aitf-fortsetzung.log und /tmp/aitf-T23.log prüfen. [Wiederaufnahme](Wiederaufnahme.md) aktualisiert.

### 22.12.2026 00:31 · T23 · [Lokaler MVP-Nachweis](T23.md)

- `python3 tools/dev.py check T23` im Archiv 19a6bf4, Exit 0. [104 Tests](T23.json) in 519,71 Sekunden. 2 Erstprüfungen und 1 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T24.

### 22.12.2026 00:31 · T24 aktiv · Erstellungsdialog und geführte Probe

- Entwurf 7fc17e7 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 9 Erstprüfungen und 13 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T24` ausführen. Fortschritt über `tail -5 /tmp/aitf-T24.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 00:43 · T24 · [Lokaler MVP-Nachweis](T24.md)

- `python3 tools/dev.py check T24` im Archiv 11bed13, Exit 0. [110 Tests](T24.json) in 604,63 Sekunden. 9 Erstprüfungen und 13 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach M06.

### 22.12.2026 00:43 · M06 · Automatische Vorführung

- Stand 45f7efe. Im Git-Archiv `python3 tools/dev.py verify M06`, bei Erfolg `python3 tools/dev.py demo M06`. Fortschritt über `tail -5 /tmp/aitf-M06.log`. Die Sichtprüfung bleibt offen.

### 22.12.2026 01:27 · M06 · [Vorführung](M06.md)

- Stand 869b379, `python3 tools/dev.py verify M06` und `python3 tools/dev.py demo M06`, beide Exit 0. [420 Testausführungen](M06.json) grün. Portalbereitschaft und Loopback-Port geprüft. Sichtprüfung offen. Nächster Befehl `python3 .AGENTS/tools/plan.py`.

### 22.12.2026 01:27 · T25 aktiv · Suche, Änderungswirkung und Historienfragen

- Entwurf eb3b9d1 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 7 Erstprüfungen und 2 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T25` ausführen. Fortschritt über `tail -5 /tmp/aitf-T25.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 01:40 · T25 · [Lokaler MVP-Nachweis](T25.md)

- `python3 tools/dev.py check T25` im Archiv 391de5e, Exit 0. [116 Tests](T25.json) in 626,25 Sekunden. 7 Erstprüfungen und 2 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T27.

### 22.12.2026 01:40 · M06 · Ressourcen für weitere Prüfungen freigegeben

- Vorführung ohne Sitzung, Ausführung oder Validierung mit `python3 tools/dev.py stop M06` und Compose down ohne Entfernen der Volumes beendet. Die Daten und lokalen Schlüssel bleiben erhalten. Wiederstart im Archiv 869b379 mit `python3 tools/dev.py demo M06`. Für die weitere Prüfung `tail -5 /tmp/aitf-fortsetzung.log` lesen.

### 22.12.2026 01:40 · T27 aktiv · Fehleranalyse und Regeln

- Entwurf 81903b3 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 10 Erstprüfungen und 2 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T27` ausführen. Fortschritt über `tail -5 /tmp/aitf-T27.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 01:53 · T27 · [Lokaler MVP-Nachweis](T27.md)

- `python3 tools/dev.py check T27` im Archiv 77b646f, Exit 0. [124 Tests](T27.json) in 697,56 Sekunden. 10 Erstprüfungen und 2 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T28.

### 22.12.2026 01:53 · T28 aktiv · Korrektur, Übergabe und Jira

- Entwurf bb67bd1 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 4 Erstprüfungen und 0 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T28` ausführen. Fortschritt über `tail -5 /tmp/aitf-T28.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 02:07 · T28 · [Lokaler MVP-Nachweis](T28.md)

- `python3 tools/dev.py check T28` im Archiv 78ffde8, Exit 0. [128 Tests](T28.json) in 709,13 Sekunden. 4 Erstprüfungen und 0 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach M07.

### 22.12.2026 02:07 · M07 · Automatische Vorführung

- Stand 5ccb3ae. Im Git-Archiv `python3 tools/dev.py verify M07`, bei Erfolg `python3 tools/dev.py demo M07`. Fortschritt über `tail -5 /tmp/aitf-M07.log`. Die Sichtprüfung bleibt offen.

### 22.12.2026 03:06 · M07 · [Vorführung](M07.md)

- Stand 7f91cb0, `python3 tools/dev.py verify M07` und `python3 tools/dev.py demo M07`, beide Exit 0. [548 Testausführungen](M07.json) grün. Portalbereitschaft und Loopback-Port geprüft. Sichtprüfung offen. Nächster Befehl `python3 .AGENTS/tools/plan.py`.

### 22.12.2026 03:06 · T29 · Zwei Fehler bei Rücksicherung mit Berichtshistorie behoben

- Vorarbeit in refs/aitf/t29restore (fc45827). Die neue Probe abnahme/restore.py lief aus dem Arbeitsarchiv mit einem fest gewählten Image über die Funktionen in tools.dev und tools.backup. Jeder Versuch nutzte zwei eigene, zuvor unbenutzte Namensräume. Die Sicherung und alle eigenen Testprojekte wurden nach Auswertung entfernt. Die Vorführung M07 blieb getrennt.
- Auf 3fd7261 war die Sicherung der acht Volumes erfolgreich. Beim Rückspielen verhinderte ai_job_binding_fkey das Löschen der Zuordnung eines abgeschlossenen Berichtsauftrags. Der historische Bezug muss bleiben. Nun wird pro zugeordnetem Skill eine neue Fassung ohne Zugang angelegt und die Aufhebung protokolliert. Bei erneuter Ausführung entsteht keine zusätzliche Sperrfassung. In tests/test_T29.py den Fall test_NFR_010_A01_retains_assignment_history ergänzt.
- Beim zweiten Versuch waren die Zuordnungen gesperrt und alle vier früheren Aufträge mit ihrem historischen Stand verknüpft. Der Vergleich des erneut vorgelegten RF-Pakets lieferte einen Widerspruch. Ausschließlich die drei Fristwerte waren verschieden. Die Datei output.xml wies nach der Rücksicherung 01:45:21 statt 01:45:21,853456 UTC als Grundlage auf. Die Archivierung nutzt nun PAX und erhält die Sekundenbruchteile. Keine Änderung an der Prüfsumme oder Akzeptanzregeln des Empfängers.
- [Dritter Versuch](T29-Wiederherstellung.json) mit den Änderungen aus 681db53 im Image aitf-candidate:recover3 auf Basis von 3fd7261 bestanden. Vergleich des gespeicherten Berichts sowie der Frage „Fehler je Suite in den letzten 7 Tagen“ und der Folgefrage „Nur QS-A“ über Metabase mit admin und sap. Sperren vor erneuter Zuordnung geprüft. Nach zweiter Zustellung dieselben vier Kennungen, ein RF-Aufruf, eine Ursache und ein Ergebnis. Ruff und mypy auf den geänderten Werkzeugen im Docker-Container grün. Bei der Schlussprüfung am endgültigen Image `python3 abnahme/restore.py` erneut ausführen.
- Zusätzlich außerhalb des Demo-Images die [Leseprobe](../../qs/README.md) in 598f99b erstellt. Die in der Anleitung verlinkten Verträge für Atlassian Cloud, OpenAI und Amber mit simulierten Antworten geprüft. Im Container aitf-candidate:3fd7261 mit --network none und dem Verzeichnis qs als schreibgeschütztem Mount bestanden fünf Tests in 0,42 Sekunden. Kein Aufruf echter Systeme, keine Textgenerierung. Separate Tests außerhalb der MVP-Zählung.
- Die Prüfsteuerung unter refs/aitf/pruefkette wurde auf die neue T29-Fassung und den zusätzlichen Test umgestellt. Der alte Lauf hält vor T29 durch das dafür reservierte Protokoll an. Nach bestandenem M07 mit `caffeinate -i python3 -u .local/fortsetzen.py T29` fortsetzen. Der letzte Prüfbefehl und das aktive Ziel stehen in /tmp/aitf-fortsetzung.log.

### 22.12.2026 03:06 · T29 aktiv · Sicherung und Wiederherstellung

- Entwurf fc45827 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 1 Erstprüfungen und 0 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T29` ausführen. Fortschritt über `tail -5 /tmp/aitf-T29.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 03:20 · T29 · [Lokaler MVP-Nachweis](T29.md)

- `python3 tools/dev.py check T29` im Archiv a6d0c65, Exit 0. [130 Tests](T29.json) in 719,43 Sekunden. 1 Erstprüfungen und 0 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T30.

### 22.12.2026 03:20 · M07 · Ressourcen für weitere Prüfungen freigegeben

- Vorführung ohne Sitzung, Ausführung oder Validierung mit `python3 tools/dev.py stop M07` und Compose down ohne Entfernen der Volumes beendet. Die Daten und lokalen Schlüssel bleiben erhalten. Wiederstart im Archiv 7f91cb0 mit `python3 tools/dev.py demo M07`. Für die weitere Prüfung `tail -5 /tmp/aitf-fortsetzung.log` lesen.

### 22.12.2026 03:20 · T30 aktiv · Überwachung und Skalierung

- Entwurf d4c88b4 übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 1 Erstprüfungen und 0 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T30` ausführen. Fortschritt über `tail -5 /tmp/aitf-T30.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 03:33 · T30 · [Lokaler MVP-Nachweis](T30.md)

- `python3 tools/dev.py check T30` im Archiv 323a6a8, Exit 0. [131 Tests](T30.json) in 709,71 Sekunden. 1 Erstprüfungen und 0 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach T32.

### 22.12.2026 03:33 · T32 aktiv · Update, Rückkehr und Gesamtprüfung

- Entwurf 40dfaab übernommen. Zuordnung von first und repeat mit beiden Registern verglichen. Im MVP 1 Erstprüfungen und 150 Wiederholungen.
- Im Git-Archiv des Aktivierungsstands `python3 tools/dev.py check T32` ausführen. Fortschritt über `tail -5 /tmp/aitf-T32.log` und Prozessstatus prüfen. Vor Wiederholung bei Unterbrechung das bisherige Protokoll separat sichern.

### 22.12.2026 03:47 · T32 · [Lokaler MVP-Nachweis](T32.md)

- `python3 tools/dev.py check T32` im Archiv fc87b84, Exit 0. [134 Tests](T32.json) in 720,86 Sekunden. 1 Erstprüfungen und 150 Wiederholungen einzeln mit den ausgeführten Testnamen verknüpft. Externe Abnahmen bleiben offen.
- Nächster Schritt `python3 .AGENTS/tools/plan.py`, danach M08.

### 22.12.2026 03:47 · M08 · Automatische Vorführung

- Stand d6a2ba4. Im Git-Archiv `python3 tools/dev.py verify M08`, bei Erfolg `python3 tools/dev.py demo M08`. Fortschritt über `tail -5 /tmp/aitf-M08.log`. Die Sichtprüfung bleibt offen.

### 22.12.2026 04:58 · M08 · [Vorführung](M08.md)

- Stand 1d6810e, `python3 tools/dev.py verify M08` und `python3 tools/dev.py demo M08`, beide Exit 0. [682 Testausführungen](M08.json) grün. Portalbereitschaft und Loopback-Port geprüft. Sichtprüfung offen. Nächster Befehl `python3 .AGENTS/tools/plan.py`.

### 22.12.2026 05:01 · M08 · [Lokaler Abschluss](MVP-Abschluss.md)

- Stand 1d6810e. Automatische Folge bis einschließlich M08 beendet. 29 von 29 MVP-Teilzielen, 351 von 351 Prüfzeilen. Mit `python3 .local/audit_release.py` alle 682 Testereignisse der acht Gruppen gegen die 134 Testnamen der T32-Auswahl abgeglichen. [Einzelzuordnung](MVP-Testbilanz.csv) für 136 vollständige und 15 eingeschränkte Erstprüfungen sowie 200 Wiederholungen. Bei allen Zeilen existieren Testdatei und Beleg mit passender ID. Die 159 für später vorgesehenen Zeilen bleiben offen.
- Im Projektstamm `python3 tools/dev.py doctor` und `python3 tools/dev.py authorize M08` ausgeführt. Portal und Metabase auf den lokalen Ports 8080 und 3000 mit HTTP 200, health meldet ready. Beide Starterprozesse vorhanden, 21 Migrationen und keine Testausführung in der menschlichen Demo. Docker-Compose-Testdienst mit Playwright für admin, team und sap über drei Breiten. Anmeldung, Sichtbarkeit der Administration, Layout und Abmeldung erfolgreich. [Desktop](M08-Desktop.png) und [Mobil](M08-Mobil.png). Die technische Autorisierung ersetzt kein persönliches Berichtskennwort.
- `python3 abnahme/restore.py` am endgültigen Docker-Image mit Exit 0. [Abgleich](M08-Wiederherstellung.json) vor und nach Rücksicherung. Die fünf getrennten Tests gemäß [Leseprobe](../../qs/README.md) in aitf-m08:runner mit --network none bestanden in 0,45 Sekunden. Keine externen Aktionen.
- Vorführung M08 bleibt aktiv. [Offene Fragen und Entscheidungen](Offene-Fragen.md) einschließlich der drei realen Quellen separat gesammelt. Sichtprüfungen offen. Für die Wiederaufnahme `python3 .AGENTS/tools/plan.py` ausführen. Der nächste vorgeschlagene Schritt gehört zum Vollausbau und ist kein Bestandteil des MVP-Auftrags.

### 24.12.2026 · T32 wieder aktiv · ACCESS-020

- Eingehende Änderung des Anforderungspakets auf Basis 252c711. `python3 .AGENTS/tools/plan.py` nennt 351 von 353, T32 aktiv und M08 erneut offen. first und repeat mit beiden Registern verglichen, im MVP drei Erstprüfungen und 150 Wiederholungen. Die bisherigen Belege gelten für den alten Stand.
- Mockup-Layout.pdf in einem temporären Docker-Container als Bild geprüft. Festgelegt sind die gemeinsame Kopfzeile, Agenten, Profil, linkes Menü und Inhaltsbereich. In mockups/verwaltung liegt noch kein eigener Detailentwurf. Ohne Agent lokale Suche im Testkatalog, keine Modellübermittlung. Dialogzustand nur für die aktive Anmeldung im Arbeitsspeicher.
- Nächste Prüfung nach der Implementierung im isolierten Compose-Projekt mit Chromium, anschließend `python3 tools/dev.py check T32` und `python3 tools/dev.py verify M08`. Die laufende M08-Demo zunächst unverändert lassen.

### 24.12.2026 · T32 · Browserprobe und Wiederaufnahme

- Ein Start aus dem Arbeitsverzeichnis scheiterte an fehlenden Leserechten des unprivilegierten Containers auf deploy/migrations/012.sql. deploy/Appfile gibt nur den eingebauten Programmdateien Leserechte. Die Dateimodi auf dem Host und die Schlüssel bleiben unverändert. Nach dem Neubau lief die API. Keine neue Datenbankmigration für das Layout.
- Isoliertes Docker-Projekt aitf-check-0d9a5dbf. Die drei neuen Fälle und die bisherige Rollen- und Breitenprüfung bestanden mit `python -m pytest -p no:cacheprovider -sq tests/test_T32.py -k ACCESS` zunächst in 7,11 Sekunden, nach Korrektur des mobilen Kontosymbols und zusätzlicher Prüfung des Trefferlinks in 6,36 Sekunden. Die bisherigen Bedienprüfungen für Konten, Katalog und Parameter bestanden ebenfalls. Eine isolierte Prüfung für einen leeren Berichtsfilter fand zuerst gar keine Historie. Die beiden Prüfungen REPORT-005-A03 und A04 in der vorgesehenen Reihenfolge mit einer vorherigen Ausführung bestanden in 14,36 Sekunden. Keine Änderung am Erwartungswert.
- Der neue Zugriff `GET /api/v1/ai/agents` nennt nur die direkt per Text bedienbaren Agenten und mögliche Sperrgründe. Die auswählbaren Agenten verwenden die bestehende Git-Skill-Zuordnung und dieselbe Zugangsprüfung wie das KI-Gateway. Der bestehende Berichtsdialog wird über den angemeldeten Seitenrahmen geteilt. Der Login bleibt außerhalb. Die alte Abmeldung und die Rückkehr von Entwürfen sind in den Browserfällen über das neue Menü erreichbar.
- Die erste Vorprobe wurde mit `docker build -f deploy/Appfile -t aitf-ui:layout .` erstellt. Das isolierte Projekt wurde nach Kontrolle der Image-ID entfernt. Der Prüfstand 07884a9f ist unter refs/aitf/layout-07884a9f gesichert. Ein eigener Git-Index erhält alle vorgefundenen, noch nicht eingecheckten Änderungen im Arbeitsverzeichnis.
- In .local/ui24/07884a9f läuft `python3 tools/dev.py check T32`. Für die Wiederaufnahme im Projektstamm `tail -5 .local/ui24/T32.log` und laufende Docker-Projekte prüfen. Nach erfolgreichem Abgleich aller Fälle T32 nachweisen und `python3 tools/dev.py verify M08` im selben Archiv ausführen. Die laufende Vorführung ist von diesen Prüfungen getrennt.

### 24.12.2026 · T32 · Regression auf der Anmeldeseite

- `python3 tools/dev.py check T32` im Stand 07884a9f endete mit Exit 1. 136 Fälle bestanden einschließlich aller drei neuen Browserfälle. NFR-007-A01 meldete nach der Wiederverbindung vor der Anmeldung eine fehlende Fußzeile. Im ausgelagerten Anmeldebereich von Portal.vue die Anzeige von Version, Zeitzone und Betriebsbereitschaft wiederhergestellt. Test unverändert. T32 bleibt bis zur Wiederholung aktiv.

- Wiederholung mit Stand 8e6566ba unter refs/aitf/layout-8e6566ba in .local/ui24/8e6566ba. Den Lauf mit `tail -5 .local/ui24/T32.log` prüfen. Nach Exit 0 im Projektstamm `python3 .local/ui24/records.py T32` zur Zuordnung der Messwerte, dann `python3 .AGENTS/tools/plan.py` und im Archiv `python3 tools/dev.py verify M08`.

### 24.12.2026 · T32 bestanden · M08 in Prüfung

- `python3 tools/dev.py check T32` im geprüften Archiv 8e6566ba mit Exit 0. [137 Tests](T32-ACCESS-020.json) in 776,44 Sekunden, einschließlich NFR-007-A01 und der drei neuen Browserfälle. Auch Sicherung der acht Volumes, Schlüssel und Konfiguration erfolgreich. Die [153 Einzelbelege](T32-Layout.md) enthalten die neuen Ansichten. Das ältere Messprotokoll T32-Layout.json bleibt dem früheren Stand zugeordnet.
- Kriterien, Wiederholungen und Status aktualisiert. `python3 .AGENTS/tools/plan.py` meldet 353 von 353 Prüfzeilen und 29 von 29 Teilzielen im MVP. Keine menschliche Sichtprüfung vorweggenommen.
- `python3 tools/dev.py verify M08` läuft in .local/ui24/8e6566ba. Bei Wiederaufnahme im Projektstamm `grep 'passed in' .local/ui24/M08.log` und `docker compose ls` prüfen. Nach allen acht Prüfgruppen die Testnamen zuordnen und die unabhängige Rücksicherungsprobe mit `python3 abnahme/restore.py` im geprüften Archiv wiederholen. Dann die bestehende lokale Demo auf aktive Arbeit prüfen, aktualisieren und M08 belegen.

### 24.12.2026 · M08 · Zwischenstand

- Im laufenden Archiv 8e6566ba sind M01 bis M05 mit 25, 43, 69, 81 und 92 Fällen bestanden. M06 hat begonnen. Das Protokoll bleibt in .local/ui24/M08.log. Nach dem Ende mit Exit 0 im Projektstamm `python3 .local/ui24/audit.py` für den Vergleich der Testnamen mit T32 und die Zuordnung zu allen 353 Prüfzeilen ausführen. Keine Änderung an der laufenden Vorführung.

### 24.12.2026 · M08 · Regression und Rücksicherung

- `python3 tools/dev.py verify M08` auf 8e6566ba bestand mit Exit 0. 25, 43, 69, 81, 92, 110, 128 und 137 Tests in acht getrennten Projekten. Der Abgleich mit `python3 .local/ui24/audit.py` bestätigte die Testnamen je Gruppe und die [Testbilanz](MVP-Testbilanz-Layout.csv). Alle 353 Zeilen haben Verweise auf die letzte Gruppe des [Messprotokolls](M08-Layout.json).
- `python3 abnahme/restore.py` im Archiv bestand mit Exit 0 einschließlich doppelter Zustellung und Berichtsabgleich. [Vergleich](M08-Layout-Wiederherstellung.json). Keine aktive Ausführung, Validierung, KI-Arbeit oder offene Aufnahme im Projekt aitf-m08. Bisheriges Image lokal zusätzlich mit aitf-m08:vor-layout-1d6810e markiert.
- `python3 tools/dev.py demo M08` im Archiv 8e6566ba gestartet. Bei Wiederaufnahme `tail -3 .local/ui24/demo.log` prüfen, danach Port, Betriebsbereitschaft, Bildkennung, Anmeldung und Bedienung im Browser kontrollieren.

### 24.12.2026 · [M08 abgeschlossen](M08-Layout.md)

- `python3 tools/dev.py demo M08` bestand mit Exit 0. Portal und Health-Endpunkt HTTP 200, ready bestätigt. Metabase auf Port 3000, bisherige lokale Autorisierung vorhanden. Separate Chromium-Sitzung im Compose-Dienst tests mit .local/ui24/live.py und Exit 0. Konten und Kopfzeile bei 1440, 768, 390 und 320 Pixeln, Sperrgründe, Profil und Abmeldung. Vor und nach der Probe eine vorhandene Sitzung und keine aktive Arbeit.
- Ein direkter Image-Vergleich scheiterte am bereits abgelösten Prüf-Tag. `docker buildx history logs` belegt das identische Anwendungsmanifest und die identische Konfiguration für alle drei Builds. Die [Kennungen](M08-Layout-Images.json) wurden mit den Laufprotokollen und dem laufenden API-Container abgeglichen.
- [Aktueller Abschluss](MVP-Abschluss.md) und [Wiederaufnahme](Wiederaufnahme.md). Vor einer Fortsetzung `git status --short`, `python3 .AGENTS/tools/plan.py` und `docker compose ls` prüfen. Die menschliche Prüfung und die echten QS-Nachweise bleiben offen. Für den Layoutumbau sind keine weiteren Entscheidungen erforderlich.
- `python3 .AGENTS/tools/plan.py` meldet den lokalen MVP vollständig und keine offenen automatischen Vorführungen. Der Stand samt Nachweisen ist lokal unter `refs/aitf/layout-8e6566ba-nachweise` gesichert. Der Arbeitszweig und der reguläre Git-Index bleiben unverändert.

### 24.12.2026 · T32 · Konfiguration und Stammdaten

- Auftrag zur Erweiterung des Grundlayouts. Basis refs/aitf/layout-8e6566ba-nachweise. Vorhandene Änderungen bleiben erhalten. Plan und Register für T32 abgeglichen. Drei Erstprüfungen und 150 Wiederholungen im MVP. T32 erneut aktiv und M08 offen. Die bisherigen Nachweise beziehen sich auf den vorherigen Stand.
- Adminfunktionen aus den Testläufen in einklappbare Menügruppen verlegen. Quellen im aktuellen Formular öffnen, Werte zentral pflegen. Freie Modellangaben getrennt von den freigegebenen Netzwerkzielen behandeln. Geheimnisreferenzen als benannte Verweise auf die vorhandenen freigegebenen Quellen, keine Schlüssel in Git.
- Nächster Schritt nach der Implementierung ist der Docker-Bau mit `docker build -f deploy/Appfile -t aitf-admin:probe .`, gefolgt von Browserprüfungen im isolierten Compose-Projekt. Die bestehende Demo bis zur Abnahme unverändert lassen.

### 24.12.2026 · T32 · Bedienprobe Konfiguration

- Menügruppen und eigene Seiten für Stammdaten, Teststeuerung, KI und Integration sowie Betrieb. Statusbenennungen, Jira und Analyseregeln sind unabhängig von vorhandenen Läufen erreichbar. Die Quellen öffnen in einem Dialog. Parameter stehen als sechs sichtbare Bereiche mit Eintragszahl und Suche bereit.
- Docker-Bau bestanden. Isoliertes Projekt aitf-check-a00d0a17. Mit `sh .local/admin/run.sh` bestanden zunächst fünf von sechs Fällen. Die exakte Labelsuche im neuen Test erfasste zusätzlich den Optionstext. Chromium bestätigte einen eindeutig benannten Combobox-Eintrag. Nach Auswahl über Rolle und Namen bestanden der Modelltest und die Skill-Prüfung aus T22 in 4,14 Sekunden. Mit `python3 .local/admin/probe.py python /local/shot.py` elf Seiten geprüft, 1440 und 390 Pixel ohne horizontalen Seitenüberlauf. Feldbreiten der Referenzen und des Parametereditors danach verbessert. Gemeinsame Quelle für Vertriebsbereiche im Katalog und beim Start ergänzt.
- Keine Änderung am Schema der Datenbank. Neue Namen als optionale Zuordnung in settings.json. Freie Endpunkte werden gespeichert, im lokalen Profil vor jedem Zugriff auf die vorhandenen Simulatorziele begrenzt. Nächster Schritt ist die erneute Prüfung mit dem aktualisierten Image, dann T32 und M08.

### 24.12.2026 · T32 · Regression der Menüpunkte

- Beim ersten größeren Vorlauf im Wegwerfprojekt aitf-check-9ee31307 waren 11 von 12 Prüfungen erfolgreich. REPORT-015-A01 fand die Bildschirmfrist nicht. Der Eintrag Aufbewahrungsfristen hatte noch keine zugeordnete Ansicht. In Workspace.vue die Seite ergänzt und die Prüfung von Überschriften und Rollen auf die neuen Seiten erweitert.
- Nach erneutem Docker-Bau mit `sh .local/admin/run.sh` im isolierten Projekt aitf-check-e1505afa alle zwölf Fälle in 16,48 Sekunden bestanden. Format, Ruff, mypy und Abhängigkeitsprüfung im Docker-Image ebenfalls bestanden. Die Quellenprüfung umfasst auch QS-Trennung, fehlende Rechte, Neuladen, Rückkehr aus dem Dialog und gesicherte Formularwerte. Mit `python3 .local/admin/probe.py python /local/finalshots.py` die Anwendungsansichten einschließlich Fristen erneut im Browser geprüft.
- Die nächste Gesamtprüfung läuft in einem Git-Archiv unter .local/admin. Die Datei .local/admin/snapshot enthält die Git-ID. Bei Wiederaufnahme den Status der Prüfprojekte und `tail -4 .local/admin/T32.log` ansehen. Nach Exit 0 die neuen Testnamen und Zahlen mit `python3 .local/admin/records.py T32` abgleichen und danach im selben Archiv M08 prüfen.

### 24.12.2026 · T32 bestanden · M08 erneut in Prüfung

- Stand 0ff19ab9 unter refs/aitf/admin-0ff19ab9. `python3 tools/dev.py check T32` im Archiv mit Exit 0. [139 Tests](T32-Admin.json) in 756,03 Sekunden. Acht Volumes, lokale Schlüssel und Konfiguration geprüft. Die [Einzelbelege für T32](T32-Admin.md) enthalten den Browservergleich. `python3 .AGENTS/tools/plan.py` bestätigt 353 von 353 Prüfzeilen im lokalen MVP. Menschliche Sichtprüfungen und externe Prüfungen unverändert offen.
- `python3 tools/dev.py verify M08` läuft in .local/admin/0ff19ab9. Bei Wiederaufnahme `grep 'passed in' .local/admin/M08.log` und `docker compose ls` prüfen. Bei Exit 0 im Projektstamm `python3 .local/admin/audit.py` für die Bilanz und im geprüften Archiv `python3 abnahme/restore.py` ausführen. Vor Aktualisierung der Vorführung aktive Arbeit prüfen.

### 25.12.2026 · M08 · Zwischenstand um Mitternacht

- Im laufenden Archiv 0ff19ab9 sind die ersten fünf Gruppen mit 25, 43, 69, 81 und 92 Tests bestanden. M06 bis M08 stehen noch aus. Gesamtstand erst nach Abschluss von `python3 tools/dev.py verify M08` bewerten. Die Datei .local/admin/M08.log enthält die bisherigen Durchläufe. Testdaten bleiben von der lokalen Demo getrennt.

### 25.12.2026 · [M08 abgeschlossen](M08-Admin.md)

- Gesamtstand 0ff19ab9. `python3 tools/dev.py verify M08` im geprüften Archiv endete mit Exit 0. Alle acht Gruppen bestanden. `python3 .local/admin/audit.py` bestätigte die [687 Testausführungen](M08-Admin.json) einschließlich der Wiederholungen und die [353 Prüfzeilen](MVP-Testbilanz-Admin.csv). Davon 138 Erstprüfungen, 15 Erstprüfungen mit eingeschränktem Umfang und 200 Wiederholungen.
- `python3 abnahme/restore.py` bestand mit Exit 0. [Getrennte Rücksicherung](M08-Admin-Wiederherstellung.json), erneute Zustellung und Berichtsvergleich bestanden. Keine aktive Sitzung oder laufende Arbeit vor dem Wechsel der lokalen Vorführung. Vorheriges Image unter aitf-m08:vor-admin-8e6566ba markiert. `python3 tools/dev.py demo M08` mit Exit 0. API und Portal HTTP 200. [Abgleich der Plattformmanifeste](M08-Admin-Images.json).
- Zusätzliche Chromium-Prüfung mit .local/admin/live.py im Compose-Dienst tests mit Exit 0. Kontrollen für die Seitenleiste, Quellen, Parametereditor, Modellfelder, Skill-Checkboxen, Fristen und Startansicht. Kein horizontaler Seitenüberlauf bei 320, 390, 768 und 1440 Pixeln. Probesitzung abgemeldet.
- [MVP-Abschluss](MVP-Abschluss.md) und [Wiederaufnahme](Wiederaufnahme.md) aktualisiert. Keine neue fachliche Blockade. Echte QS-Nachweise, menschliche Prüfung und produktive Freigabe weiterhin offen. Bei Fortsetzung zuerst `python3 .AGENTS/tools/plan.py` und `docker compose ls` prüfen. Der lokale Nachweisstand ist unter refs/aitf/admin-0ff19ab9-nachweise gesichert.

### 25.12.2026 · T32 und M08 · GUI-Vorgaben nachgeführt

- [Fachvorgaben](../01-soll/Anforderungen.md#layout-der-weboberfläche-access-020), [Modellzugänge](../01-soll/Anforderungen.md#anbieter-und-modelle), [MVP](../01-soll/MVP.md), [Ansichten](../01-soll/mockups/verwaltung/README.md) und [Schnittstellen](../02-architektur/Vertraege.md#weboberfläche-und-konfigurationszugriff) auf den Stand der lokalen Oberfläche gebracht. Die sieben betroffenen Kriterien behalten ihre IDs, damit die vorhandenen Nachweise zuordenbar bleiben.
- T02, T05, T09, T21, T22 und die [Browserprüfung in T32](../03-teilziele/T32.md#gemeinsame-browserprüfung) präzisiert. Die Vorführungen [M03](../04-meilensteine/M03.md), [M06](../04-meilensteine/M06.md) und [M08](../04-meilensteine/M08.md) enthalten die zugehörigen Bedienwege. Prüfzahlen im T32-Blatt an das unveränderte Register angeglichen.
- `python3 .AGENTS/tools/plan.py` meldet einen konsistenten Plan mit 206 Kriterien und 306 Pflichtwiederholungen. Der lokale Vergleich über `python3 .local/gui-definitionen/check.py` bestätigt fünf Menügruppen mit 16 Einträgen, drei Gruppen mit 16 Quellen und sechs Parameterbereiche im Vue-Code sowie identische Texte der sieben präzisierten Kriterien in den Arbeitsblättern.
- Nur Dokumentation geändert. [T32](T32-Admin.md) und [M08](M08-Admin.md) beziehen sich weiterhin auf `0ff19ab9`. Keine neuen Testläufe oder Freigaben. Menschliche Sichtprüfung und reale QS-Nachweise bleiben offen. Lokaler Dokumentationsstand unter `refs/aitf/gui-definitionen-20261225`. Bei [Wiederaufnahme](Wiederaufnahme.md) zuerst `python3 .AGENTS/tools/plan.py` ausführen.
