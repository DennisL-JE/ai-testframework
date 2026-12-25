# Ablaufplan · Testframework

Arbeite in der Reihenfolge T01 bis T32. Die Spalte „Benötigt“ nennt direkte technische Voraussetzungen. Überspringe blockierte Pfade und setze beim ersten freien Teilziel fort. Vorführungen sind kumulativ und ohne Freigabepause vorgesehen.

Federführung zählt die primär betreuten Anforderungen. Für den Abschluss zählen die expliziten Erstprüfungen und Wiederholungen in plan.json. Jede Wiederholung benötigt einen eigenen Eintrag im Nachweisregister.

Die [Bedienregeln der Weboberfläche](01-soll/Anforderungen.md#layout-der-weboberfläche-access-020) gelten ab dem ersten betroffenen Teilziel. Die [Browserprüfung in T32](03-teilziele/T32.md#gemeinsame-browserprüfung) führt die Fälle aus den einzelnen Arbeitsblättern zusammen. Die [Vorführung M08](04-meilensteine/M08.md) ergänzt die menschliche Sichtprüfung.

## [M01 · Erster echter Robot-Lauf](04-meilensteine/M01.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T01 · Lokaler Start und Betriebsgerüst](03-teilziele/T01.md) | Keine | 1 | 1 | 0 |
| [T02 · Identität und Geheimnisse](03-teilziele/T02.md) | T01 | 2 | 3 | 0 |
| [T03 · Native RF-Referenz und Schnittstellen](03-teilziele/T03.md) | T01 | 6 | 9 | 0 |
| [T04 · Erster Weblauf mit Live-Browser und MFA](03-teilziele/T04.md) | T02, T03 | 4 | 14 | 1 |

## [M02 · Testverwaltung und Freigabe](04-meilensteine/M02.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T05 · Git-Katalog und Versionen](03-teilziele/T05.md) | T02, T03 | 4 | 4 | 0 |
| [T06 · Sichere Entwurfsprüfung](03-teilziele/T06.md) | T02, T03, T04 | 4 | 5 | 0 |
| [T07 · Fachansicht und Admin-Editor](03-teilziele/T07.md) | T05, T06 | 2 | 2 | 1 |
| [T08 · Freigabe und zentraler Start](03-teilziele/T08.md) | T04, T07 | 7 | 11 | 3 |

## [M03 · Varianten, Scope und CI](04-meilensteine/M03.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T09 · Umgebungen und Varianten](03-teilziele/T09.md) | T08 | 5 | 6 | 2 |
| [T10 · Scope-Graph und Übergaben](03-teilziele/T10.md) | T09 | 5 | 10 | 2 |
| [T11 · Disposition und Prozessgrenzen](03-teilziele/T11.md) | T10 | 6 | 13 | 8 |
| [T12 · Unabhängige CI und Auslöser](03-teilziele/T12.md) | T11 | 3 | 10 | 7 |

## [M04 · Sichere Geschäftsvorgänge und Ausfall](04-meilensteine/M04.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T13 · Fachliche UI- und REST-Prüfungen](03-teilziele/T13.md) | T08 | 6 | 6 | 1 |
| [T14 · Schreibjournal und Wiederholungen](03-teilziele/T14.md) | T11, T13 | 2 | 5 | 0 |
| [T15 · Bereinigung und Abschluss](03-teilziele/T15.md) | T12, T14 | 5 | 8 | 0 |
| [T16 · Ausfallfestigkeit und Wiederanlauf](03-teilziele/T16.md) | T12, T15 | 3 | 10 | 7 |

## [M05 · Berichte und Benachrichtigungen](04-meilensteine/M05.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T17 · Ursachen und Gesamtergebnis](03-teilziele/T17.md) | T11, T12, T15 | 2 | 6 | 4 |
| [T18 · Dashboard und Trends](03-teilziele/T18.md) | T13, T17 | 5 | 9 | 2 |
| [T19 · Fristen und Verdichtung](03-teilziele/T19.md) | T16, T18 | 3 | 4 | 5 |
| [T20 · Benachrichtigungen](03-teilziele/T20.md) | T16, T17 | 3 | 5 | 8 |

## [M06 · KI-gestützte Erstellung und Aufnahme](04-meilensteine/M06.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T21 · Zentraler KI-Zugang](03-teilziele/T21.md) | T08 | 8 | 10 | 2 |
| [T22 · Skills und kontrollierte Werkzeuge](03-teilziele/T22.md) | T21 | 3 | 3 | 1 |
| [T23 · Browseraufzeichnung und Anmeldeübergabe](03-teilziele/T23.md) | T07, T13 | 2 | 2 | 1 |
| [T24 · Erstellungsdialog und geführte Probe](03-teilziele/T24.md) | T15, T22, T23 | 6 | 9 | 13 |

## [M07 · Analyse, Änderung und technische Zugänge](04-meilensteine/M07.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T25 · Suche, Änderungswirkung und Historienfragen](03-teilziele/T25.md) | T18, T22, T24 | 4 | 7 | 2 |
| [T26 · Externer MCP-Zugang](03-teilziele/T26.md) | T16, T18, T22 | 2 | 2 | 6 |
| [T27 · Fehleranalyse und Regeln](03-teilziele/T27.md) | T19, T20, T22, T24, T26 | 7 | 11 | 8 |
| [T28 · Korrektur, Übergabe und Jira](03-teilziele/T28.md) | T25, T27 | 3 | 4 | 0 |

## [M08 · Betrieb und Wiederherstellung](04-meilensteine/M08.md)

| Arbeitsblatt | Benötigt | Federführung | Erstprüfungen | Wiederholungen |
|---|---|---:|---:|---:|
| [T29 · Sicherung und Wiederherstellung](03-teilziele/T29.md) | T19, T28 | 3 | 5 | 17 |
| [T30 · Überwachung und Skalierung](03-teilziele/T30.md) | T16, T18 | 4 | 5 | 0 |
| [T31 · Last und Antwortzeiten](03-teilziele/T31.md) | T28, T30 | 2 | 3 | 3 |
| [T32 · Update, Rückkehr und Gesamtprüfung](03-teilziele/T32.md) | T29, T31 | 3 | 4 | 202 |

**Summe** · 32 Teilziele, 8 Meilensteine, 125 Anforderungen und 206 Abnahmekriterien. [Status und Belege](05-nachweise/Verlauf.md) · [Zurück zum Auftrag](../AGENTS.md)
