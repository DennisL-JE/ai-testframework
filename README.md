# Testleitstand

Lokaler Entwicklungsstand des Robot-Framework-Portals. Der [Arbeitsverlauf](.AGENTS/05-nachweise/Verlauf.md) führt offene Abnahmen. Keine Produktivfreigabe. Ausschließlich synthetische Daten verwenden.

## Installation und Start

Vorausgesetzt sind Docker mit Compose, Git und Python ab 3.9. Der erste Build lädt mehrere GB. Getestete Entwicklungsumgebung ist Docker Desktop auf Apple Silicon mit knapp 8 GiB Docker-RAM. Alle Pakete bleiben in Docker. Im Projektstamm ausführen

```sh
python3 tools/dev.py doctor
python3 tools/dev.py setup
python3 tools/dev.py check T01
python3 tools/dev.py stop M01
```

Setup startet die Entwicklungsinstanz und wartet auf alle Gesundheitsprüfungen. Die ausgegebene Adresse ist normalerweise http://127.0.0.1:8080. Bei belegtem Port verwendet die Instanz einen freien lokalen Port. Der Start ist wiederholbar. Stop erhält Daten und Schlüssel. Für Dienstprotokolle in Docker Desktop das Projekt aitf-m01 öffnen. Automatische Prüfungen verwenden je Aufruf ein neues Projekt mit eigenen Schlüsseln und Volumes und entfernen es abschließend. Testberichte erscheinen als JSON-Zeilen in der Ausgabe. Die vollständige Vorführung mit demo und verify wird erst ab M01 verfügbar.

Der lokale Betreiber darf in deploy/config.json den Titel (1 bis 60 Zeichen) und timezone (IANA) ändern. Anschließend setup wiederholen. Unbekannte Felder, falsche Zonen und andere Werte als demo und false für profile und external verhindern den Start. Nur Caddy veröffentlicht einen Port an der Loopback-Adresse. Interne Netze trennen Simulatoren, Portal und Metabase. Metabase erhält eine eigene PostgreSQL-Instanz. Die Berichtsanbindung folgt erst mit T08/T18. Die Schlüssel in ~/.aitf/aitf-m01 gehören zur jeweiligen Installation. Nur der lokale Betreiber darf den Ordner lesen. Vor Update verschlüsselt mit den Daten sichern. Keine Schlüssel in Versionsverwaltung oder Prüfprotokolle kopieren.

## Wartung und Rückkehr

Vor dem Wechsel des Quellstands Schreibzugriffe beenden und das Projekt stoppen. Alle Projektvolumes (data, metadata, git) gemeinsam über Docker Desktop exportieren, Schlüssel und bisherigen Quellstand samt Lockdateien getrennt sichern. Für Updates mit neuem Stand setup ausführen. Migrationen laufen beim Start unter einer PostgreSQL-Transaktionssperre. Nachträglich veränderte oder fehlende Migrationen verhindern den Start. Für Rückkehr Projekt stoppen, gesicherte Volumes und Schlüssel zusammen mit dem alten Quellstand wiederherstellen und setup ausführen. Nie mit einem älteren Programm auf neuerem Schema arbeiten. Wiederherstellungsprobe und Betriebsskript sind noch offen.

Für die Entwicklung liegen die Werkzeugdefinitionen in deploy. Python-Abhängigkeiten stehen mit Hashes in requirements.lock, Web-Abhängigkeiten in apps/web/pnpm-lock.yaml. Der Build erzeugt den TypeScript-Vertrag aus FastAPI. GET /openapi.json liefert die aktuelle Spezifikation. GET /api/v1/health ist öffentlich und enthält nur Version, Bereitschaft, Titel und Zone. Der Git-Bestand wird nur bei leerem Remote initialisiert. QS-A und QS-B sind ausschließlich im Simulationsnetz als qs-a und qs-b auf Port 8000 verfügbar. GET / liefert das Beispiel, ?scenario=missing entfernt die Nummer, ?scenario=error liefert HTTP 503. GET /orders/4711 auf A und /orders/8123 auf B liefern synthetische Aufträge.

## Lokale Anmeldung

Die Demo legt bei der ersten Einrichtung drei zufällige Kennwörter an. Benutzername und Dateiname in ~/.aitf/aitf-m01 stimmen überein. admin darf Konten verwalten, sap besitzt SAP, team besitzt SAP und Salesforce. Das jeweilige Kennwort nur lokal aus der Datei übernehmen. Unter „Benutzer verwalten“ können Admins zusätzliche Konten mit eigenem Passwort (mindestens zwölf Zeichen) anlegen, Rollen und Zuordnungen ändern oder sperren. Das eigene Konto ist gegen versehentliche Selbstsperre geschützt. Neue Passwörter werden nur als Argon2id-Prüfwerte gespeichert. Löschen der Startdateien setzt kein Passwort zurück.

Die Demo läuft nur auf Loopback. Sitzungen enden nach acht Stunden, Abmeldung oder Sperrung. Die API prüft pro Anfrage die aktuellen Rollen und Anwendungen. Änderungen benötigen X-Portal mit Wert 1, die Sitzung verwendet ein HttpOnly-Cookie mit SameSite Strict. Der Browser erhält keine Dienstschlüssel. Für einen späteren Netzbetrieb sind TLS und Secure-Cookies erforderlich. Der lokale Dateispeicher ist ein Entwicklungsadapter. In der Produktion ist ein dedizierter Geheimnisdienst über Vault.resolve einzubinden. Die Ausgabegrenze blockiert Binärdaten und maskiert bekannte Referenzen. Es gibt noch keinen realen KI-Ausgang.

Für Entra einen zweiten Identity-Adapter mit OIDC-Anmeldung und serverseitigem Callback einführen. Vor Umstellung jedes lokale Konto administrativ einem eindeutigen Mandanten und Objekt zuordnen, keine automatische Zuordnung nach E-Mail. Nach Prüfung von Aussteller, Zielgruppe, Signatur, Ablauf, State und Nonce nur aktive Zuordnungen zulassen. Rollen und Apps bleiben im Portal. Beim Wechsel Sitzungen widerrufen und den Passwortpfad ausschalten. Rückweg über explizite Konfigurationsänderung und erneute lokale Anmeldung. Kein automatischer Rückfall bei Providerfehlern.
