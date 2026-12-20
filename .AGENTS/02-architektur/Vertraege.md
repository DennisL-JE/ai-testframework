# Architektur und verbindliche Übergaben

## Repository und Verantwortlichkeiten

Beginne als modularer Monolith mit separaten Prozessen für API, Hintergrundaufgaben und Runner. Teile fachliche Logik über lokale Pakete. Keine verteilte Dienstlandschaft ohne nachgewiesenen Bedarf. Die Kürzel der Aufgabenblätter bezeichnen Module, keine zusätzlichen Repositorys.

| Pfad ab Projektstamm | Eigentum und Grenzen |
|---|---|
| apps/web | Vue 3, TypeScript, Router, Formulare, Status und Ereignisstrom. Verwende z. B. Monaco für native Dateien. Kein eigener allgemeiner grafischer Flow-Editor erforderlich. |
| apps/api | FastAPI, validierte Ein- und Ausgaben, Autorisierung, Audit, transaktionale Dienste. Gemeinsame Fachmodule z. B. unter apps/api/modules. |
| apps/worker | Zeitplan, Auftragsverteilung, Import, Benachrichtigung, Aufbewahrung, Analyse. Keine fachlichen Schreib-Retries im Queue-Framework. |
| apps/runner | Getrennter vertrauenswürdiger Starter, Prozessüberwachung, Ereignisse und lokaler Puffer. Nur er erhält die unbedingt erforderlichen Startrechte. |
| packages/plan, packages/rf, packages/keywords | Installierbare Python-Pakete ohne Serverimport. Graph, Eingaben, RF-Anbindung und Fachbibliotheken. CI funktioniert mit denselben Versionen. |
| contracts | Versionierte JSON-Schemas, API-Spezifikation und gültige sowie ungültige Beispiele. Clienttypen daraus ableiten. |
| examples, demo, ci | Eigenständig aus Git ausführbare Testdefinitionen, lokale Beispielziele und Pipeline-Beispiel. Produktive Definitionen in angebundenem Git-Repository. |
| deploy, ops, tools, docs | Docker Compose, lokale Verwaltung, Migrationen, Betrieb, Handbücher und Prüfbefehle. |
| tests | Unit-, Vertrags-, Integrations-, Browser-, Ausfall-, Last- und Abnahmetests mit getrennten Fixtures. |
| .AGENTS | Nur Implementierungsauftrag, Arbeitsstand und Belegverweise. Keine Laufzeitabhängigkeit der Software. |

PostgreSQL mit versionierten Migrationen und transaktionaler Auftragsvergabe verwenden. Artefakte außerhalb der DB geschützt ablegen. Lokale Geheimnisverwaltung mit Entwicklungsprofil und austauschbarem Produktionsadapter realisieren. Versionen der Plattformkomponenten, Python-Pakete, Node-Pakete, Browser und Images nach Kompatibilitätstest festschreiben. Externe Plattformdienste nur für zugelassene KI. Metabase selbst betreiben, nur bereinigte Lesesichten freigeben. Bei einem belegten Funktionshindernis eine gleichwertige lokal betreibbare Reporting-Lösung nach der Fachspezifikation einsetzen und die Entscheidung dokumentieren.

## Fachobjekte und Grenzen

| Vertrag | Mindestinhalt und Invariante |
|---|---|
| Definition | Stabile IDs für Test, Suite, Schritt und Scope. Git-Commit, Pfad, Referenzdatenstand, Parameter, aufgelöste Importe und Bibliotheksversionen. Fachansicht aus Dateien rekonstruierbar. Datenbank dient als Index. |
| Freigabe | Entwurfs-ID, Urheber, exakter Commit und Manifest, angeforderter Prüfer, Entscheidung, Akteur und Zeitpunkt. Ein Wechsel des aktiven Stands betrifft künftige verwaltete Starts. |
| Startauftrag | Kanal, Idempotenzschlüssel, Identität, gewünschte Auswahl, Umgebung, Startfenster, Referenzstand, Anwendungsmenge. Gleicher Schlüssel mit abweichenden Daten ist ein Konflikt. Webvormerkung ist noch keine Ausführungsberechtigung. |
| Laufplan | Lauf-ID, unveränderlicher Stand, Vorgänger, Varianten, normalisierte Eingaben, App-Versionen, Herkunft und Freigabe. Store und Worker prüfen dieselbe Schema-Version. |
| Ausführung | Ausführungs-ID bei der Planung vergeben. Pro Lauf, Suite und Variante maximal ein Planeintrag und ein RF-Aufruf. Vollständiger Neustart mit neuer Lauf-ID und neuen Ausführungs-IDs. |
| Übergabe | Ausführung der Quelle, Feld, Regel, geschützter Wert und Empfänger. Nur innerhalb derselben Variante und desselben Laufs. Eingaben einmalig explizit injizieren. |
| Reservierung | Umgebung, Datensatz, Laufbesitzer, aktuell schreibende Ausführung, offene Wiederherstellung und Freigabegrund. Atomare Vergabe aller Schlüssel. Ein abgelaufenes Lebenszeichen beweist keine freie Ressource. |
| Schreibabsicht | Vor Versand unabhängig von der Lauf-ID auffindbarer Geschäftsschlüssel, Ziel, Aktion, Prüfquelle, Wirkung und Nachweis. Unklarheit stoppt Schreiben. Keine automatische neue Buchung nach technischem Timeout. |
| Verlauf | Ausführung, monotone Sequenz, Ereignistyp, Zeitpunkt in UTC, Schritt, bereinigte Daten. Doppelte Ereignisse ignorieren, Lücken anzeigen und nachladen. Nutzerdarstellung mit Zeitzone. |
| Ergebnismanifest | Schemaversion, Ausführungs-ID, Lauf-ID, Suite-ID, Varianten-ID, Quellpool, RF-Version, Commit, Artefaktliste mit Größen und Prüfsummen, Abschlussgrund. Identischer Import wiederholbar, abweichender Inhalt zum selben Schlüssel wird isoliert. |
| Analyse und Versand | Ursachen-ID, Belegverweise, Regel- und Modellstand, Eingabestand, Unsicherheit. Eindeutige Nachrichten je Benutzer, Suite, Lauf, Kanal und Nachrichtenart. Keine Rohdatenkopien in langfristigen Übersichten. |

### Ausführungs-ID und Übertragungsversuche · EXEC-033, ACCESS-005, NFR-005

| Objekt | Schlüssel und Lebenszyklus |
|---|---|
| Lauf | `run_id` als lokal erzeugte UUID. Ein neuer vollständiger Start erhält eine neue Lauf-ID. Die wiederholte Annahme desselben Auftrags liefert den bestehenden Plan. |
| Ausführung | `execution_id` als unveränderliche UUID und Primärschlüssel. Zusätzlich `UNIQUE(run_id, suite_id, variant_id)`. Alle drei Werte sind verpflichtend. Für die leere Parameterkombination einen festen Standardwert verwenden. |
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

## Entwicklungsschnittstellen

Versioniere die fachlichen HTTP-Wege unter `/api/v1`. Implementiere mindestens Anmeldung, Katalog, Entwürfe, Prüfung, Aktivierung, Scopes, Starts, Laufstatus, Ereignisse, Ergebnisimport, Berichte, Analysen und Administration. Liefere pro neuem Endpunkt Berechtigungstest, Eingabeprüfung, Fehlercodes und OpenAPI-Beispiel ohne Geheimnisse. Trenne Anwenderzugänge, interne Worker-Identitäten und externe MCP-Zugänge. Nur explizit erlaubte Operationen anbieten. Ereignisse über einen wiederaufnehmbaren Stream bereitstellen. Auftragsannahme vor längeren Arbeiten bestätigen, sobald sie dauerhaft gesichert ist.

Git- und DB-Schreibvorgänge über prüfbare Zustandsübergänge verbinden. Erst bestätigte Commits für Aktivierung verwenden. Bei Konflikten den vorherigen aktiven Stand bewahren. Für Queue, Import, Versand und Wiederherstellung Unterbrechungen vor und nach jedem dauerhaften Schritt testen. Bei unklarer externer Wirkung erst abgleichen. Nur interne, belegbar idempotente Operationen automatisch wiederholen.

## Entscheidungen, die nicht erneut aufgerollt werden

- Native RF-Auswahl, Variablen, Ressourcen, Listener, Result-API, Rebot und Status verwenden. Browser Library und RequestsLibrary bevorzugen. Kein eigener RF-Interpreter. Kein pauschales Rerun fehlgeschlagener Schreibtests. Pabot und DataDriver sind für das Zielbild keine Voraussetzung.
- Fachanwender und Admin sind die einzigen menschlichen Rollen. Befugnisse an allen Zugängen erzwingen. Zuständigkeit verleiht keine Rechte. Für beide Rollen gleich tiefe, anwendungsübergreifende Einsicht in bereinigte Ergebnisse.
- Der Testcontainer läuft ohne Root, privilegierten Modus oder Docker-Socket. Nur freigegebene Images und Bibliotheken, Quellen nur lesbar, eigene Arbeits- und Ausgabeorte. Netz und Identität abhängig von Prüfung oder QS. Schutz gilt auch in der Pipeline.
- Genau ein globaler Schalter für die Übermittlung von Screenshots an externe KI. Bei Erstinstallation aus. Keine Einzel- oder Anwendungsoption. Geheimnisschutz in jedem Zustand. Kein Modellwechsel bei Ausfall. Skills, Anbieter und Modell je Auftrag festhalten. Übermittlungsregeln bei jedem Versand erneut anwenden.
- Kein Benutzer muss eine zweite technische Oberfläche bedienen, um einen Test zu erstellen oder zu starten. Admin-Dateisicht und fachliche Schritte beziehen sich auf dieselbe Quelle. Desktop-Automatisierung und ein produktiver Entra-Rollout sind spätere Erweiterungen.

## Browser-Livezugang und MFA · EXEC-032 ab T04

**Technischer Vorschlag.** Verwende für verwaltete Browserläufe einen sichtbaren Browser in einer je Ausführung isolierten virtuellen Anzeige im Runner. Prüfe den Einsatz einer vorhandenen Streamingkomponente wie noVNC mit einem lokalen VNC-Dienst hinter einem authentifizierten WebSocket-Gateway. Zeige nur die dem Test zugeordnete Anzeige, einschließlich der im Test verwendeten Tabs. Der RF-Browser und der angezeigte Browser müssen dieselbe Instanz sein. Kein zweiter Browser mit kopierten Cookies, kein Vorschaubild aus dem Bericht. Teste mit realem Browser und tatsächlichem Stream. Kapsele den Transport hinter einem Adapter und dokumentiere die geprüfte Bibliothekswahl.

**Sitzung.** Vergib pro Browserinstanz eine neue opake Sitzungs-ID und binde sie an die Ausführungs-ID. Der Runner meldet Bereitschaft, Anmeldebedarf, erfolgreichen Login und Ende. Der Laufdialog zeigt Button und Status ohne Neuladen. Für jeden Verbindungsaufbau und jede Übernahme serverseitig Identität und Rechte prüfen. Portalinterner Link ohne Zugangsdaten, keine öffentlichen Display-, Debug- oder Steuerports. Keine Freigabe über externe MCP-Werkzeuge. Zugriff über geschützte Verbindung, kurzlebige Berechtigungen und überprüfte Herkunft. Rechteverlust und Sitzungsende schließen offene Verbindungen. Bei nicht erreichbarer Rechteprüfung keine neue Freigabe erteilen.

**Zugriffsregel als Implementierungsannahme.** Beobachten dürfen angemeldete Personen mit aktueller Ausführungsberechtigung für alle beteiligten Anwendungen. Eingeben darf nur der berechtigte Starter oder bei einem unbeaufsichtigten Auftrag der vorab gebundene berechtigte Ansprechpartner. Für die Anmeldephase genau eine aktive Eingabeverbindung atomar vergeben. Andere Zuschauer vor Anzeige der Anmeldemaske aus dem Bildstrom nehmen. Server und Runner verwerfen alle Eingaben außerhalb der erlaubten Phase, auch bei manipuliertem Client. Zwischenablage, Dateiübertragung und Zugriff auf fremde Fenster unterbinden. Auf das freigegebene Anmeldeziel und erforderliche Identitätsdienste begrenzen. Keine Fernbedienung des übrigen Tests.

**Ablauf.** Im RF-Setup die vorgesehene Anmeldung verwenden. Erforderliche MFA über Dienstkonfiguration oder eindeutige Herausforderung erkennen. Keine blinden Anmeldewiederholungen. Bei Übergabe konkurrierende Browseraktionen stoppen, Lebenszeichen und Zustandsprüfung fortführen. Die testseitige Prüfung des angemeldeten Zustands erfolgt über ein definiertes positives Signal im erwarteten Ziel und im richtigen Kontokontext. Kein bloßer Klick und kein bloßer Wechsel der URL. Vor dem ersten Fachschritt Eingaberecht entziehen, ausstehende Eingaben verwerfen und genau einmal fortfahren. Bei gleichzeitigem Timeout, Abbruch oder Erfolg nur einen atomaren Abschluss zulassen.

**Ausnahmen.** Frist je Anmeldephase ab erster Aufforderung führen, nicht durch Reconnect verlängern. Als lokalen Startwert fünf Minuten verwenden, für die Demo verkürzbar. Übergeordnete Laufgrenzen respektieren. Bei Abbruch oder ausbleibendem Nachweis keine fachlichen Schritte. Den Grund getrennt vom RF-Resultat ausweisen. Bei Sitzungsende Browserprofil, Transport und Zugriffsrechte beseitigen. Unabhängige CI kann über denselben Runner-Adapter optional eine lokale Ansicht anbieten. Keine Portalabhängigkeit einführen.

**Datenschutz und Messung.** Vor Anzeige der Anmeldung sämtliche automatischen Screenshots, Traces, Videoaufnahmen, DOM-Auszüge und Eingabeprotokolle der Authentifizierungsphase unterbinden, auch bei Fehler oder Timeout. Die interaktive Übertragung ist flüchtig. Nur Akteur, Zeitpunkt, Ausführungsbezug und Ergebnis des Zugriffs protokollieren. Mit einer sichtbaren laufenden Uhr und eindeutigen Markern im Demo-Browser Bildlatenz und Zuordnung prüfen. Ein lokales Entwicklungsziel von höchstens einer Sekunde Bildverzug im 95. Perzentil separat berichten. Es ist kein zusätzlich vereinbarter Betriebsgrenzwert. Die Frist für Listener-Ereignisse ist davon unabhängig.

## Ausführungszustände · REPORT-011

**Blockiert** ist ein endgültiger Zustand der betroffenen Ausführung vor dem RF-Start. Er tritt ein, wenn ein Vorgänger gemäß Kapitel 1 die Ausführung endgültig verhindert oder ein zwingender Übergabewert fehlt. Der Planer wechselt aus Geplant oder Wartend direkt nach Blockiert und speichert Ausführungs-ID, Ursache, ursprüngliche Quellausführung und gegebenenfalls das fehlende Feld. Die Sperrwirkung wird nur entlang abhängiger Zweige derselben Variante weitergegeben. Vorübergehend belegte Ressourcen führen zu Wartend. Eine bereits laufende Ausführung kann nicht mehr blockiert werden.

Bei einem Abbruch bleibt die unmittelbar gestoppte Ausführung Abgebrochen. Noch nicht gestartete Folgesuites, die deshalb nicht laufen dürfen, werden Blockiert. Verpasst bezeichnet das abgelaufene eigene Startfenster. Bei einem vollständig verpassten Gesamtstart gilt die Verpasst-Regel für den gesamten Start. Endzustände sind Abgeschlossen, Abgebrochen, Verpasst und Blockiert. Kein erneuter Start aus einem Endzustand unter derselben Ausführungs-ID.

Eine Blockierung erzeugt keinen RF-Aufruf, keinen RF-Status, keine eigene Fehlerursache für die Fehlerzählung und keine zweite Ursachenanalyse. Die Oberfläche verlinkt auf den auslösenden Vorgang. Der Abschluss und die Benachrichtigung warten bei blockierten Ausführungen auf keine Ergebnisdatei. Das Gesamtergebnis folgt weiterhin der Prioritätstabelle.
