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

## Register und Erstprüfung

Im Kriterienregister bedeutet Teilziel die Erstprüfung, „Wiederholt in“ enthält die späteren Kennungen durch Leerzeichen getrennt. Das Feld Extern bleibt unabhängig. Im Wiederholungsregister gibt es eine eigene Zeile pro Kriterium und Ziel. Laufende Prüfungen nicht als bestanden markieren, frühere Nachweise nicht überschreiben. Für lokal_ok muss jede im Plan fällige Zeile Lokal = bestanden tragen. T32 prüft alle zuvor eingeführten Kriterien erneut. Bei Übernahme eines begonnenen Projekts die Erstprüfungen über die Kriterien-ID abgleichen. Bereits abgeschlossene Ziele mit fehlenden Pflichtprüfungen und ihre abhängigen Nachfolger neu bewerten. Frühere Simulationen ersetzen integrierte Nachweise nicht. Bei fehlenden realen Betriebsnachweisen bleibt die externe Abnahme offen.

## MVP-Stufe

Das Kriterienregister enthält die Spalte Stufe mit den Werten MVP, teilweise und später. Sie folgt der [MVP-Definition](../01-soll/MVP.md), und das Prüfskript vergleicht beide. Im Wiederholungsregister steht Stufe je Zeile (MVP oder später). Ein Teilziel kann mit dem Status `mvp_ok` abgeschlossen werden, wenn alle fälligen Zeilen mit Stufe MVP oder teilweise den Nachweis tragen. Zeilen mit Stufe später sind dafür nicht nötig. Ein Teilziel ohne fällige MVP-Zeile entfällt im MVP und braucht keinen Status. Vorgänger müssen für `mvp_ok` und `aktiv` mindestens `mvp_ok` sein, für `lokal_ok` weiterhin `lokal_ok`. Nach dem MVP führt das Prüfskript den Vollausbau bis `lokal_ok` aller Teilziele fort. Wird die MVP-Definition geändert, Register und Prüfskript im selben Schritt anpassen.

## Belegprüfung

Die Federführung schließt keine späteren Kriterien ab. Jeder fällige Fall benötigt Lokal = bestanden sowie vorhandene relative Dateipfade für Testpfad und Beleg. Im UTF-8-Beleg pro Prüfung eine Zeile mit Ziel und Kriterium als getrennten Wörtern, etwa „T25 REPORT-005-A03 bestanden“ mit konkreter Beobachtung. Bei Wiederaufnahme Nachweise anhand von Teilziel und Kriterium zuordnen und geänderte Szenarien erneut prüfen. Ein früherer Beleg für eine andere Aufgabe ersetzt den aktuellen Nachweis nicht.
