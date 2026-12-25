# Lokaler MVP-Stand vom 25. Dezember 2026

**29 von 29 Teilzielen und 353 von 353 Prüfzeilen im lokalen MVP-Umfang bestanden.** Alle fachlichen Zielsysteme liefen als lokale Simulatoren. Die Abnahme im Firmennetz ist offen. Der verbindliche [MVP-Umfang](../01-soll/MVP.md) verlangt unter anderem die drei echten Lesequellen der Fehleranalyse.

## Vorführung starten

Die geprüfte Anwendung liegt im Git-Stand `0ff19ab9794e1c10679a45ca720ff73970f3713c`. Die M08-Demo läuft bei Übergabe im Docker-Projekt aitf-m08. Stand und erreichbare Ports vor einer späteren Vorführung prüfen.

- Das [Portal](http://127.0.0.1:8080) mit dem Konto `team` öffnen. Das Kennwort liegt lokal in `~/.aitf/aitf-m08/team`. Die gleichnamigen Dateien für `admin` und `sap` enthalten die Kennwörter für Verwaltung und eingeschränkten SAP-Zugriff. Es wurden keine Zugangsdaten in den Nachweis übernommen.
- Zunächst „Auftrag prüfen“ mit „Ohne MFA“ und QS-A starten. Dann „MFA erforderlich“ wählen und die manuelle Anmeldung im Simulator abschließen. Im Szenario mit fehlendem Feld ist ein fehlschlagender Robot-Test das erwartete Ergebnis. Die Vorführung startet ohne Testläufe. Die automatischen Prüfungen haben eigene Datenbestände.
- [Metabase](http://localhost:3000) hat einen getrennten persönlichen Zugang. Im Portal als admin über die Benutzerverwaltung das persönliche Metabase-Passwort setzen. Die lokale technische Autorisierung ist erfolgt. Für „Bericht fragen“ das lokale Modell text-local wie in der Betriebsanleitung prüfen und dem Skill Bericht zuordnen. Die Demo nimmt keine Freigabe von Skills oder Schreibaktionen vorweg.
- Als admin „Stammdaten“ öffnen. [Definitionen](Admin-Quellen.png), [Parameterverwaltung](Admin-Parameter.png), [Mobilansicht](Admin-Mobil.png) und [Modellzuordnung](Admin-Zuordnung.png) zeigen Beispieldaten. Die [Bedienprobe](M08-Admin.md) beschreibt die neuen Menüs und Quellen.

Zum Stoppen im Projektstamm `python3 tools/dev.py stop M08` verwenden. Zum Wiederstart `python3 tools/dev.py demo M08` und bei Bedarf `python3 tools/dev.py authorize M08` aufrufen. Maßgeblich sind die jeweils ausgegebenen Ports. Für einen neuen Rechner mit [Installation, Betrieb, Update und Rückkehr](../../README.md) beginnen.

## Prüfumfang

Die [Testbilanz](MVP-Testbilanz-Admin.csv) ordnet jeder Prüfzeile ihre Testdatei, den Teilzielbeleg und die Positionen im Feld tests des [M08-Messprotokolls](M08-Admin.json) zu. Die Zählung beginnt bei 1 und verwendet die letzte vollständige Gruppe. Ein Test kann mehrere Kriterien nachweisen. Die Teilziele T20, T26 und T31 entfallen im MVP.

| Register | Im lokalen MVP bestanden | Für spätere Stufen |
| --- | ---: | ---: |
| [Erstprüfungen](Kriterien.csv) | 153, davon 15 mit eingeschränktem Umfang | 53 |
| [Wiederholungen](Wiederholungen.csv) | 200 | 106 |
| Summe | 353 | 159 |

Die [Gesamtprüfung T32](T32-Admin.md) bestand mit 139 Tests. Danach lief `python3 tools/dev.py verify M08` mit allen acht Prüfgruppen auf demselben Anwendungsstand. Die 687 Ausführungen enthalten Wiederholungen früherer Gruppen. Die Spalte mit den Einzelbelegen verweist auf den jeweiligen damaligen Vorführstand. Die Zeiten und Ergebnisse am Schlussstand enthält der [M08-Beleg](M08-Admin.md).

| Einzelbeleg | Schwerpunkt | Tests am Schlussstand |
| --- | --- | ---: |
| [M01](M01.md) | Robot-Lauf und Live-Anmeldung | 25 |
| [M02](M02.md) | Git-Katalog, Entwürfe und Freigaben | 43 |
| [M03](M03.md) | Ausführungsplan, Datenübergabe und Robot-CLI | 69 |
| [M04](M04.md) | Schreibjournal, Probe und Ausfall | 81 |
| [M05](M05.md) | Prozessbericht, Metabase und Fristen | 92 |
| [M06](M06.md) | KI-Entwurf, Aufnahme und geführte Probe | 110 |
| [M07](M07.md) | Suche, Fehleranalyse und Jira im Labor | 128 |
| [M08](M08-Admin.md) | Sicherung, Dienstneustart und Update | 139 |

Die Versionsbindung umfasst [Python](../../requirements.lock), [Web](../../apps/web/pnpm-lock.yaml), [lokale Einbettungen](../../embedding.lock), [Modellprüfung](../../deploy/download_model.py) und [Container](../../deploy/compose.yaml). Die lokale Prüfung verwendete Docker Desktop auf Apple Silicon, Robot Framework 7.5.1, Browser Library 21.1.0, Playwright 1.66.0, PostgreSQL, Git und Metabase. Pakete wurden ausschließlich in Docker installiert.

## Rücksicherung am Schlussstand

`python3 abnahme/restore.py` endete mit Exit 0. Im [Vorher-Nachher-Vergleich](M08-Admin-Wiederherstellung.json) stieg nur die Zahl der Zustellungen von eins auf zwei. Lauf, Ausführung, Variante und Sitzung behielten ihre Kennungen. Es blieben ein RF-Aufruf, ein gespeichertes Ergebnis und eine Ursache. Die frühere Modellzuordnung war für die Historie lesbar und für neue Aufträge gesperrt. Nach erneuter Zuordnung bestätigten beide Rollen die Zahlen des gespeicherten Berichts über dieselbe Frage und Folgefrage. Die Probe entfernte anschließend beide eigenen Prüfprojekte. Die Daten der Vorführung blieben unberührt.

## Grenzen und Abnahme

- Die Aufnahme, Bausteine für die geführte Probe und Korrekturvorschläge sind auf die geprüften lokalen Auftragsabläufe begrenzt. Bildwerte müssen bei der Erstellung bestätigt werden. Andere Anwendungen benötigen geprüfte Zielbezüge, Daten und Sollwerte.
- Die drei [Lesequellen der Analyse](../../docs/QS-Lesezugriffe.md) wurden mit synthetischen Daten geprüft. Für SAP steht ein strukturierter Exportweg bereit. Die Zuordnung zu echten SAP- und CPI-Meldungen und Salesforce-Feldern sowie die erforderlichen Lesekonten fehlen. Eine unabhängige [Leseprobe](../../qs/README.md) für Confluence, Jira und Modellkataloge bestand mit fünf simulierten Tests ohne Netzwerk. Das ist kein Nachweis über einen verbundenen Mandanten.
- Reale M365-Anmeldung, Schreibvorgänge in QS und Jira, kostenpflichtige KI-Anfragen und ein produktiver Rollout wurden nicht ausgeführt. Jede echte Schreibaktion erfordert ihre eigene Freigabe. Die offene Bewertung der privilegierten Metabase-Gruppe und des Passwortwechsels ist dokumentiert.
- Die menschlichen Sichtprüfungen, der Betrieb auf Linux im Firmennetz und die QS-Abnahme bleiben offen. Keine Zusage über Dauerlast, Monatsverfügbarkeit oder Wiederanlaufzeiten. Der Vollausbau gehört nicht zu diesem Auftrag.

[Gesammelte Fragen](Offene-Fragen.md) · [Fortschritt und Fehlerbehebung](Verlauf.md) · [Wiederaufnahme](Wiederaufnahme.md) · [Status](status.json)
