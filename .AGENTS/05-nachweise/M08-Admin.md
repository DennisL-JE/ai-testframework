# M08 · Konfiguration und Stammdaten · 25.12.2026

Stand `0ff19ab9794e1c10679a45ca720ff73970f3713c` im lokalen Git-Archiv. `python3 tools/dev.py verify M08` bestand mit Exit 0. Die [687 Testausführungen](M08-Admin.json) enthalten Wiederholungen. Die Auswahl je Gruppe stimmt mit dem jeweiligen Teilumfang der [139 T32-Tests](T32-Admin.json) überein. Die [Testbilanz](MVP-Testbilanz-Admin.csv) weist alle 353 Prüfzeilen anhand der letzten vollständigen Gruppe nach. Die Einträge 686 und 687 prüfen insbesondere die Pflege von Werten aus einem offenen Formular, Referenzen je Umgebung, individuelle Modellspeicherung und Checkboxen.

| Gruppe | Bestanden | pytest in Sekunden |
| --- | ---: | ---: |
| M01 | 25 | 111,47 |
| M02 | 43 | 167,09 |
| M03 | 69 | 360,74 |
| M04 | 81 | 457,42 |
| M05 | 92 | 499,43 |
| M06 | 110 | 615,39 |
| M07 | 128 | 730,20 |
| M08 | 139 | 761,11 |

## Lokale Vorführung

Im geprüften Archiv `python3 tools/dev.py demo M08` mit Exit 0. Das [Portal](http://127.0.0.1:8080) und der Health-Endpunkt lieferten HTTP 200. [Metabase](http://localhost:3000) ist auf Loopback veröffentlicht. Die lokale Autorisierung blieb erhalten. Die Konten `admin`, `team` und `sap` haben lokale Kennwortdateien unter `~/.aitf/aitf-m08/`. Maßgeblich sind die beim Start ausgegebenen Ports. Die eigene Vorführung mit `python3 tools/dev.py stop M08` beenden.

1. Als admin die Überschrift „KI und Integration“ ein- und ausklappen. Die [Laufansicht](Admin-Start.png) zeigt Vorbereitung und Berichte. Die allgemeinen Einstellungen liegen in der Seitenleiste.
2. Über „Stammdaten“ zu [Definitionen](Admin-Quellen.png) oder [Parameter verwalten](Admin-Parameter.png) navigieren. „Loginprofile“ öffnen, einen Eintrag bearbeiten und über den Pfeil neben „Geheimnisreferenz“ die verfügbaren Namen prüfen. Den Dialog mit Escape verlassen.
3. „KI-Zugänge und Verbrauch“ öffnen. Das Labor enthält keine vorab aktivierte Konfiguration. Ein geprüfter Simulatorzugang lässt sich per [Checkbox](Admin-Zuordnung.png) zuweisen. Der [T32-Beleg](T32-Admin.md) zeigt den Ablauf mit synthetischen Daten. Im lokalen Profil sind individuelle Endpunkte nur speicherbar.
4. Unter „Betrieb“ die Fristen prüfen. Die Chromium-Probe am laufenden Projekt prüfte zusätzlich die Ansichten für Modellzugänge, Definitionen, Loginprofile, Fristen und Teststarts bei 320, 390, 768 und 1440 Pixeln und meldete die Probesitzung ab. Keine Änderung an der Konfiguration der Vorführung.

## Sicherung und Rückkehr

`python3 abnahme/restore.py` endete mit Exit 0. Die [Rücksicherungsprobe](M08-Admin-Wiederherstellung.json) belegt unveränderte Kennungen für Ausführung, Lauf, Variante und Sitzung, einen RF-Aufruf und eine Ursache bei zwei Zustellungen. Bericht und Folgefrage stimmten nach erneuter Zuordnung für beide Rollen. Die beiden Prüfprojekte wurden entfernt.

Die [Docker-Bauprotokolle](M08-Admin-Images.json) zeigen dasselbe Plattformmanifest und dieselbe Konfiguration für T32, M08 und Demo. Anforderungen sind über requirements.lock, apps/web/pnpm-lock.yaml, embedding.lock und die Docker-Digests unter deploy gebunden. Der vorherige Stand liegt lokal unter `.local/ui24/8e6566ba`, sein Image zusätzlich unter `aitf-m08:vor-admin-8e6566ba`. Beim Rückwechsel die zum alten Stand passenden Konfigurationen und Daten gemäß [Betriebsanleitung](../../README.md) wiederherstellen.

Lokaler MVP mit simulierten Zielen. [Menschliche Sichtprüfung](../04-meilensteine/M08.md), [externe Nachweise](Offene-Fragen.md) und Betriebsfreigabe bleiben offen. Dauerlast, parallele Runner und Monatsverfügbarkeit sind ausgenommen.
