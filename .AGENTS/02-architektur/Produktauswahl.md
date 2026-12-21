# Produktauswahl

Dieses Dokument schlägt Produkte vor, um den Implementierungsaufwand gering zu halten. Verbindlich bleiben die Anforderungen und [Vertraege.md](Vertraege.md). Die Spalte Status nennt den Prüfstand: **geprüft** heißt, die Aussage wurde an Repository oder Dokumentation der Quelle bestätigt. **offen** heißt, sie beruht auf Fachwissen und ist im genannten Teilziel zu bestätigen. Zusatzprodukte nur dort einführen, wo die Tabelle es nennt.

## Festgelegte Entscheidungen

| Thema | Festlegung |
|---|---|
| Live-Ansicht und Steuerung | Live-Gateway im Runner ohne Zusatzprodukt. Playwright bietet keine native Funktion, mit der sich ein Mensch von außen auf eine Sitzung aufschaltet. Der Gateway hängt sich an dieselbe Chromium-Instanz, liefert Bilder per Screencast und nimmt Eingaben nur im erlaubten Modus an. Ein virtueller Bildschirm mit Anzeigedienst (Guacamole, Neko) ist ein Rückfall, den T04 nur bei Bedarf entscheidet, etwa bei Passkeys oder Hardware-Schlüsseln mit nativem Dialog. |
| Ergebnisablage | Verschlüsseltes Dateisystem-Volume hinter einer Speicherschnittstelle. MinIO scheidet aus, das Repository ist archiviert. Garage (AGPL-3.0) oder SeaweedFS (Apache-2.0) sind spätere Adapter, falls ein S3-Dienst nötig wird. |
| Reporting | Metabase, lokal und unverändert als eigener Dienst. |
| Geheimnisse | OpenBao mit Entwicklungsprofil. |
| KI-Zugang | Dünne Adapter statt LiteLLM. Datenregeln, Bildschalter, Geheimnisschutz, Modellbindung je Auftrag und das Verbot von Fallbacks erzwingt der eigene Code vor jedem Adapter. Für Amber Search ist der Endpunkt ohne Amber-Werkzeuge (plain) zu bevorzugen. LiteLLM höchstens für Preisvorschläge. Neu bewerten bei mehr als drei Anbietern oder unerwartet hohem Eigenaufwand. |

## Kernplattform und Ausführung

| Bereich (Teilziele) | Vorschlag | Alternative | Nutzen und Risiko | Status |
|---|---|---|---|---|
| Backend (T01 ff.) | FastAPI, Pydantic 2, SQLAlchemy 2, Alembic | Litestar | OpenAPI, Eingabeprüfung und Migrationen sind vorhanden | offen |
| Web-UI (T01, T07–T10, T18) | Vue 3, Vite, Pinia, PrimeVue, `openapi-typescript` | Vuetify, Quasar | Tabellen, Dialoge und Formulare sind fertig, kein eigener Flow-Editor | offen |
| Editor und Diff (T07) | Monaco mit Diff-Editor, kleine eigene Robot-Syntaxfärbung | CodeMirror 6 | Der Diff-Editor entfällt als Eigenbau | offen |
| Scope-Graph (T10) | `graphlib` der Standardbibliothek, Editor als Tabelle | Vue Flow | Zyklenerkennung ohne Abhängigkeit | offen |
| Anmeldung (T02) | Eigenes kleines Modul mit `argon2-cffi` und Server-Sitzungen, Authlib für Entra ID später | Keycloak, Authentik | Bei zwei Rollen ist ein Identity-Server mehr Betrieb als Nutzen | offen |
| Rechteprüfung (T02, T08) | Zentrale Policy-Funktion im Code | Casbin, OPA | Zwei Rollen plus App-Zuordnung brauchen keine Regelmaschine | offen |
| Geheimnisse (T02, T04) | OpenBao (MPL-2.0), Client `hvac` | SOPS mit age, Infisical | Ein Container im Dev-Profil, Raft-Snapshots für die Sicherung | geprüft |
| Datenbank (T01) | PostgreSQL mit pgvector | | Reservierungen über `SELECT … FOR UPDATE` oder Advisory Locks ohne Zusatzprodukt | offen |
| Hintergrundjobs (T12, T19, T20, T27) | Procrastinate (PostgreSQL-Jobs, Cron, Sperren, Abbruch, Retry je Task) | APScheduler, Celery mit Redis | Kein Broker. Für Schreibaufträge Retries abschalten | geprüft |
| Zeitpläne mit Zeitzone (T12) | Eigene Tabelle und Tick-Job, `cronsim` und `zoneinfo` | Procrastinate-Cron | Nutzergepflegte Zeitpläne passen nicht zu festen Cron-Tasks | offen |
| Zuteilung an Runner (T11) | Eigene Tabelle mit `FOR UPDATE SKIP LOCKED` | Procrastinate | Zustandsmaschine mit Fristen und Besitz ist fachlich und nicht als Produkt verfügbar | offen |
| Robot-Stack (T03, T04, T13) | Robot Framework, robotframework-browser (Apache-2.0, Python ab 3.11, Docker-Images), RequestsLibrary, `robot.api`, Rebot, Robocop | Selenium | Dry-Run, Listener, Rebot und Secret-Typ sind vorhanden | geprüft |
| Container-Start (T04, T06) | Kleiner eigener Starter mit `docker-py` oder `podman-py` auf rootless Runtime, optional `docker-socket-proxy` | Nomad, Kubernetes, gVisor | Ein Starter mit festen Profilen erfüllt „nur der Starter hat Rechte“ | offen |
| Live-Ansicht (T04) | Live-Gateway im Runner, Chromium mit Debug-Port nur auf Loopback, Bilder per `page.screencast` (Playwright ab 1.59, geprüft) oder CDP, Portal-Fenster mit WebSocket | Rückfall: virtueller Bildschirm mit Guacamole oder Neko (Apache-2.0) | Kein Zusatzprodukt, volle Kontrolle über Rechte. Zeigt nur den Seiteninhalt, native Dialoge fehlen | Gateway offen, Playwright-Screencast geprüft |
| Aufzeichnung (T23) | Playwright `codegen` mit eigenem Übersetzer auf Browser-Library-Keywords | Chrome DevTools Recorder | Aufnahme ist fertig, nur das Mapping ist Eigenbau | offen |
| Ergebnisablage (T04, T16, T19) | Dateisystem-Volume hinter `ArtifactStore`, Verschlüsselung mit `cryptography` | Garage, SeaweedFS | Bei 100 Fällen pro Tag ist ein S3-Dienst nicht nötig | geprüft |
| Lokale Puffer (T16) | `sqlite3` der Standardbibliothek | | Kein Zusatzprodukt | offen |
| Live-Ereignisse (T04) | Server-Sent Events mit `sse-starlette`, Verteilung per PostgreSQL LISTEN/NOTIFY | WebSocket, Redis | Kein Broker. Fortsetzen über Last-Event-ID ist Eigenarbeit | offen |
| Git (T05) | `git` per Subprozess in dünner Hülle, ersatzweise `pygit2` | GitPython, Dulwich | Historie, Revert als neuer Commit und Konflikte sind mit der CLI am zuverlässigsten. Lokaler Remote ist ein Bare-Repository | offen |
| Entwurfsprüfung (T06) | Robocop, RF-Dry-Run und ein AST-Prüfer auf Basis `robot.api` und `ast` | Semgrep | Das Robot-Ökosystem liefert das meiste, der Import-Whitelist-Prüfer ist Eigenbau | offen |

## KI, Auswertung und Betrieb

| Bereich (Teilziele) | Vorschlag | Alternative | Nutzen und Risiko | Status |
|---|---|---|---|---|
| KI-Zugang (T21) | Eigene dünne Adapter hinter einer Schnittstelle `ProviderAdapter`: ein Adapter über das offizielle OpenAI-SDK mit konfigurierbarer Basis-URL für OpenAI und Amber Search, ein Adapter über das offizielle Anthropic-SDK | LiteLLM als Bibliothek oder als Proxy | Kein Zusatzprodukt. Amber Search bietet eine OpenAI-kompatible Schnittstelle mit API-Schlüssel, der Adapter unterscheidet sich nur in der Basis-URL. Fähigkeiten und Preise pflegt der Admin. Der LiteLLM-Proxy hatte im Dezember 2026 mehrere kritische Sicherheitsmeldungen | LiteLLM-Lizenz und Meldungen, Amber-Schnittstelle geprüft |
| Skills und Werkzeuge (T22) | Eigene kleine Werkzeugschleife mit strukturierter Ausgabe, Skills als Markdown in Git | PydanticAI | Skills sind Prompt plus erlaubte Werkzeuge | offen |
| MCP (T18, T25, T26) | Offizielles `mcp`-Python-SDK (FastMCP) über Streamable HTTP, Server für T26 und Client für Metabase | | Das Protokoll ist fertig, Zugangs- und Quotenlogik ist Eigenarbeit | offen |
| Reporting (T18, T19) | Metabase (AGPL) mit kuratierten PostgreSQL-Sichten und integriertem MCP-Server, der für alle Pläne verfügbar ist | Superset | Entspricht der Vorgabe. Tool-Steuerung je Gruppe nur in Pro | geprüft |
| Dokumentimport (T24) | MarkItDown, bei komplexen Layouts Docling, `atlassian-python-api` für Confluence | python-docx, Unstructured | Word und PDF werden direkt zu Markdown | offen |
| Suche und Auswirkung (T25) | PostgreSQL-Volltext plus pgvector, Embeddings lokal mit `fastembed`, Verwendungsgraph aus `robot.api` | Embeddings über einen KI-Anbieter | Lokale Embeddings halten Daten im Haus | offen |
| Benachrichtigung (T20) | `aiosmtplib`, Teams per Webhook mit `httpx`, Outbox-Tabelle plus Procrastinate, Mailpit als Dev-Postfach (SMTP, REST-API, Fehlersimulation) | | Der Versandjournal-Vertrag ist Eigenarbeit, der Transport nicht | Mailpit geprüft |
| Jira und Confluence (T28) | `httpx` oder `atlassian-python-api`, Simulator mit WireMock oder kleiner FastAPI-Anwendung | MockServer | Szenarien, Verzögerungen und Fehler sind eingebaut | offen |
| Zielsimulatoren (T01, T13) | FastAPI mit HTMX oder Jinja für die Fiori-ähnliche Oberfläche, Toxiproxy für Timeouts und Verbindungsabbrüche | OpenUI5, WireMock | Schnell gebaut, steuerbare Fehler ohne Eingriff in den Produktpfad | offen |
| MFA-Simulator (T04) | Eigener Mini-Dienst | Keycloak mit TOTP | Die Vorgabe verlangt eine isolierte Testschnittstelle | offen |
| Reverse Proxy (T01) | Caddy | Traefik | Internes TLS ohne Konfigurationsaufwand | offen |
| Logs (T30) | `structlog` mit Maskierung im Code, zentral in Loki oder VictoriaLogs | ELK | Fristen und Suche sind eingebaut, Geheimnisse werden vor dem Versand maskiert | offen |
| Überwachung (T30) | Eigener Prober mit `httpx` und Ablage in PostgreSQL, Prometheus und cAdvisor für die Runner-Auslastung | Uptime Kuma | Die Ampel mit einstellbaren Intervallen gehört zum Portal | offen |
| Sicherung (T29) | pgBackRest, restic für Dateien, OpenBao-Raft-Snapshots, `git bundle` für Repositories | WAL-G, Barman | Erfüllt RPO und Tagesprüfung mit Bordmitteln | offen |
| Lasttest (T31) | Locust für APIs, Playwright für UI-Zeiten | k6 (AGPL) | Gleiche Sprache wie der Rest | offen |
| Teststack | pytest, testcontainers-python, `time-machine`, Hypothesis, schemathesis, Playwright | | Deckt Tabellenprüfungen, Zeitgrenzen und Ausfallproben ab | offen |
| Werkzeugkette (T01) | `uv`, pnpm, ruff, pyright oder mypy, vue-tsc, ESLint, pre-commit, alle ausschließlich in Werkzeug-Containern | | Lockdateien sind inklusive, keine Installation auf dem Entwicklungsrechner | offen |

## Eigenbau bleibt nötig
Kein Produkt deckt diese Teile ab. Hier lohnt jede Vereinfachung im Entwurf mehr als ein Produktwechsel:

- Zustandsmaschine mit Startfenster, Bereitschaft und Laufdauer (T04, T11)
- Reservierung und Schreibjournal (T11, T14, T15)
- Ergebnisübernahme mit Idempotenz (T16)
- Datenregeln, Bildsperre und Geheimnisschutz vor jedem KI-Aufruf (T21)
- Live-Gateway mit Phasen- und Eingaberegeln (T04)

## Lizenzen
Metabase, Garage, Loki und Grafana sowie k6 stehen unter AGPL. Als unveränderte, getrennte Dienste ist das üblich und sollte kurz mit dem Unternehmen abgestimmt werden. Die übrigen Vorschläge stehen unter Apache-2.0, MIT, BSD oder MPL.

## Spikes
Drei Annahmen sind erst an echtem Code bestätigt:

- Anbindung des Live-Gateways an dieselbe Chromium-Instanz, die die Browser Library startet, samt Eingabeabbildung und Tabs, und ob der Screencast für den echten Anmeldefluss genügt (T04).
- Der Playwright-Codegen-Export für die Aufzeichnung (T23).
- Der Metabase-MCP-Dienstkontofluss ohne Browserinteraktion und die Sperre von nativem SQL (T08, T18).
