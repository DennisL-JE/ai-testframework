# Planrevision 2.8 · Laufdauer je Ausführung, Zeitgrenze, Dokumentstruktur

Anforderungen bleiben bei 124, Kriterien steigen auf 200 (neu EXEC-025-A02 in T11), Pflichtwiederholungen auf 298.

| Thema | Entscheidung | Nachweis |
|---|---|---|
| Laufdauergrenze | Gilt je Ausführung (Suite je Variante) ab Prozessstart, Standard 2 Stunden. Sie bricht nur diese Ausführung ab, Nachfolger werden Blockiert. Eine Gesamtdauer des Laufs ist nicht gesondert begrenzt. | EXEC-025-A02 in T11 |
| Fehlerklasse | Neue Klasse „Zeitgrenze erreicht“, deterministisch gesetzt, kein Testfehler, keine KI-Analyse, zählt nicht für Instabilität und Laufzeitreferenz. | EXEC-025-A02 |
| Dynamische Schlüssel | Wartezeit zählt zur Laufdauer der wartenden Ausführung. Die Reservierungen des Laufs bleiben bis Laufende und Bereinigung. | EXEC-006-A03 |
| Metabase-Verwaltungszugang | Eigener Administratorzugang nur für den Kontodienst, keine Rotation, Risiko dokumentiert. | Vertraege.md, Betriebssicherheit |
| Zeitpläne nach DB-Ausfall | Verpasst, kein Nachholen. Risiko dokumentiert. | NFR-005-A08 |
| Dokumentstruktur | Vertragstexte stehen nur in Vertraege.md. Die Technische Architektur verweist darauf. | |
| Kriterien | EXEC-016-A04 verwendet den Parameter F statt fester Minuten. | EXEC-016-A04 |

Alle Werte wurden vom Auftraggeber am 21.12.2026 bestätigt.
