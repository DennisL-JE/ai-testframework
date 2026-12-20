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
| Ausführung | Eindeutig durch Lauf, Suite, Variante und Versuch. Neue Ausführungsversuche gesondert speichern. Keyword-Retries mit eigener Sequenz kennzeichnen. Vollständiger Neustart erhält neue Lauf-ID. |
| Übergabe | Ausführung der Quelle, Feld, Regel, geschützter Wert und Empfänger. Nur innerhalb derselben Variante und desselben Laufs. Eingaben einmalig explizit injizieren. |
| Reservierung | Umgebung, Datensatz, Laufbesitzer, aktuell schreibende Ausführung, offene Wiederherstellung und Freigabegrund. Atomare Vergabe aller Schlüssel. Ein abgelaufenes Lebenszeichen beweist keine freie Ressource. |
| Schreibabsicht | Vor Versand unabhängig von der Lauf-ID auffindbarer Geschäftsschlüssel, Ziel, Aktion, Prüfquelle, Wirkung und Nachweis. Unklarheit stoppt Schreiben. Keine automatische neue Buchung nach technischem Timeout. |
| Verlauf | Ausführung, monotone Sequenz, Ereignistyp, Zeitpunkt in UTC, Schritt, bereinigte Daten. Doppelte Ereignisse ignorieren, Lücken anzeigen und nachladen. Nutzerdarstellung mit Zeitzone. |
| Ergebnismanifest | Schemaversion, Ausführungsschlüssel, Pool, RF-Version, Commit, Artefaktliste mit Größen und Prüfsummen, Abschlussgrund. Identischer Import wiederholbar, abweichender Inhalt zum selben Schlüssel wird isoliert. |
| Analyse und Versand | Ursachen-ID, Belegverweise, Regel- und Modellstand, Eingabestand, Unsicherheit. Eindeutige Nachrichten je Benutzer, Suite, Lauf, Kanal und Nachrichtenart. Keine Rohdatenkopien in langfristigen Übersichten. |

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

**Sitzung.** Vergib pro Browserinstanz eine neue opake Sitzungs-ID und binde sie an Ausführung und Versuch. Der Runner meldet Bereitschaft, Anmeldebedarf, erfolgreichen Login und Ende. Der Laufdialog zeigt Button und Status ohne Neuladen. Für jeden Verbindungsaufbau und jede Übernahme serverseitig Identität und Rechte prüfen. Portalinterner Link ohne Zugangsdaten, keine öffentlichen Display-, Debug- oder Steuerports. Keine Freigabe über externe MCP-Werkzeuge. Zugriff über geschützte Verbindung, kurzlebige Berechtigungen und überprüfte Herkunft. Rechteverlust und Sitzungsende schließen offene Verbindungen. Bei nicht erreichbarer Rechteprüfung keine neue Freigabe erteilen.

**Zugriffsregel als Implementierungsannahme.** Beobachten dürfen angemeldete Personen mit aktueller Ausführungsberechtigung für alle beteiligten Anwendungen. Eingeben darf nur der berechtigte Starter oder bei einem unbeaufsichtigten Auftrag der vorab gebundene berechtigte Ansprechpartner. Für die Anmeldephase genau eine aktive Eingabeverbindung atomar vergeben. Andere Zuschauer vor Anzeige der Anmeldemaske aus dem Bildstrom nehmen. Server und Runner verwerfen alle Eingaben außerhalb der erlaubten Phase, auch bei manipuliertem Client. Zwischenablage, Dateiübertragung und Zugriff auf fremde Fenster unterbinden. Auf das freigegebene Anmeldeziel und erforderliche Identitätsdienste begrenzen. Keine Fernbedienung des übrigen Tests.

**Ablauf.** Im RF-Setup die vorgesehene Anmeldung verwenden. Erforderliche MFA über Dienstkonfiguration oder eindeutige Herausforderung erkennen. Keine blinden Anmeldewiederholungen. Bei Übergabe konkurrierende Browseraktionen stoppen, Lebenszeichen und Zustandsprüfung fortführen. Die testseitige Prüfung des angemeldeten Zustands erfolgt über ein definiertes positives Signal im erwarteten Ziel und im richtigen Kontokontext. Kein bloßer Klick und kein bloßer Wechsel der URL. Vor dem ersten Fachschritt Eingaberecht entziehen, ausstehende Eingaben verwerfen und genau einmal fortfahren. Bei gleichzeitigem Timeout, Abbruch oder Erfolg nur einen atomaren Abschluss zulassen.

**Ausnahmen.** Frist je Anmeldephase ab erster Aufforderung führen, nicht durch Reconnect verlängern. Als lokalen Startwert fünf Minuten verwenden, für die Demo verkürzbar. Übergeordnete Laufgrenzen respektieren. Bei Abbruch oder ausbleibendem Nachweis keine fachlichen Schritte. Den Grund getrennt vom RF-Resultat ausweisen. Bei Sitzungsende Browserprofil, Transport und Zugriffsrechte beseitigen. Unabhängige CI kann über denselben Runner-Adapter optional eine lokale Ansicht anbieten. Keine Portalabhängigkeit einführen.

**Datenschutz und Messung.** Vor Anzeige der Anmeldung sämtliche automatischen Screenshots, Traces, Videoaufnahmen, DOM-Auszüge und Eingabeprotokolle der Authentifizierungsphase unterbinden, auch bei Fehler oder Timeout. Die interaktive Übertragung ist flüchtig. Nur Akteur, Zeitpunkt, Ausführungsbezug und Ergebnis des Zugriffs protokollieren. Mit einer sichtbaren laufenden Uhr und eindeutigen Markern im Demo-Browser Bildlatenz und Zuordnung prüfen. Ein lokales Entwicklungsziel von höchstens einer Sekunde Bildverzug im 95. Perzentil separat berichten. Es ist kein zusätzlich vereinbarter Betriebsgrenzwert. Die Frist für Listener-Ereignisse ist davon unabhängig.
