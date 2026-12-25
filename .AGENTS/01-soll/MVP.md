# MVP-Definition

Der MVP ist die erste produktiv nutzbare Ausbaustufe. Die Anforderungen bleiben für das Gesamtziel verbindlich. Dieses Dokument legt fest, was im MVP enthalten ist, was bewusst später folgt und welche Grundlagen von Anfang an gebaut werden, damit spätere Stufen ohne Umbau möglich sind. Erste Anwender sind Mitarbeiter der IT.

## Verbindliche Merkmale

| Merkmal | Festlegung |
|---|---|
| KI-Funktionen | Alle fachlichen KI-Funktionen, siehe Abschnitt „KI im MVP“ |
| Ausführung | Ausschließlich seriell. Reguläre Läufe: eine Warteschlange, ein Runner, ein Robot-Prozess zur Zeit. Proben und Dry-Run laufen getrennt davon in einer eigenen Warteschlange mit ebenfalls einem Prozess zur Zeit. KI-Hintergrundjobs laufen daneben |
| Auswertung | Dashboards und Reports mit Metabase, kuratierte Sichten, vier Dashboards |
| Anmeldung | Lokale Benutzer mit zwei Rollen. Entra ID ist nur als Adapterschnittstelle vorbereitet |
| Weboberfläche | [Grundlayout und Bedienregeln](Anforderungen.md#layout-der-weboberfläche-access-020) ab T02. Gemeinsame Kopfleiste mit Suche, Agenten und Profil. Fünf einzeln klappbare Menügruppen für Admins, nur der Arbeitsbereich für Fachanwender. Zentrale Definitionen und direkter Quellenzugriff am Feld |
| Browser-Sitzung | Live-Ansicht, Steuerung übernehmen und MFA-Übergabe |
| Zielsysteme | Echte QS-Anwendungen SAP Fiori und Salesforce, lesend und schreibend, eine Umgebung. Anmeldung über M365 mit MFA per Authenticator-App (Zahlenabgleich oder Code) |
| Anmeldung in QS | Jeder Lauf verlangt eine neue manuelle MFA-Bestätigung. Es werden keine Browsersitzungen für Folgeläufe gespeichert. YubiKey und andere Hardware-Schlüssel sind mit der Fernsteuerung nicht nutzbar. Testkonten müssen Authenticator-App oder Code erlauben |
| Betrieb | Server im Firmennetz mit Zugriff auf die QS-Systeme |

## Grundlagen, die von Anfang an gebaut werden
Diese Bausteine sind jetzt günstig und später teuer. Sie gelten unabhängig vom Umfang.

- Ausführungs-ID, Laufplan und Variantenmodell mit vier Kennungen als Text, auch bei einer Variante je Start und serieller Abarbeitung
- Zustandsmaschine mit allen sieben Zuständen, UTC-Zeiten und Zeitzone
- Startauftrag mit Kanal und Idempotenzschlüssel
- Zentrale Rechteprüfung, Audit-Protokoll und Geheimnisschutz einschließlich Maskierung und Secret-Typ
- Git-Bindung jeder Freigabe und jedes Laufs an einen Commit
- Datenklassen und Ablaufdatum an jedem Artefakt
- Ergebnismanifest in der Schemaversion 1
- Domänenereignisse zu jeder Zustandsänderung, damit sich Benachrichtigungen und Statistik später anhängen lassen
- Getrennter Runner-Starter mit unprivilegiertem Container
- Feld und Tabelle für Geschäftsschlüssel und erzeugte Datensätze
- OpenAPI-Verträge je Endpunkt, Migrationen und Datenbank-Rückweg
- Speicherschnittstelle für Artefakte und Adapterschnittstellen für KI-Anbieter, Lesequellen und Identität

## Umfang je Teilziel

| Teilziel | MVP |
|---|---|
| T01–T04 | Vollständig. Dazu Live-Gateway, Steuerung übernehmen und MFA-Übergabe |
| T05–T08 | Vollständig. Freigabe: Fachanwender legt vor, Admin gibt frei, Admin aktiviert direkt. Die angeforderte Fachprüfung bleibt als Datenfeld. Metabase-Konten und technisches Konto kommen in T08 |
| T09 | [Parameterverwaltung](Anforderungen.md#parameter-verwalten) mit sechs sichtbaren Bereichen, Filter, Detailansicht, Zuordnungsprüfung und Git-Speicherung. Eine Variante je Start. Auswahl von Buchungskreis und Vertriebsbereich mit Vorauswahl und Validierung. Mehrfachauswahl und Auswahlkorb später |
| T10 | Vollständig. Scopes mit Abhängigkeiten, Datenübergabe und Quellwahl, serielle Reihenfolge |
| T11 | Reduziert auf Warteschlange, einen Prozess, `--exitonfailure`, Timeout, geordneten Abbruch, Neustart mit neuen IDs und Laufdauergrenze. Parallelität und Reservierung zwischen Läufen entfallen |
| T12 | Entfällt bis auf die Ausführbarkeit jeder Suite per Robot-CLI aus Git. Zeitplan, Deployment-Auslöser und CI-Ergebnisimport folgen später |
| T13 | Positive Erfolgssignale für UI und REST sowie Wertübernahme aus der UI. Retry, Ausnahme für Fehlermeldungen und UI-Vorprüfung später |
| T14 | Schreibjournal und Pflichtbindung von Geschäftsschlüssel und Prüfquelle (EXEC-027-A03). Kein automatischer Retry. Bei unklarem Ergebnis scheitert der Schritt, vor einem Neustart wird über die Prüfquelle geprüft |
| T15 | Erfassung aller erzeugten Datensätze mit System und Kennung und Liste für den Admin zum manuellen Abhaken (EXEC-030-A02). Keine automatische Bereinigung, kein Storno, keine Gegenbuchung |
| T16 | Nur Erkennung eines verlorenen Runners mit technischem Abbruch. Kein Ergebnispuffer bei Datenbankausfall |
| T17–T19 | Vollständig bis auf die Verdichtung in Kennzahlen. Datenklassen, Ablaufdatum und tägliche Löschung gehören dazu |
| T20 | Entfällt. Ereignisse werden erfasst |
| T21–T24 | Vollständig mit einer Adapterfamilie (OpenAI-kompatibel für OpenAI und Amber Search). [Modellzugänge](Anforderungen.md#anbieter-und-modelle) mit Freitext für Endpunkt und Modellkennung, passenden Geheimnisreferenzen und Checkboxen je Skill. Anthropic folgt später |
| T25, T27, T28 | Vollständig einschließlich Jira und aller Lesequellen der Fehleranalyse |
| T26 | Entfällt |
| T29–T32 | Gesamtprüfung der Weboberfläche (ACCESS-020) in T32. Im Betrieb beschränkt auf Gesundheitsprüfung und Neustart der Dienste, automatische Migrationen, ein Sicherungsskript mit dokumentierter Wiederherstellung und die Erkennung eines verlorenen Runners |

## KI im MVP
- Erstellen aus Dokumenten per Upload (Word, PDF, Bilder) und aus Confluence lesend
- Erstellen aus Freitext und OpenAPI
- Browser-Aufzeichnung
- Statische Prüfung mit Erklärung und geführter Probelauf
- Korrekturvorschlag aus einem Befund
- Fehleranalyse mit Regeln. Lesequellen: Ergebnisse, Screenshots und REST-Antworten des Laufs, Git-Konfiguration, SAP-Protokolle, CPI-Protokolle und Salesforce-Metadaten
- Jira-Abgleich und Entwurf. Schreibaktionen nur nach ausdrücklicher Freigabe und mit berechtigtem Konto
- Semantische Suche mit lokalen Embeddings, Auswirkungsanalyse und „Bericht fragen“ über den Metabase-MCP-Server
- Nicht im MVP: externer MCP-Zugang für Fremdwerkzeuge und weitere MCP-Server oder Datenquellen für Agenten

Die Datenverarbeitung bei externen KI-Diensten ist vertraglich abgedeckt. Der Bildschalter steht bei Erstinstallation auf aus.

## Abnahmekriterien, die im MVP nicht verlangt werden
Diese Kriterien folgen in späteren Stufen. Ihre Grundlagen sind vorbereitet.

- Parallelität, Reservierung und Mehrfachvarianten: EXEC-006-A01, EXEC-006-A02, EXEC-006-A03, EXEC-020-A01, EXEC-021-A01, EXEC-024-A01, EXEC-024-A02
- Startarten und CI: EXEC-009-A02, EXEC-032-A07, EXEC-032-A10, ACCESS-004-A02, ACCESS-005-A01, ACCESS-005-A02, ACCESS-005-A03, ACCESS-005-A04, ACCESS-005-A05
- Zusatzfunktionen der Prüfarten: EXEC-010-A01, EXEC-013-A01, EXEC-026-A01, EXEC-026-A02
- Datenbereinigung: EXEC-030-A01, EXEC-031-A01
- Benachrichtigungen: REPORT-018-A01, REPORT-019-A01, REPORT-019-A02, REPORT-019-A03, REPORT-020-A01
- Verdichtung der Kennzahlen: REPORT-016-A01
- Externe Schnittstellen: ACCESS-006-A01, ACCESS-007-A01, ACCESS-007-A02, ACCESS-008-A01
- Angeforderte Fachprüfung: MANAGE-013-A01
- Ausfall, Betrieb und Last: NFR-001-A01, NFR-002-A01, NFR-002-A02, NFR-003-A01, NFR-003-A02, NFR-005-A01, NFR-005-A02, NFR-005-A03, NFR-005-A04, NFR-005-A05, NFR-005-A06, NFR-005-A07, NFR-005-A08, NFR-008-A01, NFR-011-A01, NFR-012-A01, NFR-012-A02, NFR-012-A03, NFR-014-A01, REPORT-009-A01

## Kriterien mit eingeschränktem Umfang im MVP
- EXEC-003-A01: Reihenfolge nach Abhängigkeiten, ohne parallelen Start
- EXEC-009-A01: nur der manuelle Start
- EXEC-022-A01: Validierung im Web, nicht in der CI
- EXEC-023-A01: nur serielle Abarbeitung
- EXEC-027-A01: Prüfung vor jedem Neustart, kein automatisches Wiederschreiben
- ACCESS-004-A01: Ausführbarkeit per Robot-CLI mit lokal bereitgestellten Zugängen
- ACCESS-014-A01: eine Adapterfamilie
- CREATE-014-A01: Container entfernen und Ergebnisse sichern, ohne QS-Bereinigung
- NFR-004-A01: KI-Ausfall, kein CI-Teil
- NFR-006-A01: Erkennung und Abbruch bei einem Runner
- NFR-010-A01 und NFR-013-A01: Sicherungsskript, Migration ohne Rollback
- REPORT-015-A01 und REPORT-015-A02: Fristen und tägliche Löschung ohne Verdichtung
- MANAGE-014-A02: Freigabe nur mit den zwei Hauptpfaden

## Entwicklungsregeln für den MVP
Der Entwicklungsagent darf lesend gegen echte QS prüfen. Schreibende Aktionen in QS oder Jira erfolgen nur nach ausdrücklicher Freigabe je Aktion. Auf dem Entwicklungsrechner werden keine Pakete installiert, alle Werkzeuge laufen in Docker.

## Umsetzung im Plan
Das Kriterienregister trägt die Stufe je Kriterium (MVP, teilweise, später), das Wiederholungsregister je Prüfzeile (MVP oder später). Das Prüfskript meldet den MVP-Fortschritt getrennt, schlägt zuerst Teilziele für den MVP vor und führt danach den Vollausbau fort. Die Teilziele T20, T26 und T31 entfallen im MVP vollständig. Die Vorführungen M01 bis M08 gelten im MVP für den enthaltenen Umfang, Schritte mit später-Funktionen entfallen.

## Voraussetzungen außerhalb der Software
Diese Punkte liegen nicht im Einflussbereich der Entwicklung und bestimmen den Termin:

- Server im Firmennetz mit Zugriff auf SAP Fiori und Salesforce in QS
- Testkonten mit M365-Anmeldung und Authenticator-App oder Code als zweitem Faktor
- Lesender Zugriff auf SAP-Protokolle, CPI-Protokolle und Salesforce-Metadaten mit freigegebenem technischem Konto
- Jira mit berechtigtem technischem Konto und ausdrücklicher Freigabe für Schreibaktionen
- Confluence mit lesendem Zugang
- KI-Zugang für OpenAI oder Amber Search
- Rechte der Testkonten zum Anlegen von Daten in QS. Eine Bereinigung erfolgt zunächst manuell außerhalb der Plattform

## Bekannte Risiken
- Ohne automatische Bereinigung sammeln sich Testdaten in QS. Der Test bildet den Geschäftsschlüssel so, dass reguläre Folgeläufe nicht an Altdaten scheitern, etwa mit Datums- oder Laufanteil. Ein Neustart desselben Vorgangs verwendet denselben Schlüssel.
- Jeder Lauf braucht einen Menschen für die MFA innerhalb der Anmeldefrist. Unbeaufsichtigte Läufe sind nicht möglich.
- Der Live-Gateway zeigt nur den Seiteninhalt. Ob das für den echten M365-Anmeldefluss genügt, entscheidet der Spike in T04.
- Der MVP gilt erst als fertig, wenn alle drei echten Lesequellen der Fehleranalyse angebunden sind. Fehlende Zugänge verschieben den Abschluss.
- Ein Lauf kann nur einen Runner nutzen. Bei Ausfall gibt es keinen Ersatz.
- Proben laufen parallel zu regulären Läufen gegen dieselben QS-Systeme und reservieren keine Datensätze. Sie können reguläre Läufe stören. Die Oberfläche warnt vor jeder Probe.
