# Technische Architektur für das Testframework

Grundlage ist [Anforderungen](../01-soll/Anforderungen.md) mit 125 Anforderungen und 206 Abnahmekriterien. Für die Umsetzungsreihenfolge gelten die 32 Teilziele des Plans. Die Technikauswahl und die nachfolgenden Beispiele sind Vorschläge. Die Anforderungsdatei bleibt für die Abnahme maßgeblich.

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
| Artefakte | Verschlüsseltes Dateisystem-Volume hinter einer Speicherschnittstelle, ein S3-kompatibler Dienst ist später über einen Adapter möglich | Geschützte Ergebnisdateien, Screenshots, Logs und Belege mit Löschfristen |
| Runner | Getrennter Host-Starter und isolierte Testcontainer | Ein RF-Aufruf je gestarteter Ausführung |
| Auswertung | RF-Ausgaben, Rebot und lokales Metabase | Native Testdetails und frei konfigurierbare historische Auswertungen über SQL-Lesesichten [1, 2, 5] |
| Geheimnisse | Bestehende interne Geheimnisverwaltung, bei Bedarf lokaler OpenBao-Dienst | Technische Identitäten, befristete Zugänge und isolierte Bereitstellung je Auftrag |
| Betrieb | Docker Compose, optional Prometheus, Grafana und Loki | Installation, Dienstzustände, Kapazität und Betriebsprotokolle. Fachliche Testberichte bleiben in der Ergebnisansicht |

### Warum diese Aufteilung?

Python erlaubt, den RF-Parser und die Ergebnis-API unmittelbar zu verwenden. PostgreSQL übernimmt anfangs auch die dauerhafte Auftragsliste. Das vermeidet einen zusätzlichen Broker im Regelbetrieb. Die angenommene Spitzenlast von 10 gleichzeitigen Robot-Prozessen allein begründet noch keine verteilte Dienstlandschaft. Erst wenn die Messungen Rückstau oder konkurrierende Datenbankzugriffe zeigen, sollten einzelne Komponenten ausgelagert werden.

### Navigation und gemeinsame Pflegeformulare

- `Workspace.vue` hält die aktive Seite, die Menübreite und die geöffneten Gruppen. `TopBar.vue` bleibt bei Seitenwechseln erhalten. Die Kopfleiste und die Berichtsansicht teilen den Sitzungszustand über `report.ts`. Die Katalogsuche funktioniert auch ohne KI-Zugang.
- `sources.ts` führt die Quellen und die sechs Parameterbereiche. `Definitions.vue` gruppiert die Quellen. `SourceLink.vue` öffnet aus dem Formular denselben `SourceDialog.vue`. Verschachtelte Dialoge schließen in umgekehrter Reihenfolge. Der Aufrufer aktualisiert die betroffene Auswahl und behält seine übrigen Eingaben.
- `Parameters.vue` und `References.vue` verwenden denselben versionierten Konfigurationsstand. `Models.vue` und `Skills.vue` trennen Modellzugänge und Skill-Pflege. Nach einer Checkbox-Aktion zeigt die Oberfläche die vom Server bestätigte Zuordnung. Für alle Wege gilt der [Vertrag zum Konfigurationszugriff](Vertraege.md#weboberfläche-und-konfigurationszugriff).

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

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „Ausführungs-ID und Übertragungsversuche · EXEC-033, ACCESS-005, NFR-005“. Er wird hier nicht wiederholt.

### Wie eine Doppelbuchung auch ohne Plattform verhindert wird

Für jede schreibende Aktion wird vor dem Versand ein fachlich eindeutiger Bezug dauerhaft gesichert und möglichst als externe Referenz an das Zielsystem übertragen. RF-Keywords nutzen bevorzugt eine vom Ziel unterstützte idempotente Operation oder eine verlässliche Statusabfrage. Bei verzögerter Verarbeitung gilt ein vorläufiger Nichtfund als unklar.

Wenn der erste Auftrag bestätigt ist, erfolgt kein zweites Schreiben. Kann ein vollständig neu gestarteter Test ohne neue Anlage nicht sinnvoll weiterlaufen, meldet er den Konflikt zur fachlichen Klärung. Bei ungeklärtem Zustand bleibt der Schreibzugriff gesperrt. Der Nachweis ersetzt nie die Testeingaben des neuen Laufs.

Für eigenständige CI muss die Referenz aus dem Zielsystem oder aus einem dauerhaften CI-Nachweis verfügbar sein. Eine ausschließlich zentrale Tabelle würde die direkte Git-Ausführung abhängig machen. Unterstützt das Ziel keine zuverlässige Prüfung, bleibt vor erneutem Schreiben nur die dokumentierte menschliche Klärung. Poolübergreifende Exklusivität ist ohne gemeinsame Instanz nicht zugesagt.

### Reservierung und Bereinigung

Der zentrale Lauf reserviert vor seinem ersten Aufruf sämtliche beim Start bekannten exklusiven Schlüssel gemeinsam oder keinen. Zur Laufzeit bekannte Schlüssel werden beim Bekanntwerden beansprucht. Das Warten unter Teilbesitz ist ein akzeptiertes Verklemmungsrisiko. Es zählt zur Laufdauer der wartenden Ausführung und endet spätestens mit der Laufdauergrenze. Geführte Probeläufe reservieren nicht. Eine abhängige Suite darf sie nach Ende der vorherigen Nutzung übernehmen. Der Scheduler verhindert gleichzeitig konkurrierende Nutzung desselben Objekts. Vor dem Rücksetzen wird geprüft, ob der erwartete Zustand noch vorliegt. Bei Fremdänderung oder Fehler bleibt das Objekt bis zur Klärung gesperrt. Ein separater Bereinigungsauftrag wiederholt nur fehlgeschlagene Aktionen.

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

## Datenverträge und Integrationsgrenzen

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „Datenverträge und Integrationsgrenzen“. Er wird hier nicht wiederholt.

### RF-Konvention für fachliche Schritte

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „RF-Konvention für fachliche Schritte“. Er wird hier nicht wiederholt.

### Isolation und Livebetrieb

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „Isolation und Livebetrieb“. Er wird hier nicht wiederholt.

### Reporting und Verfügbarkeit

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „Reporting und Verfügbarkeit“. Er wird hier nicht wiederholt.

### Verbindliche Metabase-Integration

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „Verbindliche Metabase-Integration“. Er wird hier nicht wiederholt.

### Betriebssicherheit

Der verbindliche Text steht in [Vertraege.md](Vertraege.md) im Abschnitt „Betriebssicherheit“. Er wird hier nicht wiederholt.

