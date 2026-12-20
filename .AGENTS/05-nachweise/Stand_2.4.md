# Planrevision 2.4

Die 160 bisherigen Kriterien bleiben erhalten. Vier zusätzliche Kriterien trennen die frühen Funktionsprüfungen vom vollständigen Nachweis. Die Federführung ändert sich dadurch nicht.

| Thema | Früher Nachweis | Vollständige Prüfung |
|---|---|---|
| Rollen | ACCESS-002-A02 in T08 sowie Wiederholungen bei Parameter-, Skill-, Probe- und MCP-Funktionen | ACCESS-002-A01 in T27 einschließlich Analyseansicht |
| Anwendungsgrenzen | ACCESS-003-A02 in T08 für reguläre Starts | ACCESS-003-A01 in T24 mit geführter Probe, erneut in T27 |
| MCP | ACCESS-007-A02 in T26 einschließlich Berichten aus T18 | ACCESS-007-A01 in T27 nach Erzeugung des Befunds |
| Zustandsmodell | REPORT-011-A01 in T04 als Zustandsmaschine | REPORT-011-A02 in T11 mit laufenden Prozessen, erneut in T17, T20 und T27 |
| Gesamtergebnis | Zeitplan in T12 und Bereinigung in T15 | REPORT-012-A01 und A02 in T17 |

Die vollständige MCP-Prüfung folgt dem Einbau der Analyse. T27 setzt T26 voraus. Ein Rückverweis von T26 auf T27 würde einen Zyklus erzeugen. Das siebte Zustandswort Blockiert bezeichnet einen endgültig verhinderten Start. Der technische Zustand blockiert in status.json betrifft ausschließlich die Arbeit am Projekt.

Die unveränderliche Ausführungs-ID aus EXEC-033 bleibt alleiniger Importschlüssel. Eine erneute Übertragung erzeugt nur einen Diagnoseeintrag. Die früheren Revisionen 2.2 und 2.3 dokumentieren die Historie. Aktuell maßgeblich sind plan.json, die Fachvorgaben und die beiden Register dieser Revision.

Nachweise in Kriterien.csv und Wiederholungen.csv ab Testpfad pflegen. Testpfad und Beleg sind relative vorhandene Dateien. Jede Bestätigung benötigt im UTF-8-Beleg eine Zeile mit Teilziel und Kriterium als getrennten Wörtern, z. B. T27 ACCESS-007-A01 mit Beobachtung. Bei Übernahme laufender Projekte Belege nach Ziel und Kriterium abgleichen. Geänderte oder verschobene Prüfungen neu ausführen.
