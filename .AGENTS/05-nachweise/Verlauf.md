# Arbeitsverlauf und Wiederaufnahme

**Ausgangslage** · Nur der Plan liegt vor. Alle Teilziele, Prüfungen und Sichtprüfungen sind offen. Nächster Schritt ist der Aufruf von `python3 .AGENTS/tools/plan.py` im Projektstamm.

Pro Arbeitsabschnitt einen Eintrag ergänzen. In status.json unter tasks den Zustand und den Verweis im Feld evidence eintragen. Für blockiert den konkreten Grund im Feld reason angeben. Als evidence dient ein vorhandener relativer Dateipfad ab Projektstamm, z. B. .AGENTS/05-nachweise/T01.md. Keine personenbezogenen Daten oder Geheimnisse protokollieren.

In Kriterien.csv und Wiederholungen.csv nur die Spalten ab Testpfad pflegen. Kommagetrenntes UTF-8-CSV beibehalten. Lokal und Extern getrennt mit offen, bestanden, fehlgeschlagen oder begründet nicht erforderlich bewerten. Lokale Tests für alle Kriterien vorsehen, auch Rechen- und Vertragsprüfungen für spätere Realmessungen. Die Bestätigung durch Menschen bleibt bis zur tatsächlichen Rückmeldung offen. Die automatische Vorführung wird im Feld demo des jeweiligen Meilensteins als bestanden oder fehlgeschlagen vermerkt, die menschliche Prüfung separat im Feld sicht.

## Kopiervorlage

- Datum, Teilziel, Stand oder Snapshot und geänderte Module
- Betroffene Kriterien und Entscheidungstabellen
- Ausgeführte Befehle, Exitcodes, beobachtete Ergebnisse und Belegpfade
- Geprüfte Fehlerfälle, Wiederholung, Rechte und verbleibende Risiken
- Technische Entscheidung und Begründung
- Offene externe Belege, fehlender Zugang und konkrete Konsequenz
- Für Vorführungen Start, URL, Benutzerrolle, Testdaten, Beobachtung und Stopp
- Nächste Aktion und noch nicht gesicherte Arbeiten

## Belegprüfung

Die Federführung schließt keine späteren Kriterien ab. Jeder fällige Fall benötigt Lokal = bestanden sowie vorhandene relative Dateipfade für Testpfad und Beleg. Im UTF-8-Beleg pro Prüfung eine Zeile mit Ziel und Kriterium als getrennten Wörtern, etwa „T25 REPORT-005-A03 bestanden“ mit konkreter Beobachtung. Bei Wiederaufnahme Nachweise anhand von Teilziel und Kriterium zuordnen und geänderte Szenarien erneut prüfen. Ein früherer Beleg für eine andere Aufgabe ersetzt den aktuellen Nachweis nicht.
