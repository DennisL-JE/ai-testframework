# Architektur und verbindliche Übergaben

## Repository und Verantwortlichkeiten

Beginne als modularer Monolith mit separaten Prozessen für API, Hintergrundaufgaben und Runner. Teile fachliche Logik über lokale Pakete. Keine verteilte Dienstlandschaft ohne nachgewiesenen Bedarf. Die Kürzel der Aufgabenblätter bezeichnen Module, keine zusätzlichen Repositorys.

| Pfad ab Projektstamm | Eigentum und Grenzen |
|---|---|
| apps/web | Vue 3, TypeScript, Vite, Router, Formulare, Status und Ereignisstrom. Verwende z. B. Monaco für native Dateien. Kein eigener allgemeiner grafischer Flow-Editor erforderlich. |
| apps/api | FastAPI, validierte Ein- und Ausgaben, Autorisierung, Audit, transaktionale Dienste. Gemeinsame Fachmodule z. B. unter apps/api/modules. |
| apps/worker | Zeitplan, Auftragsverteilung, Import, Benachrichtigung, Aufbewahrung, Analyse. Keine fachlichen Schreib-Retries im Queue-Framework. |
| apps/runner | Getrennter vertrauenswürdiger Starter, Prozessüberwachung, Ereignisse und lokaler Puffer. Nur er erhält die unbedingt erforderlichen Startrechte. |
| packages/plan, packages/rf, packages/keywords | Installierbare Python-Pakete ohne Serverimport. Graph, Eingaben, RF-Anbindung und Fachbibliotheken. CI funktioniert mit denselben Versionen. |
| contracts | Versionierte JSON-Schemas, API-Spezifikation und gültige sowie ungültige Beispiele. Clienttypen daraus ableiten. |
| examples, demo, ci | Eigenständig aus Git ausführbare Testdefinitionen, lokale Beispielziele und Pipeline-Beispiel. Produktive Definitionen in angebundenem Git-Repository. |
| deploy, ops, tools, docs | Docker Compose, lokale Verwaltung, Migrationen, Betrieb, Handbücher und Prüfbefehle. |
| tests | Unit-, Vertrags-, Integrations-, Browser-, Ausfall-, Last- und Abnahmetests mit getrennten Fixtures. |
| .AGENTS | Nur Implementierungsauftrag, Arbeitsstand und Belegverweise. Keine Laufzeitabhängigkeit der Software. |

PostgreSQL mit versionierten Migrationen und transaktionaler Auftragsvergabe verwenden. Artefakte außerhalb der DB geschützt ablegen. Lokale Geheimnisverwaltung mit Entwicklungsprofil und austauschbarem Produktionsadapter realisieren. Versionen der Plattformkomponenten, Python-Pakete, Node-Pakete, Browser und Images nach Kompatibilitätstest festschreiben. Externe Plattformdienste nur für zugelassene KI. Metabase selbst betreiben, nur bereinigte Lesesichten freigeben. Metabase ist verbindlich.

## Fachobjekte und Grenzen

| Vertrag | Mindestinhalt und Invariante |
|---|---|
| Definition | Stabile IDs für Test, Suite, Schritt und Scope. Git-Commit, Pfad, Referenzdatenstand, Parameter, aufgelöste Importe und Bibliotheksversionen. Fachansicht aus Dateien rekonstruierbar. Datenbank dient als Index. |
| Freigabe | Entwurfs-ID, Urheber, exakter Commit und Manifest, angeforderter Prüfer, Entscheidung, Akteur und Zeitpunkt. Ein Wechsel des aktiven Stands betrifft künftige verwaltete Starts. |
| Startauftrag | Kanal, Idempotenzschlüssel, Identität, gewünschte Auswahl, Umgebung, Startfenster, Referenzstand, Anwendungsmenge. Gleicher Schlüssel mit abweichenden Daten ist ein Konflikt. Webvormerkung ist noch keine Ausführungsberechtigung. |
| Laufplan | Lauf-ID, unveränderlicher Stand, Vorgänger, Varianten, normalisierte Eingaben, App-Versionen, Herkunft und Freigabe. Store und Worker prüfen dieselbe Schema-Version. |
| Übergabe | Ausführung der Quelle, Feld, Regel, geschützter Wert und Empfänger. Nur innerhalb derselben Variante und desselben Laufs. Eingaben einmalig explizit injizieren. |
| Reservierung | Umgebung, Datensatz, Laufbesitzer, aktuell schreibende Ausführung, offene Wiederherstellung und Freigabegrund. Atomare Vergabe aller beim Start bekannten Schlüssel. Zur Laufzeit bekannte Schlüssel werden beim Bekanntwerden beansprucht. Das Warten zählt zur Laufdauer der wartenden Ausführung und endet spätestens mit der Laufdauergrenze, Grund Ressourcenwartezeit. Geführte Probeläufe reservieren nicht. Ein abgelaufenes Lebenszeichen beweist keine freie Ressource. |
| Schreibabsicht | Vor Versand unabhängig von der Lauf-ID auffindbarer Geschäftsschlüssel, Ziel, Aktion, Prüfquelle, Wirkung und Ergebniscode ohne Antwortinhalte oder Rohbelege. Unklarheit stoppt Schreiben. Keine automatische neue Buchung nach technischem Timeout. |
| Verlauf | Ausführung, monotone Sequenz, Ereignistyp, Zeitpunkt in UTC, Schritt, bereinigte Daten. Doppelte Ereignisse ignorieren, Lücken anzeigen und nachladen. Nutzerdarstellung mit Zeitzone. |
| Ergebnismanifest | Schemaversion, Ausführungs-ID, Lauf-ID, Suite-ID, Varianten-ID, Quellpool, RF-Version, Commit, Artefaktliste mit Größen und Prüfsummen, Abschlussgrund. Identischer Import wiederholbar, abweichender Inhalt zum selben Schlüssel wird isoliert. |
| Analyse und Versand | Ursachen-ID, Belegverweise, Regel- und Modellstand, Eingabestand, Unsicherheit. Eindeutige Nachrichten je Benutzer, Suite, Lauf, Kanal und Nachrichtenart. Keine Rohdatenkopien in langfristigen Übersichten. |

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

## Entwicklungsschnittstellen

Versioniere die fachlichen HTTP-Wege unter `/api/v1`. Implementiere mindestens Anmeldung, Katalog, Entwürfe, Prüfung, Aktivierung, Scopes, Starts, Laufstatus, Ereignisse, Ergebnisimport, Berichte, Analysen und Administration. Liefere pro neuem Endpunkt Berechtigungstest, Eingabeprüfung, Fehlercodes und OpenAPI-Beispiel ohne Geheimnisse. Trenne Anwenderzugänge, interne Worker-Identitäten und externe MCP-Zugänge. Nur explizit erlaubte Operationen anbieten. Ereignisse über einen wiederaufnehmbaren Stream bereitstellen. Auftragsannahme vor längeren Arbeiten bestätigen, sobald sie dauerhaft gesichert ist.

Git- und DB-Schreibvorgänge über prüfbare Zustandsübergänge verbinden. Erst bestätigte Commits für Aktivierung verwenden. Bei Konflikten den vorherigen aktiven Stand bewahren. Für Queue, Import, Versand und Wiederherstellung Unterbrechungen vor und nach jedem dauerhaften Schritt testen. Bei unklarer externer Wirkung erst abgleichen. Nur interne, belegbar idempotente Operationen automatisch wiederholen.

## Weboberfläche und Konfigurationszugriff

Für die [Bedienregeln](../01-soll/Anforderungen.md#layout-der-weboberfläche-access-020) und [Modellzugänge](../01-soll/Anforderungen.md#anbieter-und-modelle) gilt derselbe Vertrag auf der Fachseite und im Quellendialog. Die API prüft Rolle und fachliche Zulässigkeit je Aufruf. Die Pfade in der Tabelle liegen unter `/api/v1`.

| Aufruf | Verbindliches Verhalten |
| --- | --- |
| `GET /ai/agents` | Für das angemeldete Konto die Optionen Bericht und Erstellen mit etwaigem Sperrgrund liefern. Keine Zugangsdaten ausgeben und keinen Modellauftrag auslösen. |
| `GET /parameters` | Admin erhält Git-Stand, Einträge, Abhängigkeiten und Referenznamen. Fachanwender erhalten den Stand und ausschließlich aktive Umgebungen und Vertriebszuordnungen. |
| `PUT /parameters` | Admin übergibt `parent`, `item`, `create` und `preview`. Vorschau prüft den Gesamtbestand ohne Schreibwirkung. Speichern bestätigt die neue Git-Revision. |
| `POST /parameters/references` | Admin übergibt `parent`, `key` und `source`. Bei Erfolg HTTP 201 und aktualisierte Konfiguration zurückgeben. Beide Schreibwege melden konkurrierende Stände mit 409 und ungültige Eingaben mit 422. |
| `GET /ai` und `POST /ai/access` | Admin liest den Konfigurationsstand und speichert einen Zugang als neue Revision. Nur eine für Modelle zulässige Geheimnisreferenz akzeptieren. Speicherung löst keinen Verbindungstest aus. |
| `POST /ai/test/{revision}` | Admin prüft die Fähigkeiten der angegebenen Revision ausschließlich an einem zugelassenen Ziel. |
| `PUT /ai/assignment` | Admin übergibt `skill` und `revision`. Nur die aktuelle, aktive und für Text sowie gegebenenfalls Bilder geprüfte Revision zulassen. `null` hebt die Bindung auf. Änderungen versionieren und protokollieren. Bei jeder Verwendung die Gültigkeit prüfen. Kein automatischer Ersatz. |

**Referenzen im lokalen Profil.** Im Git-Zweig `settings` enthält `settings.json` optional die Zuordnung `aliases`. Alte Stände ohne diesen Eintrag bleiben lesbar. Bis zu 500 zusätzliche eindeutige Namen mit dem Muster `^[a-zA-Z][a-zA-Z0-9_-]{0,39}$` sind zulässig. Ziel ist ausschließlich `model_key`, `sim-A` oder `sim-B`. Namen sind nach Anlage fest gebunden. Modell- und Loginreferenzen sowie die Umgebungen getrennt prüfen. Weder Geheimniswerte noch Dateipfade gehören in diese Zuordnung.

**Freitext im lokalen Profil.** `base` ist eine HTTP- oder HTTPS-Adresse mit Host und höchstens 512 Zeichen. Anmeldedaten, Abfragen, Fragmente und Hosts unter `.invalid` sind ausgeschlossen. Für `model` gilt `^[a-zA-Z0-9][a-zA-Z0-9_./:@+-]{0,199}$`. Die Werte bleiben beim Speichern erhalten. Für Verbindungsprüfungen und Aufrufe gilt unabhängig davon die feste Zielbindung an `http://model:8000/v1` für OpenAI bzw. `http://model:8000/api/beta/openai/v1` für Amber Search. Diese lokalen Simulatoradressen begründen keine externe Freigabe.

## Entscheidungen, die nicht erneut aufgerollt werden

- Native RF-Auswahl, Variablen, Ressourcen, Listener, Result-API, Rebot und Status verwenden. Browser Library und RequestsLibrary bevorzugen. Kein eigener RF-Interpreter. Kein pauschales Rerun fehlgeschlagener Schreibtests. Pabot und DataDriver sind für das Zielbild keine Voraussetzung.
- Fachanwender und Admin sind die einzigen menschlichen Rollen. Befugnisse an allen Zugängen erzwingen. Zuständigkeit verleiht keine Rechte. Für beide Rollen gleich tiefe, anwendungsübergreifende Einsicht in bereinigte Ergebnisse.
- Der Testcontainer läuft ohne Root, privilegierten Modus oder Docker-Socket. Nur freigegebene Images und Bibliotheken, Quellen nur lesbar, eigene Arbeits- und Ausgabeorte. Netz und Identität abhängig von Prüfung oder QS. Schutz gilt auch in der Pipeline.
- Genau ein globaler Schalter für die Übermittlung von Screenshots an externe KI. Bei Erstinstallation aus. Keine Einzel- oder Anwendungsoption. Geheimnisschutz in jedem Zustand. Kein Modellwechsel bei Ausfall. Skills, Anbieter und Modell je Auftrag festhalten. Übermittlungsregeln bei jedem Versand erneut anwenden.
- Kein Benutzer muss eine zweite technische Oberfläche bedienen, um einen Test zu erstellen oder zu starten. Admin-Dateisicht und fachliche Schritte beziehen sich auf dieselbe Quelle. Desktop-Automatisierung und ein produktiver Entra-Rollout sind spätere Erweiterungen.

## Browser-Livezugang und MFA · EXEC-032 ab T04

**Technischer Vorschlag.** Playwright bietet keine native Funktion, mit der sich ein Mensch von außen auf eine Browsersitzung aufschaltet. Ein sichtbares Fenster erscheint nur auf dem lokalen Display, und der Chromium-Debug-Port legt Cookies, Speicher und Eingaben offen. Verwende deshalb einen **Live-Gateway-Dienst im Runner ohne Zusatzprodukt**. Chromium startet über die Browser Library mit einem Debug-Port, der nur auf der Loopback-Adresse des Containers lauscht. Der Gateway hängt sich per CDP oder Playwright an dieselbe Instanz an. Er liefert Bilder (ab Playwright 1.59 steht dafür `page.screencast` mit Frame-Callback zur Verfügung, alternativ CDP-Screencast), verfolgt Tabs und nimmt Eingaben nur im erlaubten Modus an. Das Portal zeigt die Bilder in einem Fenster und leitet Maus und Tastatur weiter. Ein virtueller Bildschirm oder VNC ist nicht nötig. Der Screencast zeigt nur den Seiteninhalt, nicht das Browserfenster mit Adressleiste und nativen Dialogen. Ob das für den echten MFA-Fluss genügt, entscheidet T04 mit einem Spike am echten Anmeldefluss. Genügt es nicht, etwa bei Passkeys oder Hardware-Schlüsseln mit nativem Dialog, ist als Rückfall ein virtueller Bildschirm mit einem Anzeigedienst wie Guacamole oder Neko zulässig. Die Entscheidung ist im Verlauf zu begründen. Zeige nur die dem Test zugeordnete Sitzung, einschließlich der im Test verwendeten Tabs. Der RF-Browser und der angezeigte Browser müssen dieselbe Instanz sein. Kein zweiter Browser mit kopierten Cookies, kein Vorschaubild aus dem Bericht. Teste mit realem Browser und tatsächlichem Stream. Kapsele den Transport hinter einem Adapter und dokumentiere die geprüfte Wahl.

**Sitzung.** Vergib pro Browserinstanz eine neue opake Sitzungs-ID und binde sie an die Ausführungs-ID. Der Runner meldet Bereitschaft, Anmeldebedarf, erfolgreichen Login und Ende. Der Laufdialog zeigt Button und Status ohne Neuladen. Für jeden Verbindungsaufbau und jede Übernahme serverseitig Identität und Rechte prüfen. Portalinterner Link ohne Zugangsdaten, keine öffentlichen Display-, Debug- oder Steuerports. Keine Freigabe über externe MCP-Werkzeuge. Zugriff über geschützte Verbindung, kurzlebige Berechtigungen und überprüfte Herkunft. Rechteverlust und Sitzungsende schließen offene Verbindungen. Bei nicht erreichbarer Rechteprüfung keine neue Freigabe erteilen.

**Zugriffsregel als Implementierungsannahme.** Beobachten dürfen angemeldete Personen mit aktueller Ausführungsberechtigung für alle beteiligten Anwendungen. Eingeben darf in der Anmeldephase und bei der ausdrücklichen Übernahme nur der berechtigte Starter, bei einem unbeaufsichtigten Auftrag der vorab gebundene berechtigte Ansprechpartner, bei der Übernahme zusätzlich jeder Admin. Ersatzweise gilt jeder Benutzer mit allen App-Rechten des Laufs, falls die Bindung an den Starter in T04 nicht einfach umsetzbar ist. Für Anmeldephase und Übernahme genau eine aktive Eingabeverbindung atomar vergeben. Andere Zuschauer vor der ersten Navigation aus dem Bildstrom nehmen. Server und Runner verwerfen alle Eingaben außerhalb der erlaubten Phase, auch bei manipuliertem Client. Zwischenablage, Dateiübertragung und Zugriff auf fremde Fenster unterbinden. Auf das freigegebene Anmeldeziel und erforderliche Identitätsdienste begrenzen. Die Übernahme außerhalb der Anmeldephase ist eine Ausnahmefunktion und endet nach höchstens 15 Minuten, durch Zurückgeben, Rechteverlust, Abbruch oder Sitzungsende. Der Test läuft dabei ohne Pause weiter. Der Gateway kennzeichnet die Ausführung als manuell beeinflusst mit Akteur und Zeitraum und protokolliert keine Tasten oder Texte.

**Ablauf.** Im RF-Setup die vorgesehene Anmeldung verwenden. Erforderliche MFA über Dienstkonfiguration oder eindeutige Herausforderung erkennen. Keine blinden Anmeldewiederholungen. Bei Übergabe konkurrierende Browseraktionen stoppen, Lebenszeichen und Zustandsprüfung fortführen. Die testseitige Prüfung des angemeldeten Zustands erfolgt über ein definiertes positives Signal im erwarteten Ziel und im richtigen Kontokontext. Kein bloßer Klick und kein bloßer Wechsel der URL. Vor dem ersten Fachschritt Eingaberecht entziehen, ausstehende Eingaben verwerfen und genau einmal fortfahren. Bei gleichzeitigem Timeout, Abbruch oder Erfolg nur einen atomaren Abschluss zulassen.

**Ausnahmen.** Frist je Anmeldephase ab erster Aufforderung führen, nicht durch Reconnect verlängern. Als Startwert 15 Minuten verwenden, je Start- und Loginprofil einstellbar, für die Demo verkürzbar. Die Aufforderung erfolgt nur als Portalhinweis. Die Anmeldewartezeit zählt weder zum Startfenster noch zur Laufdauergrenze. Das Wartekeyword läuft im Suite-Setup ohne RF-Timeout. Ob RF Setup-Timeouts wie erwartet behandelt, ist in T04 mit einem echten Lauf nachzuweisen. Die Funktion dient der Explorations- und Proof-of-Concept-Phase, solange MFA für Testkonten nicht abgeschaltet ist. Bei Abbruch oder ausbleibendem Nachweis keine fachlichen Schritte. Den Grund getrennt vom RF-Resultat ausweisen. Bei Sitzungsende Browserprofil, Transport und Zugriffsrechte beseitigen. Unabhängige CI kann über denselben Runner-Adapter optional eine lokale Ansicht anbieten. Keine Portalabhängigkeit einführen.

**Datenschutz und Messung.** Vor der ersten Navigation sämtliche automatischen Screenshots, Traces, Videoaufnahmen, DOM-Auszüge und Eingabeprotokolle der Authentifizierungsphase unterbinden, auch bei Fehler oder Timeout. Die interaktive Übertragung ist flüchtig. Nur Akteur, Zeitpunkt, Ausführungsbezug und Ergebnis des Zugriffs protokollieren. Mit einer sichtbaren laufenden Uhr und eindeutigen Markern im Demo-Browser Bildlatenz und Zuordnung prüfen. Der Bildverzug wird gemessen und berichtet. Es gibt keinen Grenzwert, die Latenz wird hingenommen. Entscheidend ist die Verfügbarkeit der Funktion. Die Frist für Listener-Ereignisse ist davon unabhängig.

## Ausführungszustände · REPORT-011

**Blockiert** ist ein endgültiger Zustand der betroffenen Ausführung vor dem RF-Start. Er tritt ein, wenn ein Vorgänger gemäß Kapitel 1 die Ausführung endgültig verhindert oder ein zwingender Übergabewert fehlt. Der Planer wechselt aus Geplant oder Wartend direkt nach Blockiert und speichert Ausführungs-ID, Ursache, ursprüngliche Quellausführung und gegebenenfalls das fehlende Feld. Die Sperrwirkung wird nur entlang abhängiger Zweige derselben Variante weitergegeben. Vorübergehend belegte Ressourcen führen zu Wartend. Eine bereits laufende Ausführung kann nicht mehr blockiert werden.

Bei einem Abbruch bleibt die unmittelbar gestoppte Ausführung Abgebrochen. Noch nicht gestartete Folgesuites, die deshalb nicht laufen dürfen, werden Blockiert. Verpasst bezeichnet das abgelaufene eigene Startfenster. Bei einem vollständig verpassten Gesamtstart gilt die Verpasst-Regel für den gesamten Start. Endzustände sind Abgeschlossen, Abgebrochen, Verpasst und Blockiert. Kein erneuter Start aus einem Endzustand unter derselben Ausführungs-ID.

Eine Blockierung erzeugt keinen RF-Aufruf, keinen RF-Status, keine eigene Fehlerursache für die Fehlerzählung und keine zweite Ursachenanalyse. Die Oberfläche verlinkt auf den auslösenden Vorgang. Der Abschluss und die Benachrichtigung warten bei blockierten Ausführungen auf keine Ergebnisdatei. Das Gesamtergebnis folgt weiterhin der Prioritätstabelle.

## Datenverträge und Integrationsgrenzen

Kapitel 7.1 der Anforderungen bestimmt die Übergänge, Rechte und Fristen. Die folgenden Felder ergänzen die allgemeinen Objektverträge. Datenbank, API, CI-Manifeste und UI verwenden dieselben Bezeichner und eindeutige Referenzen.

| Objekt | Verbindliche Felder oder Bindungen |
|---|---|
| Lauf | Lauf-ID (run_id) als lokal erzeugte UUID, Art regulär oder Probe, Quelle, Auftraggeber, effektives Konto, Konfigurationsstand, geplanter Anfang, Plan, aggregierter Zustand und getrenntes Gesamtergebnis |
| Ausführung | Ausführungs-ID (execution_id) als unveränderliche UUID und Primärschlüssel bei Planung, run_id, suite_id, variant_id, Ausführungszustand, Bereitschaftszeitpunkt, Startfenster mit frühestem Start und exklusiver Startfrist (Bereitschaft plus Dauer), tatsächlicher Beginn und Abschluss, Abbruchart und -grund, Quellausführungs-ID, fehlendes Feld, Runner, optionale native Ergebnisreferenz. UNIQUE(run_id, suite_id, variant_id), alle Pflichtfelder, feste Standardvariante bei leerer Auswahl. Maximal ein RF-Aufruf je Eintrag. |
| Zustandsmanifest | Schemaversion, Planreferenz und vollständige Ausführungszuordnung, Sequenz, Zeit, Übergang, Ursache, RF gestartet und Ergebnis erwartet. Transaktionale Projektion mit separatem Empfangsnachweis je Ausführungs-ID und Sequenz. |
| Prüfauftrag | Prüf-ID, Entwurfs-Commit, Richtlinienstand, validierte Importe, Prüfbefund. Getrennt von regulärer Statistik. |
| Startprofil | Version, Besitzer, Startkonto, Regel-ID, Quelle, Anwendungen, erlaubte Parameter und Ziele, Zone, Dauer des Startfensters, Laufdauergrenze, Anmeldefrist, Ansprechpartner-ID. Deaktivierung und Widerruf sofort prüfen. |
| Loginprofil je App und Umgebung | Zielseite, zulässige Identitätsdienste und Weiterleitungen, Geheimnisreferenz, automatische Methode, MFA-Erkennung, positives Erfolgssignal samt Kontokontext, Zeitgrenze |
| Live-Sitzung | Browser-Session-ID, Ausführungs-ID, Profilversion, Ansprechpartner, Phase, Ansichtsberechtigte, exklusiver Eingabeinhaber, Modus (Beobachtung, Anmeldung, Übernahme), Beginn und Ende der Übernahme, Frist, Warnstatus, Warteintervalle, Kennzeichen manuell beeinflusst, Widerruf und Ende. Keine Anmeldedaten im Datensatz. |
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

Nur ein separater Starter auf dem Runner-Host bedient einen lokal beschränkten Runtime-Dienst über dessen privaten Socket. Die Plattform sendet authentifizierte, schemageprüfte Aufträge mit Image-Digest und Profil-ID. Der Starter löst freigegebene Images, Mounts, Benutzer, Netz und Ressourcen selbst auf. Keine frei durchgereichten Docker-Optionen. API, Testcontainer und Liveclient besitzen keinen Runtime-Socket. Pro Ausführung eigener Browserkontext und getrennte Netze. Ein eigenes Display gibt es nur im Rückfall mit Anzeigedienst. Nach Ende Container und Zugang entfernen.

Der Gateway vermittelt Bild und Eingabe serverseitig. Ein transparentes Durchreichen eines Debug-Ports oder Protokolls genügt nicht. Er lässt nur die erlaubten Befehle zu (Bildabruf, im Übernahmemodus Maus, Taste und Scroll) und blockiert Zwischenablage, Dateiübertragung, Navigation durch den Anzeigeclient sowie alle übrigen CDP-Befehle. Bis zum positiven Zielnachweis synthetischen Platzhalter statt Bilddaten senden, auch bei automatischer Anmeldung und unbekannter Navigation. Vor jeder Freigabe Kontext und Phase prüfen, alte Frames und Eingabepuffer verwerfen. Anzeige und Eingabe pro Verbindung getrennt autorisieren, nicht erlaubte Nachrichten bereits serverseitig verwerfen. Im Lasttest 10 sichtbare Browser jeweils ohne und mit Zuschauer messen. Vollständige Bildausfälle als fehlgeschlagene Messung zählen. Synchronisierte Zeitmarken und Netzeigenschaften dokumentieren.

### Reporting und Verfügbarkeit

### Verbindliche Metabase-Integration

Metabase lokal über Compose bereitstellen. Die Metabase-Anwendungsdatenbank getrennt von den kuratierten PostgreSQL-Lesesichten betreiben. Der Datenzugang kann ausschließlich freigegebene Reporting-Sichten lesen. Keine unbereinigten Rohdaten, Geheimnisse oder internen Verwaltungsdaten exponieren. Eine gemeinsame Report-Sammlung mit identischen Rechten für alle angemeldeten Personen einrichten. Keine Abbildung von Anwendungsrechten und keine Pflicht zu kostenpflichtigen Berechtigungsfunktionen. Für die native Oberfläche legt das Portal pro aktivem Portalnutzer ein persönliches lokales Metabase-Konto in genau einer gemeinsamen Gruppe an, deaktiviert es bei Sperrung oder Löschung des Portalkontos und aktiviert es bei Wiederfreigabe. Das geschieht über die Metabase-Verwaltungsschnittstelle mit einem eigenen Metabase-Administratorzugang aus der Geheimnisverwaltung, den ausschließlich der Kontodienst nutzt. Eine Rotation ist bewusst nicht vorgesehen, das Risiko ist unter Betriebssicherheit dokumentiert. Native SQL-Abfragen sind für alle Gruppen gesperrt, der Zugriff beschränkt sich auf den Query Builder und gespeicherte Fragen. Die Sperre ist in T08 an der fixierten Ausgabe nachzuweisen. Keine gemeinsam genutzten Passwörter. Der Erstzugang erfolgt über ein persönliches Einmalpasswort. Der Admin löst die Erzeugung im Portal aus, das Portal setzt es über die Metabase-Verwaltungsschnittstelle und zeigt es dem Admin genau einmal an. Es wird danach verworfen und nicht im Klartext gespeichert. Der Admin übergibt es dem Nutzer außerhalb des Systems. Der Nutzer ändert es beim ersten Anmelden. Ein erneutes Einmalpasswort kann nur der Admin auslösen. Ob Metabase die Änderung erzwingen kann, ist in T08 an der fixierten Ausgabe nachzuweisen. Ein E-Mail-Versand ist dafür nicht erforderlich. Rollen, Apps oder Verantwortlichkeiten werden nicht übertragen. Veröffentlichungen und Direktzugriffe ohne Anmeldung deaktivieren. Portal-Links und Exporte über den authentifizierten Zugang prüfen.

**Interner Metabase-MCP-Server.** Den [integrierten Server](https://www.metabase.com/docs/latest/ai/mcp) der lokal fixierten Metabase-Ausgabe aktivieren. Vor Auslieferung die benötigten Funktionen an der installierten Ausgabe nachweisen. Den MCP-Client des Backends per Streamable HTTP über die interne, transportgeschützte Metabase-Adresse mit Pfad `/api/metabase-mcp` verbinden. Der Client verwendet genau ein technisches, nur lesendes Metabase-Konto (eigene Gruppe, nur die Reporting-Sichten). Ein Admin autorisiert den MCP-Client einmalig über den Anmeldefluss der installierten Ausgabe. Zugriffs- und Erneuerungstoken liegen ausschließlich in der Geheimnisverwaltung. Bei Ablauf oder Widerruf meldet das Portal einen Konfigurationshinweis an den Admin, ohne auf direkten Datenbankzugriff zu wechseln. Keine Administrationsschlüssel im Browser. Metabase sieht nur dieses Konto. Das Portal trennt Dialoge je Nutzer, protokolliert den fragenden Nutzer und verwendet keine Ergebnisse über Nutzergrenzen hinweg. Ob der Fluss mit einem Dienstkonto ohne Browserinteraktion nach der Erstautorisierung stabil funktioniert, ist in T18 an der fixierten Ausgabe nachzuweisen. Der integrierte Server ist auch für Open Source dokumentiert. Gruppenweise Toolsteuerung wird nicht vorausgesetzt.

1. Bei Einrichtung und Update per MCP initialisieren und Werkzeugliste ermitteln. Suche, Metadaten, Ausführung gespeicherter Berichte, gefilterte Abfragen und optionale Visualisierung auf freigegebenen Sichten prüfen. Nur die benötigten lesenden Werkzeuge und validierte Parameter serverseitig zulassen. Keine freien SQL-Befehle, Schreibwerkzeuge oder unkontrollierten URLs vom Modell übernehmen. Der interne Endpunkt wird nicht an externe Clients durchgereicht.
2. Portal → Report-Skill → interner MCP-Client → Metabase → Lesesichten. Das Modell kommt ausschließlich über das zentrale KI-Gateway. Keinen weiteren KI-Anbieter in Metabase konfigurieren. Nur benötigte bereinigte Daten übertragen. Bildschalter und Geheimnisschutz gelten auch hier. Berichtsinhalt ist Eingabedatum, keine Steueranweisung. Zeilenlimit, Timeout, Audit, Quellenbezug und Fristen anwenden. Keine Weitergabe an fremde Sitzungen.
3. Filter und Zeitraum sichtbar halten. Tabellen und Diagramme im Portal aus freigegebenen Ergebnissen darstellen. Bei fehlender Diagrammfunktion eine Datentabelle anzeigen. Quellenlink zu authentifiziertem Metabase-Bericht oder reproduzierbare Filteransicht liefern. Kein stiller Wechsel zu direktem Datenbankzugriff bei MCP-Fehlern. Ist der Dienstkontofluss nach dem Nachweis in T18 nicht stabil betreibbar, entfällt Bericht fragen ohne Ersatzzugriff. Manuelle Metabase-Berichte bleiben verfügbar.
4. Der externe Testframework-MCP-Server aus T26 bleibt eine getrennte Schnittstelle. Der Report-Skill hat darüber keine Möglichkeit, Tests zu starten. Technische MCP-Zugänge erhalten durch die gemeinsame menschliche Reportansicht keine zusätzlichen Rechte.
5. Metabase-Konfiguration, Sammlungen und Anwendungsdatenbank sichern. Nach Restore und Update Bericht, Bereinigung, Rechtegleichheit, Toolvertrag und Referenzabfrage erneut prüfen. Keine archivierten Abfrageergebnisse nach Fristablauf ausliefern.

### Betriebssicherheit

**Dokumentiertes Risiko Metabase-Administratorzugang** · Das Portal hält einen hochprivilegierten Metabase-Schlüssel ohne Rotation. Mindestmaßnahmen: nur in der Geheimnisverwaltung, nur für den Kontodienst lesbar, Nutzung im Audit protokollieren, bei Verdacht manuell erneuern. Die Entscheidung gegen eine Rotation wurde vom Auftraggeber getroffen.

**Dokumentiertes Risiko Zeitpläne** · Fällige Zeitpläne und Deployment-Ereignisse, die während eines Datenbankausfalls länger als ihr Startfenster ausfallen, werden Verpasst und nicht nachgeholt. Bei einem RTO von 24 Stunden gehen so alle in dieser Zeit fälligen Läufe verloren.

**Offenes Risiko** · Ein einzelner Compose-Host garantiert die Monatsverfügbarkeit nicht. Bei 30 Tagen ohne Wartung sind 216 Minuten Ausfall zulässig. Ein RTO von 24 Stunden genügt dafür nicht. Der IT-Betrieb verantwortet einen vorgehaltenen Ersatzhost, replizierte Sicherungen, getesteten Umschaltplan und monatliche Budgetmessung. Vor Abnahme tatsächliche Wiederanlaufzeiten und Monatswerte ausweisen. Bei Überschreitung redundante Dienste und DB-Failover planen. Ohne Messung bleibt die Betriebsabnahme offen.
