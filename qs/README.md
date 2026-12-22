# Einzelne Leseprobe vor der Einrichtung

Das optionale Prüfwerkzeug wird getrennt von den Demos in das gebaute Image ab T27 eingebunden. Es braucht ausschließlich Leserechte und sendet genau einen GET-Aufruf für die gewählte Konfiguration. Bei fehlender Konfiguration oder fehlendem Schlüssel erfolgt kein Aufruf. Es gibt weder eine automatische Wahl des Anbieters noch einen Wechsel zur Simulation. Für die drei Quellen der Fehleranalyse gilt die [eigene Anleitung](../docs/QS-Lesezugriffe.md).

## Voraussetzungen

Im Firmennetz einen isolierten Docker-Netzzugang mit ausgehendem Zugriff ausschließlich zum freigegebenen API-Host bereitstellen. Keine Verbindung zu den Demo-Netzen. Im Beispiel heißt dieses bereits eingerichtete Netz qs-lesend. Außerhalb des Repositorys ein zugriffsgeschütztes Verzeichnis mit einer profile.json und genau einer Schlüsseldatei aus dem Geheimnisspeicher bereitstellen. Der Containerbenutzer mit UID 1000 muss beide Dateien lesen können. Die Bereitstellung und der tatsächliche Vertrag pro Mandant sind noch zu bestätigen.

Wähle genau eine Zeile. Die Beispiele enthalten synthetische Kennungen. Der Schlüssel ist ein auf den jeweiligen Dienst beschränktes Bearer-Token ohne Präfix. Für Atlassian Cloud ist ein kurzlebiges [OAuth-Zugriffstoken des Mandanten](https://developer.atlassian.com/cloud/jira/platform/oauth-2-3lo-apps/) erforderlich. In der Probe gibt es weder einen Tokenaustausch noch einen Anmeldedialog.

| Dienst | Inhalt von profile.json | Schlüsseldatei |
| --- | --- | --- |
| [Confluence Cloud](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-page/) | `{"service":"confluence","cloud":"11111111-1111-4111-8111-111111111111","page":"4711"}` | qs_confluence |
| [Jira Cloud](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/) | `{"service":"jira","cloud":"11111111-1111-4111-8111-111111111111","project":"QS"}` | qs_jira |
| [OpenAI](https://developers.openai.com/api/reference/resources/models/methods/list) | `{"service":"openai","model":"text-local"}` | qs_openai |
| [Amber Search](https://developers.ambersearch.de/api-reference/openai/introduction) | `{"service":"amber","tenant":"synthetisch","model":"text-local"}` | qs_amber |

## Aufruf

Nur mit bestätigtem Zugang und mit Erlaubnis für die Leseprobe aus dem Projektstamm aufrufen. QS_DIR zeigt auf das Profilverzeichnis. QS_KEY ist der Dateiname aus der Tabelle. Im Beispiel ist das bereits gebaute Bild der lokalen M08-Version vorhanden. Die Demo selbst muss nicht laufen.

```sh
docker run --rm --read-only --network qs-lesend --cap-drop ALL \
  --security-opt=no-new-privileges --tmpfs /tmp:rw,noexec,nosuid,size=32m \
  --mount "type=bind,source=$PWD/qs,target=/src/qs,readonly" \
  --mount "type=bind,source=${QS_DIR:?}/profile.json,target=/run/qs/profile.json,readonly" \
  --mount "type=bind,source=${QS_DIR:?}/${QS_KEY:?},target=/run/secrets/${QS_KEY:?},readonly" \
  aitf-m08:runner python -m qs.readiness
```

Exit 0 bestätigt ausschließlich die geprüfte Lesbarkeit. Bei Confluence müssen Seitenkennung, aktueller Status, Fassung und ein nicht leerer Inhalt zusammenpassen. Jira muss einen lesbaren offenen Vorgang aus dem angegebenen Projekt liefern. Eine leere Suche reicht für den Nachweis nicht aus. Bei OpenAI und Amber wird nur die konfigurierte Kennung in der Modellliste geprüft. Die Probe erzeugt keine Inhalte und bestätigt weder Text- und Bildfähigkeiten noch Kosten oder die Freigabe eines Skills.

Bei Exit 1 Profil, Kontobindung, Leserechte und Netzfreigabe prüfen. Die Probe folgt keinen Umleitungen, begrenzt Antworten auf 2 MB und gibt keine Rohdaten, Schlüssel, Anfrageadressen oder Fehlermeldungen des Zielsystems aus. Der Aufruf ändert keine Portalkonfiguration. Die Zielanbindung im Unternehmensbetrieb, reale Schreibrechte und die Bestätigung jeder einzelnen Schreibaktion bleiben gesondert zu klären.

## Lokaler Vertragstest

Ohne Profil, Zugangsdaten oder Netzwerk ausführen. Alle Antworten stammen aus dem Testprozess.

```sh
docker run --rm --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=96m \
  --cap-drop ALL --security-opt=no-new-privileges \
  -v "$PWD/qs:/src/qs:ro" aitf-m08:runner \
  sh -ec 'ruff format --check qs && ruff check qs && mypy --cache-dir=/tmp/types --ignore-missing-imports --explicit-package-bases qs && python -m pytest -q -p no:cacheprovider qs'
```
