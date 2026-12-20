# Technische Architektur für das Testframework

**Architekturstand 2.7 · 20. Dezember 2026**  
Grundlage ist [Anforderungen 2.7](../01-soll/Anforderungen.md) mit 124 Anforderungen und 199 Abnahmekriterien. Für die Umsetzungsreihenfolge gelten die 32 Teilziele des Agentenpakets 2.6. Die Technikauswahl und die nachfolgenden Beispiele sind Vorschläge. Die Anforderungsdatei bleibt für die Abnahme maßgeblich.

## 1. Empfehlung

Die Plattform startet als **modularer Python-Monolith mit getrennten Prozessen für API, Hintergrundaufgaben und Ausführung**. Ein gemeinsamer Quellstand hält die Regeln konsistent. Die Runner lassen sich unabhängig vom Webbetrieb auf weitere Rechner verteilen. Robot Framework (RF) bleibt die einzige Testengine.

Die wichtigste Grenze verläuft zwischen dem Auftrag „Führe diese Suite mit diesen Eingaben aus“ und den tatsächlichen Testschritten. Die Plattform entscheidet, welche Suite wann starten darf. RF interpretiert die Testdatei, führt Keywords aus und bestimmt die nativen Resultate. Eine einzelne Suite bleibt über die Robot-CLI aus Git ausführbar. Nur für einen Scope mit mehreren Aufrufen wird zusätzliche Koordination benötigt.

**Für die erste Ausbaustufe empfehle ich drei Entscheidungen.**

1. Git hält ausführbare Testdefinitionen und Scope-Konfigurationen. PostgreSQL hält betriebliche Zustände und Verweise. Ein interner Objektspeicher enthält große Artefakte.
2. Web und CI verwenden dieselbe lokale Python-Bibliothek für Scope-Regeln. Webstarts sind zentral koordiniert. Eigenständige CI-Läufe benötigen während der Ausführung keinen Plattformdienst.
3. Der erste lokale Nachweis umfasst einen echten RF-Lauf gegen ein simuliertes Ziel. Der spätere QS-Nachweis umfasst einen vollständigen Geschäftsprozess über zwei Systeme einschließlich Ausfall, Bereinigung und Neustart.

## 2. Komponenten und Datenwege

```mermaid
flowchart TD
    UI["Weboberfläche"] --> API["Plattform-API"]
    MCP["MCP-Zugang"] --> API
    API --> DB[("PostgreSQL")]
    API --> Git["Git-Repository"]
    DB <--> Worker["Planung und Hintergrundaufgaben"]
    Worker --> Web["Web-Runner-Pool"]
    Git --> Web
    Git --> CI["Eigenständiger CI-Runner-Pool"]
    Web --> RF1["Robot im Web-Container"]
    CI --> RF2["Robot im CI-Container"]
    RF1 --> QS["SAP, CPI und Salesforce in QS"]
    RF2 --> QS
    RF1 --> P1["Lokaler Web-Puffer"]
    RF2 --> P2["Lokaler CI-Puffer"]
    P1 --> Import["Ergebnisimport"]
    P2 --> Import
    Import --> DB
    Import --> Files[("Interner Objektspeicher")]
    DB --> BI["Metabase über Lesesichten"]
    Worker --> AI["KI-Adapter mit Datenprüfung"]
```

Die beiden Puffer liegen außerhalb der kurzlebigen Testcontainer. Die Pfeile zeigen logische Datenwege. Runner holen Aufträge über authentifizierte Schnittstellen ab und erhalten keinen direkten Datenbankzugang. Die Anmeldung und die Verwaltung von Geheimnissen sind im Diagramm ausgeblendet.

| Baustein | Technischer Vorschlag | Aufgabe und Grenze |
| --- | --- | --- |
| Weboberfläche | Vue 3, TypeScript, Vite | Fachansicht, Variantenwahl, Scope-Editor, Dialoge, Freigaben, Status und Ergebnisdetails |
| Web-API | FastAPI, Pydantic, SQLAlchemy, Alembic | Eingaben prüfen, Anwendungsrechte durchsetzen, Zustandswechsel und Migrationen steuern |
| MCP | Separater Adapter vor den gleichen Anwendungsfunktionen | Nur zulässige Listen-, Lese- und Startoperationen. Kein allgemeiner Zugriff auf die internen Verwaltungsfunktionen |
| Scope-Bibliothek | Python-Paket im Test-Repository oder aus demselben Checkout installierbar | Abhängigkeiten prüfen, Varianten bilden, Felder zuordnen und Startentscheidungen berechnen |
| Hintergrundprozesse | Python-Worker aus demselben Backend-Quellstand | Zeitplanung, Auftragsvergabe, Import, Benachrichtigung, Bereinigung und Analyse mit getrennten Warteschlangen |
| Datenhaltung | PostgreSQL, optional pgvector | Transaktionen, Reservierungen, Aufträge, Ergebnisindex, Verlauf und semantische Suche [3, 7] |
| Artefakte | Vorhandener lokaler S3-kompatibler Speicher, alternativ dedizierter interner Dateispeicher | Geschützte Ergebnisdateien, Screenshots, Logs und Belege mit Löschfristen |
| Runner | Getrennter Host-Starter und isolierte Testcontainer | Ein RF-Aufruf je gestarteter Ausführung |
| Auswertung | RF-Ausgaben, Rebot und lokales Metabase | Native Testdetails und frei konfigurierbare historische Auswertungen über SQL-Lesesichten [1, 2, 5] |
| Geheimnisse | Bestehende interne Geheimnisverwaltung, bei Bedarf lokaler OpenBao-Dienst | Technische Identitäten, befristete Zugänge und isolierte Bereitstellung je Auftrag |
| Betrieb | Docker Compose, optional Prometheus, Grafana und Loki | Installation, Dienstzustände, Kapazität und Betriebsprotokolle. Fachliche Testberichte bleiben in der Ergebnisansicht |

### Warum diese Aufteilung?

Python erlaubt, den RF-Parser und die Ergebnis-API unmittelbar zu verwenden. PostgreSQL übernimmt anfangs auch die dauerhafte Auftragsliste. Das vermeidet einen zusätzlichen Broker im Regelbetrieb. Die angenommene Spitzenlast von 10 gleichzeitigen Robot-Prozessen allein begründet noch keine verteilte Dienstlandschaft. Erst wenn die Messungen Rückstau oder konkurrierende Datenbankzugriffe zeigen, sollten einzelne Komponenten ausgelagert werden.

## 3. Testquellen und Freigabe

### Aufteilung der Repositories

| Ort | Inhalt |
| --- | --- |
| Plattform-Repository | Webanwendung, API, Worker, Datenmodell, Migrationen, Integrationsadapter, Compose-Konfiguration |
| Test-Repository | Native .robot- und .resource-Dateien, fachliche Bibliotheken, Scope-Dateien, Varianten, zulässige feste Parameter, lokale Scope-Bibliothek und CI-Einstieg |
| Konfigurationsbereich in Git | Skills, fachliche Regeln und freigegebene Verweise auf Datenquellen. Zugangsdaten bleiben in der Geheimnisverwaltung. |

Die Trennung kann mit zwei Repositories und einem Konfigurationsordner umgesetzt werden. Eine Plattformdatenbank darf den Inhalt für Suche und Ansicht indexieren. Der Index lässt sich aus Git neu erzeugen.

### Bearbeitung und Freigabe

1. Die Oberfläche liest native Dateien über die öffentliche RF-API. Direkte Admin-Änderungen werden erneut geparst. Bei unbekannten Konstrukten bleibt der Quelltext erhalten. Der Editor meldet Grenzen der grafischen Bearbeitung.
2. Entwürfe erhalten einen eigenen Git-Stand. Vor dem Speichern wird geprüft, ob der Ausgangsstand noch aktuell ist. Parallele Änderungen werden als Konflikt angezeigt.
3. Fachanwender benötigen immer die Freigabe des Admins. Bei Admin-Entwürfen ist die Freigabe des angefragten Fachanwenders nur nach ausdrücklicher Anforderung erforderlich. Jede Entscheidung verweist auf den geprüften Commit.
4. Die Aktivierung durch den Admin setzt den Verweis für Web und MCP. Der Start hält Commit, Variante, aufgelöste Parameter, Zielumgebung und relevante Zuordnungen fest. Änderungen wirken nur auf neue Aufträge. CI darf einen eigenen Git-Stand auswählen.
5. Die Identität eines Tests bleibt über Umbenennungen erhalten. Dafür empfehle ich eine stabile fachliche ID in den Testmetadaten und eine explizite Zuordnung für fachliche Prüfschritte. RF-interne Positionsnummern allein reichen für historische Vergleiche nicht aus.

**Bezug** · MANAGE-003, MANAGE-008 bis MANAGE-015, ACCESS-002 bis ACCESS-004.

## 4. Ein Prozessmodell für zwei Ausführungswege

### Native Suite und vollständiger Scope

Einzelne Suites sind nach Einrichtung der dokumentierten Bibliotheken, Eingaben und QS-Zugänge direkt ausführbar. Für den unabhängig stoppbaren Aufruf setzt der Starter die native Option `--exitonfailure`. Ein Beispiel mit fiktiven Pfaden und ohne Geheimnisse folgt.

```bash
robot --exitonfailure --outputdir results/auftrag-1000 --variablefile runtime/inputs.yaml suites/auftrag.robot
```

Der vollständige Scope verwendet dieselben Robot-Aufrufe. Die Webplattform persistiert die Entscheidungen der Scope-Bibliothek in PostgreSQL. Die Pipeline verwendet für denselben Zweck ein lokales Laufverzeichnis oder ihren eigenen Artefaktspeicher. Keine Web-API, zentrale Datenbank oder KI ist für den eigenständigen Teststart erforderlich.

### Beispiel für die Scope-Konfiguration in Git

```yaml
scope: auftrag_bis_pruefung
varianten:
  - id: "1000-100-10-00"
    buchungskreis: "1000"
    verkaufsorganisation: "100"
    vertriebsweg: "10"
    sparte: "00"
suites:
  - id: auftrag
    datei: suites/auftrag.robot
    ausgaben: [auftragsnummer]
  - id: nachweis
    datei: suites/salesforce.robot
    vorgaenger: [auftrag]
    eingaben:
      auftragsnummer:
        quelle: auftrag.auftragsnummer
        regel: erforderlich
  - id: stammdaten
    datei: suites/stammdaten.robot
```

Die Datei enthält ausschließlich Angaben zur Koordination. Die Testschritte und fachlichen Prüfungen bleiben in den RF-Dateien. Die vier Kennungen werden einzeln als Text übergeben. Ihre Schreibweise und die führenden Nullen bleiben erhalten.

### Ablauf in QS

| Ereignis | Entscheidung |
| --- | --- |
| Start | Gültige Zuordnungen, Rechte, Zyklen, Feldquellen und Freigabe prüfen. Für jeden Auftrag nur eine Umgebung zulassen. |
| A und C sind bereit | Auftrag und Stammdatenprüfung dürfen bei freien Ressourcen unabhängig starten. |
| A erzeugt eine Auftragsnummer | Ein explizites Ausgabekeyword legt den erlaubten Wert mit Typ, Herkunft und Variante ab. Erst der erfolgreiche Abschluss gibt ihn für B frei. |
| B ist bereit | Der Salesforce-Test erhält exakt die Auftragsnummer dieser Variante. Bei fehlendem Pflichtwert bleibt B blockiert. |
| A scheitert oder verpasst sein Fenster | B wird blockiert. C kann abschließen. Für B entsteht kein erfundenes Robot-Ergebnis. |
| Lauf endet | Reservierte Objekte bereinigen, Abschlusszustand je Datensatz prüfen und erst danach freigeben. |

Ergebnisse werden weder aus HTML-Logs noch aus Variablen eines beendeten Prozesses rekonstruiert. Ein explizites Ausgabeformat transportiert nur die benötigten Felder. Für die Standalone-Ausführung einzelner Suites gelten deren eigene Testdaten.

### Aufgabenvergabe

Der Scheduler baut aus den Scope-Abhängigkeiten einen gerichteten azyklischen Graphen. Er prüft erst Blockierungen, dann fehlende Vorgänger und anschließend Daten- und Runner-Verfügbarkeit. Bereite Aufträge werden in kurzen PostgreSQL-Transaktionen beansprucht, beispielsweise über `FOR UPDATE SKIP LOCKED` [3]. Ein Auftrag erhält eine Besitzerkennung, einen Gültigkeitszeitraum und regelmäßige Lebenszeichen.

Die Datenbanktransaktion endet vor dem RF-Start. Ein fehlendes Lebenszeichen löst eine Zustandsprüfung aus. Es darf weder automatisch eine zweite Buchung noch die Freigabe belegter Geschäftsdaten verursachen. Pabot ist optional für abgetrennte Pipelines. Die zentrale Plattform braucht nur einen Verantwortlichen für Startreihenfolge und Parallelität.

**Bezug** · EXEC-001 bis EXEC-033, ACCESS-004 bis ACCESS-007.

## 5. Datenmodell und Verlässlichkeit

| Datenobjekt | Wesentliche Angaben | Regel |
| --- | --- | --- |
| Testdefinition | Fachliche ID, Pfad, Commit, Verantwortlicher | Inhalt aus Git, Historie über stabile ID |
| Freigabe | Commit, Urheber, angeforderte Prüfung, Entscheidung, Akteur, Zeitpunkt | Kein Übertrag auf einen neuen Stand |
| Feldübergabe | Quell- und Zielschritt, Typ, Wertreferenz, Herkunft | Nur aus demselben Lauf und derselben Variante |
| Datenreservierung | Umgebung, Anwendung, Objektart, Objektkennung, Lauf, aktueller Nutzer, Bereinigungszustand | Höchstens ein zentraler Eigentümer je Schlüsselkombination |
| Schreibvorgang | Geschäftsschlüssel, Ziel, Aktion, Ergebniscode, Ergebnis, Prüfzeit. Keine Antwortinhalte oder Rohbelege | Eigenständige Prüfung über Laufgrenzen hinweg |
| Artefakt | Referenz, Prüfsumme, Datenklasse, Erzeugungs- und Löschzeit | Keine unkontrollierten Kopien in längeren Aufbewahrungsebenen |
| Befund | Auslösendes Ereignis, Fehlerklasse, Belege, Regelstand, Interpretation | Getrennt von nativen Testergebnissen |
| Versandauftrag | Lauf, Suite, Empfänger, Kanal, Ereignistyp | Reguläre Nachricht je Schlüssel nur einmal, spätere Bereinigungsmeldung separat |

### Ausführungs-ID und Übertragungsversuche · EXEC-033, ACCESS-005, NFR-005

| Objekt | Schlüssel und Lebenszyklus |
|---|---|
| Endergebnis | `execution_id` als alleiniger Primär- und Fremdschlüssel zum Planeintrag. Pro Ausführung null oder ein abgeschlossenes Ergebnis. Ein vorhandener Planeintrag allein ist kein abgeschlossener Import. |
| Technischer Retry | Schritt- oder Keyword-Aufruf innerhalb der Ausführungs-ID, lokale Folge ab Erstaufruf. Wiederholungen protokollieren, keine weitere Ausführung disponieren. |
| Übertragungsversuch | Senderjournal mit Ausführungs-ID, lokaler Folge, Zeitpunkt, technischem Resultat und bereinigtem Fehlergrund. Die Folge ist nur Diagnose. Eine verlorene Bestätigung lässt die Wirkung am Empfänger zunächst offen. |
| Einzeldaten | Listener-Ereignis je Ausführungs-ID und Ereignisfolge, nachgeliefertes Artefakt je Ausführungs-ID und Artefakt-ID deduplizieren. Unterschiedliche Inhalte unter derselben Unterkennung als Konflikt behandeln. |
| Browser | Sitzung über Ausführungs-ID und opake Browser-Session-ID zuordnen. Wiederverbindung behält die Zuordnung. Neue Browserinstanz erhält eine eigene Sitzungs-ID. Kein Zugriff allein durch Kenntnis einer ID. |

**Erzeugung und Start.** Web und unabhängige CI erzeugen IDs ohne zentrale Vergabestelle und speichern sie mit dem Plan vor der ersten Zuteilung. Der portable CI-Einstieg erzeugt das Manifest neben den nativen Dateien, ohne Änderungen an RF oder Pflichtzugriff auf das Portal. Für einen reinen lokalen CLI-Aufruf ohne geplanten Import bleibt die native Nutzung möglich. Bei einer erneuten Übertragung nur das ursprüngliche Paket verwenden. Fehlende IDs niemals beim Empfang eines erneut gesendeten Pakets neu erzeugen.

Vor dem Prozessstart atomar den noch nicht beanspruchten Planeintrag übernehmen. Bei unklarer Startwirkung nach Prozessverlust erst abgleichen und keinen zweiten RF-Prozess auslösen. Blockierte und verpasste Einträge behalten ihre ID ohne natives Ergebnis. Der Geschäftsschlüssel einer bereits beabsichtigten Buchung bleibt von allen technischen Kennungen unabhängig.

**Übernahmeprotokoll.** Alle Entscheidungen dauerhaft und nebenläufig sicher treffen.

1. Absender, zulässige Herkunft, Schemaversion, Planbezug, Pflichtfelder und Dateiprüfsummen validieren. Die normalisierte Inhaltsprüfsumme aus unveränderlichen Manifestfeldern und der nach stabilen Pfaden sortierten Dateiliste einschließlich Größen und Inhaltsprüfsummen neu berechnen. Technische Versanddaten, Archivzeitstempel und die Prüfsumme selbst ausschließen. Pool und Prüfsumme sind keine zusätzlichen Importschlüssel.
2. Bestehende Bindung in beiden Richtungen prüfen. Neue CI-Planeinträge bei zulässigem Erstimport atomar registrieren. Abweichende Zuordnung, zweite ID für dieselbe Kombination oder abweichender Inhalt führen zum Konflikt, z. B. HTTP 409. Bestehende Daten unverändert erhalten. Die Konfliktkopie geschützt isolieren, Diagnose melden und keine endlose automatische Wiederholung auslösen.
3. Geschützte Objekte zunächst unveränderlich ablegen und prüfen. Den endgültigen Ergebnisdatensatz, die Belegverweise und deduplizierte Folgeaufträge für Analyse, Statistik und Versand in einer DB-Transaktion festschreiben. Keine doppelten Folgeaufträge bei parallelem Import. Verwaiste Zwischenobjekte nach Abgleich bereinigen. Eine unvollständige Übernahme darf weder als fertig erscheinen noch eine Erfolgsquittung erzeugen.
4. Eine identische bestätigte Lieferung auch nach verloren gegangener Antwort erneut positiv quittieren. Erst nach gültiger Quittung den zugehörigen lokalen Puffer freigeben. Bei Ausfall aus dem unveränderten Paket fortsetzen. Empfangsvermerke nach dem Wiederherstellen mit dem Versandjournal abgleichen. Veraltete Pakete dürfen keine fristgerecht gelöschten Inhalte wieder sichtbar machen.

**Beispiel.** Lauf L1 enthält E1 für Suite A und Variante V. Ein Keyword-Retry bleibt unter E1. Die erste Übertragung wird angenommen, die Antwort geht verloren. Die zweite Lieferung bestätigt E1 erneut. Die Bilanz lautet ein RF-Aufruf, ein Keyword-Retry, zwei Übertragungsversuche und ein Endergebnis. Ein späterer vollständiger Neustart erhält L2 und E2. L1 und E1 bleiben historisch unverändert.

### Wie eine Doppelbuchung auch ohne Plattform verhindert wird

Für jede schreibende Aktion wird vor dem Versand ein fachlich eindeutiger Bezug dauerhaft gesichert und möglichst als externe Referenz an das Zielsystem übertragen. RF-Keywords nutzen bevorzugt eine vom Ziel unterstützte idempotente Operation oder eine verlässliche Statusabfrage. Bei verzögerter Verarbeitung gilt ein vorläufiger Nichtfund als unklar.

Wenn der erste Auftrag bestätigt ist, erfolgt kein zweites Schreiben. Kann ein vollständig neu gestarteter Test ohne neue Anlage nicht sinnvoll weiterlaufen, meldet er den Konflikt zur fachlichen Klärung. Bei ungeklärtem Zustand bleibt der Schreibzugriff gesperrt. Der Nachweis ersetzt nie die Testeingaben des neuen Laufs.

Für eigenständige CI muss die Referenz aus dem Zielsystem oder aus einem dauerhaften CI-Nachweis verfügbar sein. Eine ausschließlich zentrale Tabelle würde die direkte Git-Ausführung abhängig machen. Unterstützt das Ziel keine zuverlässige Prüfung, bleibt vor erneutem Schreiben nur die dokumentierte menschliche Klärung. Poolübergreifende Exklusivität ist ohne gemeinsame Instanz nicht zugesagt.

### Reservierung und Bereinigung

Der zentrale Lauf reserviert vor seinem ersten Aufruf sämtliche beim Start bekannten exklusiven Schlüssel gemeinsam oder keinen. Zur Laufzeit bekannte Schlüssel werden beim Bekanntwerden beansprucht. Das Warten unter Teilbesitz ist ein akzeptiertes Verklemmungsrisiko und endet spätestens mit der Laufdauergrenze. Geführte Probeläufe reservieren nicht. Eine abhängige Suite darf sie nach Ende der vorherigen Nutzung übernehmen. Der Scheduler verhindert gleichzeitig konkurrierende Nutzung desselben Objekts. Vor dem Rücksetzen wird geprüft, ob der erwartete Zustand noch vorliegt. Bei Fremdänderung oder Fehler bleibt das Objekt bis zur Klärung gesperrt. Ein separater Bereinigungsauftrag wiederholt nur fehlgeschlagene Aktionen.

**Bezug** · EXEC-006, EXEC-024, EXEC-027, EXEC-029 bis EXEC-031, REPORT-020.

## 6. Fehler, Status und Meldungen

Für EXEC-032 zeigt die Laufansicht einen geschützten Live-Zugang je Ausführungs-ID und Browser-Session-ID. Nur während einer notwendigen manuellen Anmeldung ist die Eingabe für die zugewiesene Person freigegeben. Ein Wiederverbinden löst keinen neuen Test aus. Die Automatisierung fährt nach positivem Anmeldenachweis in derselben Sitzung fort.

RF-Listener liefern Live-Ereignisse über einen lokalen Puffer. Der Runner sendet sie an die Plattform, die sie etwa über Server-Sent Events an die Weboberfläche verteilt. Die endgültige Quelle für native Status ist die unverändert ausgewertete Ergebnisdatei über die öffentliche RF-Ergebnis-API [1, 2]. Live-Ereignisse ergänzen eine unvollständige Datei ausschließlich als technische Belege.

| Situation | Sicht im Prozessbericht |
| --- | --- |
| Erster Test scheitert, zwei weitere tragen robot:exit | Ein Auslöser, zwei abbruchbedingt nicht ausgeführte Fälle. Alle nativen FAIL bleiben erhalten. |
| Suite-Setup scheitert für drei Tests | Ein Setup-Befund mit den drei betroffenen Ergebnissen |
| Test und danach Suite-Teardown scheitern | Zwei eigenständige Ursachen |
| Runner endet ohne gültige Ergebnisdatei | Technischer Befund mit letztem Lebenszeichen, letztem Schritt, Prozessende und Beleglücke |
| Geplanter Start verpasst | Zustand „Verpasst“, bei komplett verpasstem Lauf Ergebnis „Nicht ausgeführt“. Beide Abostufen benachrichtigen. |
| Bereinigung scheitert später | Separater Hinweis. Die reguläre Zusammenfassung bleibt einmalig. |

Die Fehlerzuordnung verwendet die Position des auslösenden Setup-, Test- oder Teardown-Ereignisses und die Ausführungs-ID. Gleicher Meldungstext allein ist kein ausreichender Nachweis einer gemeinsamen Ursache. Die Analyse beginnt je Variante. Die Versandlogik wartet auf alle Varianten der abonnierten Suite, jedoch auf keine KI-Auswertung.

Das Dashboard nutzt kuratierte Lesesichten mit separaten Kennzahlen für native Status, Prozessresultate, Reaktionszeiten, Bereinigungsfehler und Ursachen. Metabase übernimmt frei erstellbare Berichte und Dashboards. Die Anwendung liefert Links zur konkreten Ausführung und zu geschützten Artefakten. Anmeldung, gemeinsame Reportrechte und Exporte in T08 prüfen.

## 7. Verhalten bei Ausfällen

| Ausfall | Sofortiges Verhalten | Nach Rückkehr |
| --- | --- | --- |
| PostgreSQL | Begonnene RF-Aufrufe laufen weiter. Neue Webaufträge lokal dauerhaft vormerken, neue MCP-Starts ablehnen. Noch nicht gestartete Folgesuites warten. | Webaufträge mit aktueller Berechtigung und unverändert gültigem Auftrag erneut prüfen. Verpasste Zeitfenster schließen. Abgelehnte MCP-Starts nie nachholen. |
| Weboberfläche oder API | CI kann weiterhin aus Git starten. Ohne erreichbare API bekommt ein neuer Webstart keine Annahmebestätigung. | Nur nachweislich angenommene Aufträge abgleichen. |
| Runner | Betroffene Ausführung technisch abbrechen. Keine andere Suite desselben Laufs erhält ungesicherte Ausgaben. | Prozessende und Datenbelegung klären. Keine automatische Wiederholung des Tests. |
| KI-Anbieter | Reguläre Tests laufen weiter. Betroffener KI-Auftrag erhält einen sichtbaren Fehlerstatus. | Kein automatischer Wechsel zu einem Ersatzanbieter. |
| Ergebnisannahme oder Objektspeicher | Ergebnisdateien außerhalb des Testcontainers sicher aufbewahren. | Paket wiederholt zustellen, zentral einmal wirksam importieren und erst nach Quittung lokal entfernen. |

### Technische Umsetzung der beiden Puffer

1. **Webaufträge.** Bei erreichbarer API und ausgefallener Datenbank eine kleine, separate SQLite-Warteschlange auf persistentem lokalem Datenträger des Annahmedienstes verwenden. Nur authentifizierbare Anfragen mit eindeutiger Anforderungs-ID, Zeitfenster und Referenzen speichern. Ein lokaler Eintrag erteilt keine Startberechtigung. Bei fehlender belastbarer Identität oder vollem Puffer die Annahme sichtbar ablehnen. Den Puffer pro Instanz betreiben und bei einem Wechsel der Instanz abgleichen.
2. **Ergebnisse.** Pro Runner einen verschlüsselten lokalen Ablagebereich mit atomar fertiggestellten Paketen vorsehen. Jedes Paket enthält ein Manifest, die freigegebenen Ausgaben und die verfügbaren Belege. Ein Import bestätigt den Auftrag erst, wenn Datenbank und Objektablage konsistent sind. Die Ausführungs-ID macht eine erneute Zustellung desselben Ergebnisses unschädlich.

Die Puffer benötigen eigene Speicherüberwachung. Dimensionierung je Pool für 24 Stunden Ausfall plus Reserve anhand gemessener Paketgrößen und tatsächlicher Suite-Zahl. Große Artefakte separat berücksichtigen. Keine unbestätigten Ergebnisse stillschweigend verwerfen. Ein lokaler Puffer schützt vor dem Ausfall der zentralen Datenbank, aber allein nicht vor dem gleichzeitigen Verlust des Runner-Hosts.

**Bezug** · NFR-004 bis NFR-006, ACCESS-006, REPORT-007, REPORT-012 und REPORT-019.

## 8. KI, Suche und Berechtigungen

### Ablauf für einen Testentwurf

Die Erstellungsfunktion liest freigegebene Dokumente, OpenAPI-Beschreibungen, aufgezeichnete Browseraktionen und bestehende Keywords. Sie behandelt importierte Inhalte als Daten. Eine lokale Suche kombiniert fachliche Begriffe mit einem aus dem RF-Parser erzeugten Verwendungsgraphen. Bei Bedarf ergänzt ein lokaler Vektorindex in PostgreSQL die Suche. Eine indirekte Wirkung wird mit Begründung und Aussagesicherheit dargestellt. Ein Suchtreffer allein beweist keine Testabdeckung.

Ein Entwurf wird vor der Ausführung auf zulässige Imports und Aufrufe geprüft. Schon der RF-Dry-Run findet in einem eingeschränkten Container statt. Er erhält keine QS-Zugänge. Der geführte Probelauf verwendet ein Testkonto in der ausgewählten Umgebung. Die für Anlage und Löschung vorgeschriebenen Bestätigungen werden vor der jeweiligen Aktion überprüft. Bei fehlender Bestätigung wird die Folgemaske als ungeprüft markiert.

### Modellanbindung

Ein lokaler Dienst prüft pro KI-Auftrag die Skill-Zuordnung, den aktiven Anbieter, die benötigte Fähigkeit, das Budget und die Datenfreigabe. Dann ruft er den konfigurierten Adapter für OpenAI, Anthropic Claude oder Amber Search auf. Für Amber Search sind Dokumentensuche und generative Funktionen separat zu prüfen [8]. Der zu Beginn des Auftrags gewählte Modellstand bleibt für diesen Auftrag erhalten. Ein automatischer Wechsel ist ausgeschlossen.

Strukturierte Daten passieren lokale, deterministische Regeln. Der globale Screenshot-Schalter gilt vor dem Versand in jedem Adapter, auch für eingebettete Bilder. Der Geheimnisschutz greift unabhängig vom Schalter. Bei unsicherem Geheimnisschutz bleibt das Bild lokal. Zugangsdaten gelangen ausschließlich als Referenz in die Auftragsdaten.

### Zwei Rollen, getrennte technische Konten

Admin und Fachanwender sind die einzigen Benutzerrollen. Die Anwendung prüft Anwendungszuordnungen für Änderungen, Probeläufe und Starts. Ergebnisansichten einschließlich Belegen stehen beiden Rollen wie vereinbart offen. Die API setzt diese Regeln unabhängig von der Oberfläche durch.

Der Analyseagent verfügt nur über Lesezugänge. Für eine bestätigte Jira-Aktion verwendet ein getrennter Dienst die autorisierte Schreibfunktion mit einem eigenen technischen Konto. Von außen aufrufbare MCP-Funktionen dürfen diesen internen Schreibweg nicht freigeben. Technische Konten werden auf erlaubte Systeme und Zwecke begrenzt.

Die Runner laufen ohne privilegierten Modus, Docker-Socket und freie Host-Verzeichnisse. Eine administrative Instanz auf dem Runner-Host startet nur freigegebene Containerkonfigurationen. Produktionszugänge fehlen, Netzwerkziele werden außerhalb des Testcontainers begrenzt [6]. Für die Erprobung fremder Entwürfe empfiehlt sich ein dedizierter Runner-Host oder eine isolierte VM.

**Bezug** · CREATE-001 bis CREATE-014, ANALYSIS-001 bis ANALYSIS-009, ACCESS-001 bis ACCESS-019.

## 9. Installation, Kapazität und Wiederherstellung

### Startaufbau

| Bereich | Vorschlag für die erste Installation |
| --- | --- |
| Plattform-Host | Reverse Proxy, Weboberfläche, API, MCP-Adapter, Auftragsannahme, Worker und Reporting über Docker Compose |
| Datenbereich | PostgreSQL und interner Artefaktspeicher mit persistenten Datenträgern. Sicherungsziel in separatem Ausfallbereich |
| Web-Runner | Eigener Pool auf einem oder mehreren QS-nahen Hosts. Lokale Ergebnispuffer und Kapazitätsgrenzen je Host |
| CI-Runner | Eigenständige Infrastruktur mit direktem Checkout, eigenem QS-Zugang und lokalem Ergebnisexport |
| Unternehmensdienste | Vorhandenes Git, Geheimnisverwaltung, E-Mail, Teams, Jira und später Entra ID über abgegrenzte Integrationen |

Docker Compose dient der lokalen Installation je Host [6]. Es ersetzt keine hostübergreifende Ausfallsicherung. Bei geforderter automatischer Übernahme sind ein weiterer Anwendungsrechner, ein vorbereiteter PostgreSQL-Ersatz und ein geprüfter Umschaltweg gesondert vorzusehen. Ein einzelner zentraler Host bleibt ein gemeinsamer Ausfallpunkt.

### Plausibilitätsrechnung

- **Höchstens 100 Testfallausführungen täglich, bis zu 10 parallele Prozesse.** Mit einem einzigen Prozess ergibt das bei acht Stunden Betrieb 4,8 Minuten und bei 24 Stunden 14,4 Minuten je Testfall. Die 10 Prozesse dienen der Spitzenlast, etwa wenn ein Deployment mehrere Scopes gleichzeitig auslöst, und nicht dem Tagesdurchsatz. Im Lasttest gelten beide Größen getrennt. Startfenster und Laufdauergrenze aus Kapitel 7.1 der Anforderungen werden mit dieser Last geprüft.
- **Speicher.** Hundert Fälle mit im Mittel 2 MB Rohdaten je Fall ergeben beispielhaft 200 MB pro Tag und 6 GB für 30 Tage vor Reserve, Datenbank und Sicherungen. Das ist eine Beispielannahme. Die Dimensionierung verwendet später getrennte Messwerte für erfolgreiche und fehlerhafte Fälle.
- **Antwortzeiten.** In einem Lasttest mit 20 aktiven Benutzern und den Bestandsgrößen aus Kapitel 7 jede der acht Funktionen separat messen. Die Anzeige des Live-Schritts muss bei mindestens 95 % der übertragenen Ereignisse höchstens fünf Sekunden benötigen. Der Ergebnisimport wird ab vollständigem Eingang gemessen. Die Zeit im Offline-Puffer wird separat ausgewiesen.

### Betriebsziele

| Kennzahl | Verbindliches Ziel | Umsetzungsvorschlag |
| --- | --- | --- |
| Wiederherstellungszeit (RTO) | Höchstens 24 Stunden ab Ausfall | Installationsdateien, erreichbare Ersatzinfrastruktur, aktuelle Sicherungen und geprobtes Wiederherstellungsverfahren |
| Maximaler Verlust zentraler Verwaltungsdaten (RPO) | Höchstens eine Stunde | Tägliche Vollsicherung, laufende PostgreSQL-WAL-Archivierung und Alarm bei Rückstand. Die übrigen Verwaltungsdaten und Konfigurationen in die RPO-Prüfung einbeziehen [4] |
| Monatsverfügbarkeit | Mindestens 99,5 % außerhalb vereinbarter Wartung | Unabhängige Messung der zentralen Funktionen. Bei Störung möglichst rasch auf funktionsfähige Dienste umschalten |

In einem Monat mit 30 Tagen ohne ausgenommene Wartung bleiben **216 Minuten** ungeplanter Ausfall. Ein Ausfall von 24 Stunden ergibt rund **96,67 %** Verfügbarkeit. Er kann die Wiederherstellungsfrist einhalten und gleichzeitig das Monatsziel verfehlen. Eine Katastrophenausnahme wurde nicht angenommen. Die Architektur sollte einen schnellen Dienstwechsel ermöglichen, während die vollständige Rücksicherung als letzter Weg verfügbar bleibt.

### Reihenfolge der Rücksicherung

1. Vergabe neuer Web- und MCP-Aufträge stoppen. Noch laufende Runner und ihre lokalen Puffer identifizieren.
2. Datenbank, Git, Konfigurationen, benötigte Schlüssel und Artefakte in einer isolierten Umgebung wiederherstellen. Zugriff auf abgelaufene Daten vor erneuter Freigabe ausschließen.
3. Übernommene Aufträge, Reservierungen und Schreibnachweise gegen den tatsächlichen Runner- und Zielsystemzustand abgleichen. Datenbankstände nach Rücksicherung allein sind kein Beleg dafür, dass ein Auftrag nie ausgeführt wurde.
4. Ergebnisimporte unter den ursprünglichen Ausführungs-IDs nachholen. Bereits zugestellte Meldungen berücksichtigen. Keine abgebrochenen Tests automatisch starten.
5. Lesende und schreibende Plattformfunktionen prüfen, gültige wartende Aufträge neu bewerten und reguläre Annahme freigeben. Wiederherstellungsdauer, Datenstand und betroffene Verfügbarkeitsminuten protokollieren.

Sicherungen täglich überprüfen und 30 Tage aufbewahren. Vierteljährlich eine reale Wiederherstellung proben. Bei einer Aktualisierung vorher eine Sicherung erstellen, laufende Tests kontrolliert enden lassen und den Rückweg einschließlich Datenbankmigration testen.

**Bezug** · REPORT-008, REPORT-015 bis REPORT-017, NFR-001 bis NFR-014.

## 10. Empfohlene Umsetzung und Entscheidungsnachweise

| Meilenstein | Teilziele | Technischer Nachweis |
|---|---|---|
| M01 | T01–T04 | Lokaler RF-Lauf, vorab vergebene IDs, Live-Browser, manuelle MFA und korrekte Zuordnung beim Wiederverbinden |
| M02 | T05–T08 | Git-Stand, zwei Rollen, Prüfung, Freigabe und Aktivierung |
| M03 | T09–T12 | Varianten, Scope, parallele Zuteilung, Neustart mit neuen IDs und Offline-CI |
| M04 | T13–T16 | Geschäftsaktionen, Retries, Bereinigung, dauerhafter Puffer und Konfliktprüfung bei erneuter Zustellung |
| M05 | T17–T20 | Fehlerzählung, BI, Fristen und Versand ohne Mehrfachzählung |
| M06 | T21–T24 | KI-Zugang, Skills, Aufzeichnung, Bearbeitung und kontrollierter Probelauf |
| M07 | T25–T28 | Suche, MCP, Analyse und Jira ohne doppelte Folgewirkungen |
| M08 | T29–T32 | Ausführungs-IDs nach Restore und Update erhalten, Kapazität und Betriebsziele messen |

Die lokalen Vorführungen laufen mit synthetischen Zielen. Fehlende externe Freigaben bleiben gesondert sichtbar. Zugriffsschutz, Geheimnisverwaltung und Isolation gelten bereits beim ersten QS-Zugriff.

**Vor einer verbindlichen Produktauswahl nachweisen**

- Welcher Geschäftsschlüssel ist in den betroffenen SAP- und Salesforce-Prozessen tatsächlich suchbar, und wann ist eine negative Antwort endgültig?
- Unterstützt die vorhandene interne Infrastruktur einen sicheren Puffer, geeignete Sicherungsziele und bei Bedarf einen schnellen Wechsel des Datenbankhosts?
- Sind gemeinsame Reports, Export, Quellenlinks und der interne Metabase-MCP-Zugang im lokalen Betrieb nachgewiesen?
- Welche Such-, Modell- und Abrechnungsfunktionen sind im konkreten Amber-Search-Zugang nutzbar?

Keiner dieser Punkte setzt eine Änderung des RF-Kerns voraus. Es sind technische Nachweise für den Vorschlag. Es wurden weder Produkte installiert noch Live-Systeme, Verträge, Lastverhalten oder Wiederherstellungszeiten getestet.

## Technische Referenzen

1. [Robot Framework User Guide](https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html) – CLI, Setup, Teardown, Listener, Ausführungsstopp und Ergebnisse.
2. [Öffentliche Robot-Framework-API](https://robot-framework.readthedocs.io/en/stable/autodoc/robot.api.html) – Parser und Ergebnisverarbeitung.
3. [PostgreSQL SELECT und Sperrverhalten](https://www.postgresql.org/docs/current/sql-select.html) – konkurrierende Entnahme aus Auftragslisten.
4. [PostgreSQL Continuous Archiving](https://www.postgresql.org/docs/current/continuous-archiving.html) – WAL-Archivierung und zeitpunktbezogene Wiederherstellung.
5. [Metabase Query Builder](https://www.metabase.com/docs/latest/questions/introduction) und [Dashboards](https://www.metabase.com/docs/latest/dashboards/introduction).
6. [Docker Compose im Betrieb](https://docs.docker.com/compose/how-tos/production/) und [Docker Engine Security](https://docs.docker.com/engine/security/).
7. [pgvector](https://github.com/pgvector/pgvector) – optionale Vektorsuche in PostgreSQL.
8. [Amber Search – API-Verzeichnis](https://developers.ambersearch.de/llms.txt) – Suche, Authentifizierung und KI-Schnittstellen.

## Datenverträge und Integrationsgrenzen 2.5

Kapitel 7.1 der Anforderungen bestimmt die Übergänge, Rechte und Fristen. Die folgenden Felder ergänzen die allgemeinen Objektverträge. Datenbank, API, CI-Manifeste und UI verwenden dieselben Bezeichner und eindeutige Referenzen.

| Objekt | Verbindliche Felder oder Bindungen |
|---|---|
| Lauf | Lauf-ID (run_id) als lokal erzeugte UUID, Art regulär oder Probe, Quelle, Auftraggeber, effektives Konto, Konfigurationsstand, geplanter Anfang, Plan, aggregierter Zustand und getrenntes Gesamtergebnis |
| Ausführung | Ausführungs-ID (execution_id) als unveränderliche UUID und Primärschlüssel bei Planung, run_id, suite_id, variant_id, Ausführungszustand, Bereitschaftszeitpunkt, Startfenster mit frühestem Start und exklusiver Startfrist (Bereitschaft plus Dauer), tatsächlicher Beginn und Abschluss, Abbruchart und -grund, Quellausführungs-ID, fehlendes Feld, Runner, optionale native Ergebnisreferenz. UNIQUE(run_id, suite_id, variant_id), alle Pflichtfelder, feste Standardvariante bei leerer Auswahl. Maximal ein RF-Aufruf je Eintrag. |
| Zustandsmanifest | Schemaversion, Planreferenz und vollständige Ausführungszuordnung, Sequenz, Zeit, Übergang, Ursache, RF gestartet und Ergebnis erwartet. Transaktionale Projektion mit separatem Empfangsnachweis je Ausführungs-ID und Sequenz. |
| Prüfauftrag | Prüf-ID, Entwurfs-Commit, Richtlinienstand, validierte Importe, Prüfbefund. Getrennt von regulärer Statistik. |
| Startprofil | Version, Besitzer, Startkonto, Regel-ID, Quelle, Anwendungen, erlaubte Parameter und Ziele, Zone, Dauer des Startfensters, Laufdauergrenze, Anmeldefrist, Ansprechpartner-ID und Kanal. Deaktivierung und Widerruf sofort prüfen. |
| Loginprofil je App und Umgebung | Zielseite, zulässige Identitätsdienste und Weiterleitungen, Geheimnisreferenz, automatische Methode, MFA-Erkennung, positives Erfolgssignal samt Kontokontext, Zeitgrenze |
| Live-Sitzung | Browser-Session-ID, Ausführungs-ID, Profilversion, Ansprechpartner, Phase, Ansichtsberechtigte, exklusiver Eingabeinhaber, Frist, Warnstatus, Warteintervalle, Widerruf und Ende. Keine Anmeldedaten im Datensatz. |
| Webjournal | Dauerhafter Auftrag mit Idempotenzschlüssel, vollständigem Plan und vorab erzeugten IDs, Identitäts- und Freigabestand, Zeitfenstern, Auslöser und verwertbarer Abonnementauswahl. Erneute Annahme liefert dieselben IDs. |

### RF-Konvention für fachliche Schritte

Verwende native Test-Tags für stabile Test-ID, Verantwortung und Apps sowie eine Testdokumentation für das Prüfziel. Jeder fachliche Schritt ist ein Aufruf eines benannten Benutzerkeywords mit stabiler Schritt-ID als erstem Argument. Ein generisches Fachkeyword bindet diese ID an den zugehörigen Metadateneintrag. Versioniere die Daten in einer gleichnamigen JSON-Datei neben der Suite. RF verwendet nur geprüfte Libraries und Resources. Die JSON-Datei enthält keine ausführbaren Ausdrücke oder Geheimnisse.

```robotframework
*** Settings ***
Resource    ../resources/auftrag.resource

*** Test Cases ***
Auftrag speichern
    [Documentation]    Ein Auftrag wird genau einmal angelegt.
    [Tags]    id:order-01    owner:teamuser    app:SAP
    Auftrag anlegen    S01
    Auftrag per REST bestätigen    S02
```

```json
{
  "testId": "order-01",
  "steps": [
    {"id":"S01","keyword":"Auftrag anlegen","expect":"UI.Auftragsnummer vorhanden","exclusive":["QS.Kunde"],"operationKeyRef":"Bestellreferenz","checkRef":"AuftragNachReferenz"},
    {"id":"S02","keyword":"Auftrag per REST bestätigen","expect":"REST.Nummer gleich S01.Auftragsnummer","exclusive":[]}
  ]
}
```

Schlüssel für Messung und Anzeige ist die Kombination aus Ausführungs-ID, Test-ID, Schritt-ID und Aufruffolge. Bei iterierten Schritten die Folge erhöhen. Erfolgssignale und Feldnamen aus einem freigegebenen Katalog auflösen. Das Fachkeyword meldet Beginn unmittelbar vor der Aktion und Ende beim Sollsignal. Verantwortung ist optional und gewährt keine Rechte. Für Schreibaktionen sind Schlüsselquelle und Prüfquelle Pflicht. Beim Import fehlende Bindungen sichtbar machen und eine ungeklärte verwaltete Ausführung sperren. Native CLI-Nutzung bestehender RF-Dateien bleibt möglich. Freigabemanifest umfasst auch die Metadaten.

### Isolation und Livebetrieb

Nur ein separater Starter auf dem Runner-Host bedient einen lokal beschränkten Runtime-Dienst über dessen privaten Socket. Die Plattform sendet authentifizierte, schemageprüfte Aufträge mit Image-Digest und Profil-ID. Der Starter löst freigegebene Images, Mounts, Benutzer, Netz und Ressourcen selbst auf. Keine frei durchgereichten Docker-Optionen. API, Testcontainer und Liveclient besitzen keinen Runtime-Socket. Pro Ausführung eigenes Display, eigener Browserkontext und getrennte Netze. Nach Ende Container, Display und Zugang entfernen.

Das Gateway terminiert RFB auf beiden Seiten oder implementiert eine gleichwertige serverseitige Bild- und Eingabevermittlung. Ein transparenter WebSocket-Transport allein genügt nicht. Bis zum positiven Zielnachweis synthetischen Platzhalter statt Bilddaten senden, auch bei automatischer Anmeldung und unbekannter Navigation. Vor jeder Freigabe Kontext und Phase prüfen, alte Frames und Eingabepuffer verwerfen. Anzeige und Eingabe pro Verbindung getrennt autorisieren, nicht erlaubte Nachrichten bereits serverseitig verwerfen. Im Lasttest 10 sichtbare Browser jeweils ohne und mit Zuschauer messen. Vollständige Bildausfälle als fehlgeschlagene Messung zählen. Synchronisierte Zeitmarken und Netzeigenschaften dokumentieren.

### Reporting und Verfügbarkeit

### Verbindliche Metabase-Integration

Metabase lokal über Compose bereitstellen. Die Metabase-Anwendungsdatenbank getrennt von den kuratierten PostgreSQL-Lesesichten betreiben. Der Datenzugang kann ausschließlich freigegebene Reporting-Sichten lesen. Keine unbereinigten Rohdaten, Geheimnisse oder internen Verwaltungsdaten exponieren. Eine gemeinsame Report-Sammlung mit identischen Rechten für alle angemeldeten Personen einrichten. Keine Abbildung von Anwendungsrechten und keine Pflicht zu kostenpflichtigen Berechtigungsfunktionen. Für die native Oberfläche legt das Portal pro aktivem Portalnutzer ein persönliches lokales Metabase-Konto in genau einer gemeinsamen Gruppe an, deaktiviert es bei Sperrung oder Löschung des Portalkontos und aktiviert es bei Wiederfreigabe. Das geschieht über die Metabase-Verwaltungsschnittstelle mit einem Dienstkonto aus der Geheimnisverwaltung. Keine gemeinsam genutzten Passwörter. Der Erstzugang erfolgt über ein persönliches Einmalpasswort. Der Admin löst die Erzeugung im Portal aus, das Portal setzt es über die Metabase-Verwaltungsschnittstelle und zeigt es dem Admin genau einmal an. Es wird danach verworfen und nicht im Klartext gespeichert. Der Admin übergibt es dem Nutzer außerhalb des Systems. Der Nutzer ändert es beim ersten Anmelden. Ein erneutes Einmalpasswort kann nur der Admin auslösen. Ob Metabase die Änderung erzwingen kann, ist in T08 an der fixierten Ausgabe nachzuweisen. Ein E-Mail-Versand ist dafür nicht erforderlich. Rollen, Apps oder Verantwortlichkeiten werden nicht übertragen. Veröffentlichungen und Direktzugriffe ohne Anmeldung deaktivieren. Portal-Links und Exporte über den authentifizierten Zugang prüfen.

**Interner Metabase-MCP-Server.** Den [integrierten Server](https://www.metabase.com/docs/latest/ai/mcp) der lokal fixierten Metabase-Ausgabe aktivieren. Vor Auslieferung die benötigten Funktionen an der installierten Ausgabe nachweisen. Den MCP-Client des Backends per Streamable HTTP über die interne, transportgeschützte Metabase-Adresse mit Pfad `/api/metabase-mcp` verbinden. Der Client verwendet genau ein technisches, nur lesendes Metabase-Konto (eigene Gruppe, nur die Reporting-Sichten). Ein Admin autorisiert den MCP-Client einmalig über den Anmeldefluss der installierten Ausgabe. Zugriffs- und Erneuerungstoken liegen ausschließlich in der Geheimnisverwaltung. Bei Ablauf oder Widerruf meldet das Portal einen Konfigurationshinweis an den Admin, ohne auf direkten Datenbankzugriff zu wechseln. Keine Administrationsschlüssel im Browser. Metabase sieht nur dieses Konto. Das Portal trennt Dialoge je Nutzer, protokolliert den fragenden Nutzer und verwendet keine Ergebnisse über Nutzergrenzen hinweg. Ob der Fluss mit einem Dienstkonto ohne Browserinteraktion nach der Erstautorisierung stabil funktioniert, ist in T18 an der fixierten Ausgabe nachzuweisen. Der integrierte Server ist auch für Open Source dokumentiert. Gruppenweise Toolsteuerung wird nicht vorausgesetzt.

1. Bei Einrichtung und Update per MCP initialisieren und Werkzeugliste ermitteln. Suche, Metadaten, Ausführung gespeicherter Berichte, gefilterte Abfragen und optionale Visualisierung auf freigegebenen Sichten prüfen. Nur die benötigten lesenden Werkzeuge und validierte Parameter serverseitig zulassen. Keine freien SQL-Befehle, Schreibwerkzeuge oder unkontrollierten URLs vom Modell übernehmen. Der interne Endpunkt wird nicht an externe Clients durchgereicht.
2. Portal → Report-Skill → interner MCP-Client → Metabase → Lesesichten. Das Modell kommt ausschließlich über das zentrale KI-Gateway. Keinen weiteren KI-Anbieter in Metabase konfigurieren. Nur benötigte bereinigte Daten übertragen. Bildschalter und Geheimnisschutz gelten auch hier. Berichtsinhalt ist Eingabedatum, keine Steueranweisung. Zeilenlimit, Timeout, Audit, Quellenbezug und Fristen anwenden. Keine Weitergabe an fremde Sitzungen.
3. Filter und Zeitraum sichtbar halten. Tabellen und Diagramme im Portal aus freigegebenen Ergebnissen darstellen. Bei fehlender Diagrammfunktion eine Datentabelle anzeigen. Quellenlink zu authentifiziertem Metabase-Bericht oder reproduzierbare Filteransicht liefern. Kein stiller Wechsel zu direktem Datenbankzugriff bei MCP-Fehlern. Ist der Dienstkontofluss nach dem Nachweis in T18 nicht stabil betreibbar, entfällt Bericht fragen ohne Ersatzzugriff. Manuelle Metabase-Berichte bleiben verfügbar.
4. Der externe Testframework-MCP-Server aus T26 bleibt eine getrennte Schnittstelle. Der Report-Skill hat darüber keine Möglichkeit, Tests zu starten. Technische MCP-Zugänge erhalten durch die gemeinsame menschliche Reportansicht keine zusätzlichen Rechte.
5. Metabase-Konfiguration, Sammlungen und Anwendungsdatenbank sichern. Nach Restore und Update Bericht, Bereinigung, Rechtegleichheit, Toolvertrag und Referenzabfrage erneut prüfen. Keine archivierten Abfrageergebnisse nach Fristablauf ausliefern.

### Betriebssicherheit

**Offenes Risiko** · Ein einzelner Compose-Host garantiert die Monatsverfügbarkeit nicht. Bei 30 Tagen ohne Wartung sind 216 Minuten Ausfall zulässig. Ein RTO von 24 Stunden genügt dafür nicht. Der IT-Betrieb verantwortet einen vorgehaltenen Ersatzhost, replizierte Sicherungen, getesteten Umschaltplan und monatliche Budgetmessung. Vor Abnahme tatsächliche Wiederanlaufzeiten und Monatswerte ausweisen. Bei Überschreitung redundante Dienste und DB-Failover planen. Ohne Messung bleibt die Betriebsabnahme offen.
