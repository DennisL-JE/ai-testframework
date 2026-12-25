# Betriebsvertrag für die Implementierung

## Befehle ab T01

Implementiere ein plattformunabhängiges Python-Einstiegsskript `tools/dev.py` mit Hilfe, aussagekräftigem Exitcode und geprüften Unterbefehlen. Befehle aus dem Projektstamm ausführen. Bis eine Funktion implementiert ist, muss ihr Aufruf erkennbar „noch nicht verfügbar“ melden. Keine vorgetäuschten Erfolge.

| Befehl | Erwartung |
|---|---|
| python3 tools/dev.py doctor | Voraussetzungen, Speicher, Ports, Docker Compose, lokale Toolversionen und benötigte Images prüfen. Konkrete Abhilfe anzeigen. |
| python3 tools/dev.py setup | Wiederholbar installieren, lokale Geheimnisreferenzen generieren, isolierten Demo-Bestand vorbereiten, Migrationen sicher ausführen. Kein Überschreiben bestehender Daten. |
| python3 tools/dev.py demo M01 | Die ausgewählte Demo starten, benötigte Dienste hochfahren, auf Bereitschaft warten und Testdaten in einem eigenen Namensraum bereitstellen. URL, Loghinweis und Zugangsmethode ausgeben. Kein automatischer Stopp nach dem Start. |
| python3 tools/dev.py check T01 | Zugehörige Unit-, Vertrags- und Integrationsprüfungen samt relevanten Vorgängerprüfungen starten. Ergebnis je Test maschinenlesbar ausgeben. |
| python3 tools/dev.py verify M01 | Den Meilenstein und frühere Demos in separaten Testprojekten automatisch durchspielen, Browser eingeschlossen. Die interaktive Demo bleibt erhalten. |
| python3 tools/dev.py verify all | Alle bis zum aktuellen Stand implementierten Meilensteine mit Liste der fehlenden ausführen. Zum Abschluss müssen alle acht enthalten sein. |
| python3 tools/dev.py stop M01 | Ausschließlich das benannte Demo-Projekt anhalten. Volumes und Belege erhalten. |

M01 und T01 sind Beispiele. Unterstütze die weiteren Kennungen beim Ausbau. Standard-URL ist http://127.0.0.1:8080 für eine laufende Demo. Bei belegtem Port einen freien lokalen Port anzeigen. Keine ungefragte Veröffentlichung im Netzwerk. Pro Vorführung ein eigenes Compose-Projekt. Die aktiven Demo-Profile dürfen niemals auf reale Ziele, Geheimnisse oder Kundenbestände zurückfallen. Anwendungs- und Testdaten der menschlichen Vorführung von automatischen Tests trennen.

## Entwicklungsumgebung ohne Installation auf dem Rechner

Auf dem Entwicklungsrechner werden keine Pakete installiert. Voraussetzung sind Docker mit Compose, Git und Python ab 3.9. `tools/dev.py` nutzt nur die Standardbibliothek und läuft mit dem vorhandenen Python. Sämtliche Werkzeuge (Python 3.12 mit uv, Node mit pnpm, Linter, Typprüfer, Testläufer, Browser für Oberflächentests) laufen in Werkzeug-Containern mit festgelegten Image-Versionen. Der Projektordner wird eingebunden, Zwischenspeicher (uv, pnpm, Browser) liegen in benannten Volumes. `python3 tools/dev.py doctor` prüft Docker, Compose, Git, Host-Python, Speicher, Ports und die Werkzeug-Images und zeigt konkrete Abhilfe. Alle Images entstehen für arm64 und amd64. Die Prüfung der Container-Isolation wird zusätzlich auf einem Linux-Host wiederholt, weil Docker Desktop abweicht.

## Durchgängige Beispieldaten

- Testkonten Admin, Fachanwender mit SAP und Fachanwender mit SAP und Salesforce. Lokal erzeugte Anmeldedaten über den lokalen Geheimnisspeicher zugänglich machen. Keine Passwörter im Repository oder im Prüfprotokoll.
- QS-A und QS-B sind getrennte Simulatoren. Zwei Varianten mit Buchungskreis 1000 und den Vertriebsbereichen 1100/01/00 sowie 2000/02/00. Weitere ungültige Kombinationen nur für Negativtests. Unterschiedliche Kunden und Produkte, ein exklusiver Datensatz.
- Ab M01 einfache native Suite „Auftrag prüfen“ gegen lokale Beispieldaten. Ab M03 Scope mit A „Auftragsnummer lesen“, B „Auftrag prüfen“ und unabhängigem C „Stammdaten prüfen“. Ab M04 zusätzliche schreibende Variante mit simuliertem Auftrag, verzögerter Bestätigung und Gegenbuchung. Keine echten SAP- oder Salesforce-Daten.
- Steuerbare Uhr und Fehler nur über lokale Testwerkzeuge. Kein Testschalter im produktiven API-Pfad. Biete im Demo-Startbildschirm eindeutig benannte Szenarien passend zu den Meilensteinen an. Mögliche Fachaktionen im Simulator deutlich kennzeichnen.
- Ab M06 lokaler Modellserver mit reproduzierbaren Antworten, Fehlern und prüfbarem, geheimnisfreiem Anfragenachweis. Ab M07 lokale Quellen und Jira. Reale Adapter getrennt konfigurierbar machen. Niemals einen Simulator stillschweigend für eine echte Verbindung einsetzen.

## Fertigstellung pro Teilziel

1. Stelle erforderliche API, Oberfläche, Datenmigration, Fehlerbehandlung und Betriebsdokumentation zusammen fertig. Verwende nur erläuterte Zwischenverträge. Spätere Integrationen erhalten eigene Wiederholungsprüfungen. Kein Endpunkt darf Erfolg ohne implementierte Wirkung liefern.
2. Prüfe mindestens positiven Ablauf, Rechtefehler, fehlerhafte Eingaben und bei zustandsändernden Aktionen Wiederholung oder Unterbrechung. Laufzeit-, Berechtigungs-, Datenschutz- und Löschregeln gelten auch für neue Speicher und Kanäle. Prüfe alle fachlichen Entscheidungstabellen einschließlich Grenzwerte.
3. Führe Format-, Typ-, Lint-, Migrations-, Paket- und relevante Browserprüfungen aus. Verwende reale RF-Prozesse, PostgreSQL, Git und Container für Integrationsnachweise. Attrappen sind für externe Dienste und gezielt ausgelöste Fehler zulässig. Keine echte Freigabe mit Testidentitäten erteilen.
4. Übernimm die Kriteriums-ID in Testnamen oder Testmetadaten und das Register. Prüfe bei späteren Änderungen alle betroffenen Vorgänger erneut. Zeichne einen fehlenden realen Nachweis zusätzlich auf, auch wenn der Simulator bestanden hat.
5. Lege bereinigte Belege unter einem projektbezogenen Nachweispfad ab. Halte lange Last- und Betriebsprüfungen getrennt. Belege nur Ausgeführtes. Liefere ausführbare Kampagnen und vermerke, ob Messdauer, Infrastruktur, Genehmigung oder Zielzugang fehlt. Prüfe vor Produktionsfreigabe alle offenen Punkte ausdrücklich.

Bei Änderungen an der Weboberfläche die betroffenen Fälle der [Browserprüfung](../03-teilziele/T32.md#gemeinsame-browserprüfung) für beide Rollen ausführen. Leere Ergebnisse, laufende Anfragen, Fehler und fehlende Rechte prüfen. Bei Änderungen am Layout die Breiten 320, 390, 768 und 1440 Pixel abdecken. Automatische Ergebnisse und menschliche Sichtprüfung getrennt ausweisen.

## Wiederholungs- und Ausfallprobe

Bewahre zu jeder importierten Ausführung die Zuordnung vom Plan bis zum Endergebnis im bereinigten Testbeleg auf. Ab M01 getrennte Zähler für RF-Aufrufe, Keyword-Retries, Übertragungsversuche und gespeicherte Ergebnisse prüfen. Ab M03 zusätzlich CI ohne Portal, zwei Varianten und blockierte Einträge prüfen. Ab M04 den Empfänger nach Speicherung vor der Antwort unterbrechen und dann erneut zustellen. Prüfe identische und abweichende Pakete sowie zwei gleichzeitige Zustellungen. Nach Anschluss von Analyse, Versand, Fristen und Restore diese Probe jeweils wiederholen. In M08 ausstehende Bestätigung nach Rücksicherung und Schutz vor Wiederherstellung gelöschter Belege nachweisen.

## Prüfstufen

| Stufe | Aussage |
|---|---|
| Lokal | Programmcode, reale lokale Infrastruktur und gekennzeichnete Zielsimulatoren funktionieren im nachgewiesenen Umfang. |
| Sichtprüfung | Ein Mensch hat den angegebenen Stand anhand der Vorführung bewertet. Optional für die weitere Implementierung. |
| QS | Autorisierter Nachweis für echte Zielsysteme, tatsächliche Benutzerrechte, Identitätsübergabe und reale Konnektoren. |
| Betrieb | Reale Kapazität, Monatsverfügbarkeit, Sicherungsserie, Wiederherstellungsübung, Update und Rückkehr dokumentiert. |

Kein Kalenderintervall darf durch eine simulierte Uhr als real belegt werden. Eine fehlende QS- oder Betriebsprüfung verhindert die jeweilige Freigabe, nicht die Entwicklung unabhängiger Funktionen.

## M01 · Lokale MFA-Probe

Ab T04 zwei Demo-Anmeldungen anbieten. Ohne MFA läuft der Test automatisch. Im Szenario „MFA erforderlich“ zeigt ein getrennter lokaler Testdienst die ausstehende synthetische Bestätigung. Der Mensch öffnet „Jetzt anmelden“ und bestätigt im Simulator. Die automatisierte Prüfung verwendet ausschließlich dessen isolierte Testschnittstelle. Baue einen weiteren Fall ohne erfolgreiche Bestätigung und einen abgewiesenen Fremdzugriff ein. Der sichtbare Wechsel von der Anmeldeseite zum fachlichen Test muss in derselben Browserinstanz nachweisbar sein. Keine realen MFA-Codes oder Zugangsdaten für die Demo verwenden.

## Metabase und Entwicklungsumgebung

Das Planwerkzeug benötigt Python ab 3.9 mit Standardbibliothek. Compose enthält verpflichtend Metabase und dessen persistente Anwendungsdatenbank. Die Reporting-Datenbankverbindung verwendet ausschließlich bereinigte Sichten. Vorführungen ab M02 liefern denselben Beispielreport für alle angemeldeten Konten. Ab M05 den internen Metabase-MCP-Endpunkt über einen authentifizierten Funktionsaufruf prüfen. Ab M07 eine Frage und eine Folgefrage mit zwei Portalrollen gegen die gleichen Referenzdaten testen. Für die automatisierte Prüfung echte lokale Metabase-Daten mit simuliertem Modell kombinieren. Die Berichtsabfrage darf keine externe Aktion auslösen.
