# M08 · Verwaltung und Grundlayout · 24.12.2026

Im Archiv des lokalen Git-Stands `8e6566ba9a359c9a8e0c06e670a67b306319d8df` bestand `python3 tools/dev.py verify M08` mit Exit 0. Die [685 Testausführungen](M08-Layout.json) enthalten Wiederholungen. Die Auswahl wurde je Gruppe mit dem jeweiligen Teilumfang der [137 T32-Tests](T32-ACCESS-020.json) verglichen. Die [Testbilanz](MVP-Testbilanz-Layout.csv) weist alle 353 Prüfzeilen anhand der letzten vollständigen Gruppe nach. Die beiden neuen Kriterien sind mit den Einträgen 683 bis 685 belegt.

| Gruppe | Bestanden | pytest in Sekunden |
| --- | ---: | ---: |
| M01 | 25 | 111,89 |
| M02 | 43 | 167,07 |
| M03 | 69 | 357,09 |
| M04 | 81 | 463,05 |
| M05 | 92 | 504,00 |
| M06 | 110 | 617,77 |
| M07 | 128 | 729,63 |
| M08 | 137 | 763,60 |

## Demo öffnen

`python3 tools/dev.py demo M08` bestand mit Exit 0. Das [Portal](http://127.0.0.1:8080) und die Bereitschaftsprüfung lieferten HTTP 200. [Metabase](http://localhost:3000) ist auf Loopback veröffentlicht. Die lokale technische Autorisierung blieb bestehen. Die vorhandenen Volumes und die bisherige Sitzung blieben erhalten. Beim nächsten Start die ausgegebenen Ports verwenden. Konten `admin`, `team` und `sap` haben lokale Kennwortdateien unter `~/.aitf/aitf-m08/`. Mit `python3 tools/dev.py stop M08` die eigene Vorführung beenden.

1. Als admin anmelden und „Benutzer verwalten“ wählen. Nach Name, Rolle oder Anwendung filtern. Das eigene Konto ist vor Selbstsperrung geschützt. Über den Pfeil links unten das Menü verkleinern und zu „Parameter verwalten“ wechseln. Die Kopfzeile bleibt sichtbar. In der [Browserprobe](T32-Layout.md) sind Beispielansichten und Fehlerfälle dokumentiert.
2. „Auftrag“ ohne Agent suchen und einen Treffer öffnen. Über die runde Agentenauswahl die Sperrgründe prüfen. In der Vorführung ist keine Modellzuordnung aktiviert. Die isolierten Tests decken die Zuordnung, die Report-Folgefrage nach Seitenwechsel und die Übergabe an den Editor ab. [Anleitung](../../README.md#navigation-suche-und-profil).
3. Das Profil öffnen und über das Profilmenü abmelden. Die zusätzliche Chromium-Prüfung am laufenden Projekt bestätigte die Kontenliste samt Kopfzeile bei 1440, 768, 390 und 320 Pixeln, beide gesperrten Agenten, das Profil und die Abmeldung der eigenen Testsitzung.

## Betrieb und Rückkehr

`python3 abnahme/restore.py` bestand mit Exit 0. Bei der [erneuten Zustellung](M08-Layout-Wiederherstellung.json) blieben Ausführung, Lauf, Variante und Sitzung gleich. Ein RF-Aufruf und eine Ursache bei zwei Zustellungen. Der Bericht mit Folgefrage stimmte nach erneuter Zuordnung für beide Rollen. Die getrennten Prüfprojekte wurden entfernt.

Die [Docker-Bauprotokolle](M08-Layout-Images.json) zeigen für T32, M08 und die aktualisierte Vorführung dasselbe Plattformmanifest und dieselbe Konfiguration. Die übergeordneten Manifestlisten tragen unterschiedliche Kennungen. Abhängigkeiten sind über requirements.lock, apps/web/pnpm-lock.yaml, embedding.lock und die Docker-Digests unter deploy festgelegt. Für die Rückkehr zum vorherigen Layout liegt das geprüfte Vorgängerarchiv unter `.local/m08-1d6810e`, das bisherige Demo-Image zusätzlich unter `aitf-m08:vor-layout-1d6810e`. Keine neuen Schemaversionen. Vor einem Wechsel laufende Arbeiten abschließen und die [Betriebsanleitung](../../README.md) beachten.

Lokaler MVP mit simulierten Zielen. [Sichtprüfung](../04-meilensteine/M08.md), [externe Nachweise](Offene-Fragen.md) und Betriebsfreigabe bleiben offen. Dauerlast, parallele Runner und Monatsverfügbarkeit sind im MVP ausgenommen.
