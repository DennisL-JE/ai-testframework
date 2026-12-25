# T32 · Konfiguration und Stammdaten · 24.12.2026

Git-Stand `0ff19ab9` unter `refs/aitf/admin-0ff19ab9`. `python3 tools/dev.py check T32` bestand mit Exit 0. [Alle 139 Tests](T32-Admin.json) in 756,03 Sekunden pytest-Laufzeit. Die ersten 137 Namen und Positionen stimmen mit dem vorherigen Stand überein. Sicherungsprobe für acht Volumes, Schlüssel und Konfiguration bestanden.

## Zusätzliche Bedienprüfungen zum Grundlayout

- Test 135 öffnet die bisherigen und neuen Menüpunkte in der eingeklappten Navigation, prüft die Zielseiten, das Profil und die Beschränkung auf Admins.
- Test 138 prüft die fünf einzeln einklappbaren Gruppen. Aus einem offenen Formular eine Anwendung anlegen, mit der bisherigen Eingabe fortfahren, die neue Anwendung verwenden, speichern und filtern. Referenzverwaltung über Definitionen öffnen. Verweis auf QS-A akzeptiert, bei QS-B abgelehnt. Nach Fehler 403 erneut laden.
- Test 139 prüft die Verwaltung der Modellreferenzen direkt aus dem Formular, fehlende Rechte, ungültige Angaben und einen konkurrierenden Stand. Freie Adresse und Modellkennung nach Neuladen wiedergefunden. Individuelles Ziel für Aufrufe gesperrt. Nach Prüfung am Simulator den Berichtsskill per Checkbox zuordnen und sperren. Ein Textzugang kann keinen Bildskill bedienen.

Lokale Chromium-Aufnahmen aus dem separaten Vorlauf · [Start](Admin-Start.png) · [Definitionen](Admin-Quellen.png) · [Parameter](Admin-Parameter.png) · [Mobil](Admin-Mobil.png) · [Referenzen](Admin-Referenzen.png) · [Checkboxen](Admin-Zuordnung.png) · [Fristen](Admin-Fristen.png).

Der [Betrieb](../../README.md) beschreibt die Quellen, festen Vorgaben der Simulatoren, Referenznamen und den Rückweg. Vorhandene Daten bleiben lesbar. Der optionale Abschnitt aliases im Git-Stand settings enthält nur Namen. Keine neue Datenbankmigration. Beim Rückwechsel die zum bisherigen Code passenden Stände von Git und Datenbank verwenden.

## Erstprüfungen

- T32 NFR-013-A01 bestanden · Neue Starts im Wartungsfenster mit 503 abgewiesen. Offene Ausführung mit identischer ID und einem RF-Aufruf erfolgreich beendet. Migrationen und Versionsprüfung einschließlich veränderter Prüfsumme kontrolliert. Erst nach Abgleich lässt sich die Sperre aufheben. Die separate Updateprobe ist im Verlauf unter T32 verlinkt. [Testdatei](../../tests/test_T32.py), Eintrag 132, 133 im Messprotokoll.

- T32 ACCESS-020-A01 bestanden · Kopfzeile, Profil und Abmeldung, eingeklapptes Menü über Seitenwechsel, rollengerechte Auswahl und Benutzerverwaltung. Leere Trefferliste, Ladeanzeige, gesperrte Bedienung und erneutes Laden nach verweigertem Zugriff in Chromium geprüft. [Testdatei](../../tests/test_T32.py), Einträge 135, 137, 138 und 139 im Messprotokoll.
- T32 ACCESS-020-A02 bestanden · Gesperrte Zuordnung mit Begründung, Report mit Folgefrage, Katalogsuche mit Sprung zum Treffer und Erstellen mit Übergabe in den Editor. Der Verlauf bleibt beim Wechsel der Seite und der Auswahl erhalten. Fehler beim Laden der Skills und Suche ohne Treffer geprüft. [Testdatei](../../tests/test_T32.py), Einträge 136 und 137 im Messprotokoll.

## Wiederholungen

- T32 EXEC-001-A01 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 6 im Messprotokoll.
- T32 EXEC-002-A01 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 7 im Messprotokoll.
- T32 EXEC-003-A01 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 58 im Messprotokoll.
- T32 EXEC-004-A01 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 48 im Messprotokoll.
- T32 EXEC-005-A01 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 50, 51 im Messprotokoll.
- T32 EXEC-005-A02 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 49 im Messprotokoll.
- T32 EXEC-005-A03 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 49, 52, 53, 55 im Messprotokoll.
- T32 EXEC-005-A04 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 49, 52, 53 im Messprotokoll.
- T32 EXEC-005-A05 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 49, 50, 51 im Messprotokoll.
- T32 EXEC-007-A01 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 48 im Messprotokoll.
- T32 EXEC-008-A01 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 8 im Messprotokoll.
- T32 EXEC-009-A01 bestanden · Gesamtregression zu [T12](T12.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T12.py), Eintrag 69 im Messprotokoll.
- T32 EXEC-011-A01 bestanden · Gesamtregression zu [T13](T13.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T13.py), Eintrag 70 im Messprotokoll.
- T32 EXEC-012-A01 bestanden · Gesamtregression zu [T13](T13.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T13.py), Eintrag 71 im Messprotokoll.
- T32 EXEC-014-A01 bestanden · Gesamtregression zu [T13](T13.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T13.py), Eintrag 70, 71 im Messprotokoll.
- T32 EXEC-015-A01 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 50, 51 im Messprotokoll.
- T32 EXEC-016-A01 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 49 im Messprotokoll.
- T32 EXEC-016-A02 bestanden · Gesamtregression zu [T10](T10.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T10.py), Eintrag 49, 54 im Messprotokoll.
- T32 EXEC-016-A03 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 56, 64 im Messprotokoll.
- T32 EXEC-017-A01 bestanden · Gesamtregression zu [T09](T09.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T09.py), Eintrag 44 im Messprotokoll.
- T32 EXEC-017-A02 bestanden · Gesamtregression zu [T09](T09.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T09.py), Eintrag 45 im Messprotokoll.
- T32 EXEC-018-A01 bestanden · Gesamtregression zu [T09](T09.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T09.py), Eintrag 44 im Messprotokoll.
- T32 EXEC-019-A01 bestanden · Gesamtregression zu [T09](T09.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T09.py), Eintrag 46, 47 im Messprotokoll.
- T32 EXEC-022-A01 bestanden · Gesamtregression zu [T09](T09.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T09.py), Eintrag 46 im Messprotokoll.
- T32 EXEC-023-A01 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 56, 63, 65 im Messprotokoll.
- T32 EXEC-025-A01 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 59, 61, 66 im Messprotokoll.
- T32 EXEC-027-A01 bestanden · Gesamtregression zu [T14](T14.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T14.py), Eintrag 74, 77 im Messprotokoll.
- T32 EXEC-027-A02 bestanden · Gesamtregression zu [T14](T14.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T14.py), Eintrag 74, 76 im Messprotokoll.
- T32 EXEC-028-A01 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 58 im Messprotokoll.
- T32 EXEC-029-A01 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 58 im Messprotokoll.
- T32 EXEC-032-A01 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 17 im Messprotokoll.
- T32 EXEC-032-A02 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 17 im Messprotokoll.
- T32 EXEC-032-A03 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 18, 24 im Messprotokoll.
- T32 EXEC-032-A04 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 19 im Messprotokoll.
- T32 EXEC-032-A05 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 18 im Messprotokoll.
- T32 EXEC-032-A06 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 96, 97 im Messprotokoll.
- T32 EXEC-032-A08 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 18 im Messprotokoll.
- T32 EXEC-032-A09 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 18 im Messprotokoll.
- T32 EXEC-033-A01 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 9 im Messprotokoll.
- T32 EXEC-033-A02 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 10 im Messprotokoll.
- T32 EXEC-033-A03 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 11 im Messprotokoll.
- T32 CREATE-001-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 106, 110 im Messprotokoll.
- T32 CREATE-002-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 106 im Messprotokoll.
- T32 CREATE-003-A01 bestanden · Gesamtregression zu [T23](T23.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T23.py), Eintrag 103, 104 im Messprotokoll.
- T32 CREATE-004-A01 bestanden · Gesamtregression zu [T23](T23.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T23.py), Eintrag 103 im Messprotokoll.
- T32 CREATE-005-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 106 im Messprotokoll.
- T32 CREATE-006-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 106 im Messprotokoll.
- T32 CREATE-007-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 106 im Messprotokoll.
- T32 CREATE-008-A01 bestanden · Gesamtregression zu [T28](T28.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T28.py), Eintrag 125 im Messprotokoll.
- T32 CREATE-009-A01 bestanden · Gesamtregression zu [T06](T06.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T06.py), Eintrag 30 im Messprotokoll.
- T32 CREATE-009-A02 bestanden · Gesamtregression zu [T06](T06.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T06.py), Eintrag 31 im Messprotokoll.
- T32 CREATE-010-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 105, 108, 110 im Messprotokoll.
- T32 CREATE-010-A02 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 107 im Messprotokoll.
- T32 CREATE-010-A03 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 105 im Messprotokoll.
- T32 CREATE-011-A01 bestanden · Gesamtregression zu [T06](T06.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T06.py), Eintrag 32 im Messprotokoll.
- T32 CREATE-011-A02 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 22 im Messprotokoll.
- T32 CREATE-012-A01 bestanden · Gesamtregression zu [T06](T06.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T06.py), Eintrag 33 im Messprotokoll.
- T32 CREATE-013-A01 bestanden · Gesamtregression zu [T06](T06.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T06.py), Eintrag 34 im Messprotokoll.
- T32 CREATE-014-A01 bestanden · Gesamtregression zu [T15](T15.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T15.py), Eintrag 79 im Messprotokoll.
- T32 ANALYSIS-001-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 118 im Messprotokoll.
- T32 ANALYSIS-001-A02 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 119 im Messprotokoll.
- T32 ANALYSIS-001-A03 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 120 im Messprotokoll.
- T32 ANALYSIS-002-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 117 im Messprotokoll.
- T32 ANALYSIS-003-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 121, 123 im Messprotokoll.
- T32 ANALYSIS-004-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 122, 124 im Messprotokoll.
- T32 ANALYSIS-005-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 121 im Messprotokoll.
- T32 ANALYSIS-006-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 122 im Messprotokoll.
- T32 ANALYSIS-007-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 121 im Messprotokoll.
- T32 ANALYSIS-008-A01 bestanden · Gesamtregression zu [T28](T28.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T28.py), Eintrag 126 im Messprotokoll.
- T32 ANALYSIS-009-A01 bestanden · Gesamtregression zu [T28](T28.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T28.py), Eintrag 127 im Messprotokoll.
- T32 ANALYSIS-009-A02 bestanden · Gesamtregression zu [T28](T28.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T28.py), Eintrag 127 im Messprotokoll.
- T32 MANAGE-001-A01 bestanden · Gesamtregression zu [T05](T05.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T05.py), Eintrag 26 im Messprotokoll.
- T32 MANAGE-002-A01 bestanden · Gesamtregression zu [T05](T05.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T05.py), Eintrag 27 im Messprotokoll.
- T32 MANAGE-003-A01 bestanden · Gesamtregression zu [T07](T07.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T07.py), Eintrag 35 im Messprotokoll.
- T32 MANAGE-003-A02 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 12 im Messprotokoll.
- T32 MANAGE-004-A01 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 111 im Messprotokoll.
- T32 MANAGE-005-A01 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 111 im Messprotokoll.
- T32 MANAGE-006-A01 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 111 im Messprotokoll.
- T32 MANAGE-007-A01 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 13 im Messprotokoll.
- T32 MANAGE-008-A01 bestanden · Gesamtregression zu [T05](T05.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T05.py), Eintrag 28 im Messprotokoll.
- T32 MANAGE-009-A01 bestanden · Gesamtregression zu [T05](T05.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T05.py), Eintrag 29 im Messprotokoll.
- T32 MANAGE-010-A01 bestanden · Gesamtregression zu [T07](T07.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T07.py), Eintrag 36 im Messprotokoll.
- T32 MANAGE-011-A01 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 38 im Messprotokoll.
- T32 MANAGE-012-A01 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 39 im Messprotokoll.
- T32 MANAGE-014-A01 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 40 im Messprotokoll.
- T32 MANAGE-014-A02 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 40 im Messprotokoll.
- T32 MANAGE-015-A01 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 39 im Messprotokoll.
- T32 REPORT-001-A01 bestanden · Gesamtregression zu [T03](T03.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T03.py), Eintrag 14 im Messprotokoll.
- T32 REPORT-002-A01 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 89 im Messprotokoll.
- T32 REPORT-002-A02 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 88 im Messprotokoll.
- T32 REPORT-003-A01 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 89 im Messprotokoll.
- T32 REPORT-004-A01 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 89 im Messprotokoll.
- T32 REPORT-004-A02 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 42 im Messprotokoll.
- T32 REPORT-005-A01 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 113 im Messprotokoll.
- T32 REPORT-005-A02 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 86 im Messprotokoll.
- T32 REPORT-005-A03 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 114 im Messprotokoll.
- T32 REPORT-005-A04 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 115 im Messprotokoll.
- T32 REPORT-005-A05 bestanden · Gesamtregression zu [T25](T25.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T25.py), Eintrag 116 im Messprotokoll.
- T32 REPORT-006-A01 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 21 im Messprotokoll.
- T32 REPORT-007-A01 bestanden · Gesamtregression zu [T17](T17.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T17.py), Eintrag 84 im Messprotokoll.
- T32 REPORT-007-A02 bestanden · Gesamtregression zu [T17](T17.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T17.py), Eintrag 82 im Messprotokoll.
- T32 REPORT-007-A03 bestanden · Gesamtregression zu [T17](T17.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T17.py), Eintrag 82 im Messprotokoll.
- T32 REPORT-008-A01 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 17 im Messprotokoll.
- T32 REPORT-010-A01 bestanden · Gesamtregression zu [T13](T13.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T13.py), Eintrag 71, 72 im Messprotokoll.
- T32 REPORT-010-A02 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 88 im Messprotokoll.
- T32 REPORT-011-A01 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 15 im Messprotokoll.
- T32 REPORT-011-A02 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 60 im Messprotokoll.
- T32 REPORT-011-A03 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 16 im Messprotokoll.
- T32 REPORT-012-A01 bestanden · Gesamtregression zu [T17](T17.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T17.py), Eintrag 83 im Messprotokoll.
- T32 REPORT-012-A02 bestanden · Gesamtregression zu [T17](T17.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T17.py), Eintrag 83, 85 im Messprotokoll.
- T32 REPORT-012-A03 bestanden · Gesamtregression zu [T17](T17.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T17.py), Eintrag 83 im Messprotokoll.
- T32 REPORT-013-A01 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 90 im Messprotokoll.
- T32 REPORT-014-A01 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 87, 90 im Messprotokoll.
- T32 REPORT-014-A02 bestanden · Gesamtregression zu [T18](T18.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T18.py), Eintrag 87 im Messprotokoll.
- T32 REPORT-015-A01 bestanden · Gesamtregression zu [T19](T19.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T19.py), Eintrag 91 im Messprotokoll.
- T32 REPORT-015-A02 bestanden · Gesamtregression zu [T19](T19.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T19.py), Eintrag 92 im Messprotokoll.
- T32 REPORT-017-A01 bestanden · Gesamtregression zu [T19](T19.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T19.py), Eintrag 92 im Messprotokoll.
- T32 ACCESS-001-A01 bestanden · Gesamtregression zu [T02](T02.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T02.py), Eintrag 3 im Messprotokoll.
- T32 ACCESS-001-A02 bestanden · Gesamtregression zu [T02](T02.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T02.py), Eintrag 4 im Messprotokoll.
- T32 ACCESS-002-A01 bestanden · Gesamtregression zu [T27](T27.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T27.py), Eintrag 121 im Messprotokoll.
- T32 ACCESS-002-A02 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 38 im Messprotokoll.
- T32 ACCESS-002-A03 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 41 im Messprotokoll.
- T32 ACCESS-003-A01 bestanden · Gesamtregression zu [T24](T24.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T24.py), Eintrag 107, 108 im Messprotokoll.
- T32 ACCESS-003-A02 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 41 im Messprotokoll.
- T32 ACCESS-004-A01 bestanden · Gesamtregression zu [T12](T12.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T12.py), Eintrag 68 im Messprotokoll.
- T32 ACCESS-009-A01 bestanden · Gesamtregression zu [T02](T02.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T02.py), Eintrag 5 im Messprotokoll.
- T32 ACCESS-010-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 95 im Messprotokoll.
- T32 ACCESS-011-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 95, 98 im Messprotokoll.
- T32 ACCESS-012-A01 bestanden · Gesamtregression zu [T22](T22.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T22.py), Eintrag 101 im Messprotokoll.
- T32 ACCESS-013-A01 bestanden · Gesamtregression zu [T22](T22.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T22.py), Eintrag 102 im Messprotokoll.
- T32 ACCESS-014-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 94 im Messprotokoll.
- T32 ACCESS-015-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 93, 100 im Messprotokoll.
- T32 ACCESS-016-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 94 im Messprotokoll.
- T32 ACCESS-017-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 93 im Messprotokoll.
- T32 ACCESS-017-A02 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 95, 98 im Messprotokoll.
- T32 ACCESS-018-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 94 im Messprotokoll.
- T32 ACCESS-019-A01 bestanden · Gesamtregression zu [T21](T21.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T21.py), Eintrag 94 im Messprotokoll.
- T32 NFR-004-A01 bestanden · Gesamtregression zu [T16](T16.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T16.py), Eintrag 81 im Messprotokoll.
- T32 NFR-006-A01 bestanden · Gesamtregression zu [T16](T16.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T16.py), Eintrag 81 im Messprotokoll.
- T32 NFR-007-A01 bestanden · Gesamtregression zu [T01](T01.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T01.py), Eintrag 1, 2 im Messprotokoll.
- T32 NFR-009-A01 bestanden · Gesamtregression zu [T30](T30.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T30.py), Eintrag 131 im Messprotokoll.
- T32 NFR-010-A01 bestanden · Gesamtregression zu [T29](T29.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T29.py), Eintrag 129, 130 im Messprotokoll.
- T32 EXEC-016-A04 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 56, 59, 63 im Messprotokoll.
- T32 EXEC-032-A11 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 57 im Messprotokoll.
- T32 REPORT-004-A03 bestanden · Gesamtregression zu [T08](T08.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T08.py), Eintrag 43 im Messprotokoll.
- T32 EXEC-025-A02 bestanden · Gesamtregression zu [T11](T11.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T11.py), Eintrag 59, 67 im Messprotokoll.
- T32 EXEC-032-A12 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 20 im Messprotokoll.
- T32 EXEC-032-A13 bestanden · Gesamtregression zu [T04](T04.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T04.py), Eintrag 20, 23 im Messprotokoll.
- T32 EXEC-027-A03 bestanden · Gesamtregression zu [T14](T14.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T14.py), Eintrag 75 im Messprotokoll.
- T32 EXEC-030-A02 bestanden · Gesamtregression zu [T15](T15.md) im dort bezeichneten MVP-Umfang. [Testdatei](../../tests/test_T15.py), Eintrag 78, 80 im Messprotokoll.

[Bedienung und Betrieb](../../README.md) · [Offene externe Nachweise](Offene-Fragen.md). Ausschließlich lokale Simulatoren. Keine QS-Abnahme oder Produktivfreigabe.
