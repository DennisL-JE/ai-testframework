# Planrevision 2.3 · Erstprüfung und Wiederholung

Fachstand 2.2 bleibt unverändert. Die 160 Kriterien haben je eine Erstprüfung und gegebenenfalls mehrere Pflichtwiederholungen. Die Federführung der 124 Anforderungen bleibt als Orientierung erhalten.

| Erstprüfung für EXEC-032 | Umfang |
|---|---|
| T04 · M01 | A01–A05 und A08 mit lokalen Browsern, zwei Testidentitäten, MFA-Simulator und erneutem Start |
| T12 · M03 | A07 über beide implementierten Auslöser ohne Ansprechpartner und mit unabhängigem Paralleltest |
| T21 · M06 | A06 mit Beobachter, Artefakten und tatsächlich ausgehenden Anfragen des implementierten Gateways an einen lokalen Modellserver bei beiden Schalterstellungen |

Im [Kriterienregister](Kriterien.csv) bedeutet Teilziel die Erstprüfung. „Wiederholt in“ enthält die späteren Kennungen durch Leerzeichen getrennt. Das Feld Extern bleibt unabhängig. Im [Wiederholungsregister](Wiederholungen.csv) eine eigene Zeile pro Kriterium und Ziel pflegen. Die Spalten ab Testpfad sind Arbeitsdaten. Laufende Prüfungen nicht als bestanden markieren. Keine früheren Nachweise überschreiben.

Für lokal_ok muss pro fälliger Zeile Lokal auf bestanden stehen. Testpfad und Beleg sind existierende relative Dateien im Projekt. Ein gemeinsamer Bericht pro Ziel ist möglich. Der Beleg muss im UTF-8-Text eine Zeile mit Ziel und Kriterium enthalten, z. B. `T08 EXEC-032-A05` mit Ergebnis und Beobachtung. Die Prüfung kontrolliert die Zuordnung der Belege, führt selbst keine Produktprüfungen aus. Automatische Testberichte bei Bedarf durch einen bereinigten Textindex referenzieren.

Bei Übernahme eines begonnenen Projekts die Erstprüfungen über die Kriterien-ID abgleichen. Frühere Simulationen von A06 und A07 ersetzen die integrierten Nachweise nicht. Bereits abgeschlossene Ziele mit fehlenden Pflichtprüfungen und ihre abhängigen Nachfolger neu bewerten. T32 prüft alle zuvor eingeführten Kriterien erneut. Bei noch fehlenden realen Betriebsnachweisen bleibt die externe Abnahme offen.
