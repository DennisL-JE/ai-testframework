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

Vor dem Wechsel des Quellstands Schreibzugriffe beenden und das Projekt stoppen. Alle Projektvolumes (data, metadata, git, jobs) gemeinsam über Docker Desktop exportieren, Schlüssel und bisherigen Quellstand samt Lockdateien getrennt sichern. Für Updates mit neuem Stand setup ausführen. Migrationen laufen beim Start unter einer PostgreSQL-Transaktionssperre. Nachträglich veränderte oder fehlende Migrationen verhindern den Start. Für Rückkehr Projekt stoppen, gesicherte Volumes und Schlüssel zusammen mit dem alten Quellstand wiederherstellen und setup ausführen. Nie mit einem älteren Programm auf neuerem Schema arbeiten. Wiederherstellungsprobe und Betriebsskript sind noch offen.

Für die Entwicklung liegen die Werkzeugdefinitionen in deploy. Python-Abhängigkeiten stehen mit Hashes in requirements.lock, Web-Abhängigkeiten in apps/web/pnpm-lock.yaml. Der Build erzeugt den TypeScript-Vertrag aus FastAPI. GET /openapi.json liefert die aktuelle Spezifikation. GET /api/v1/health ist öffentlich und enthält nur Version, Bereitschaft, Titel und Zone. Der Git-Bestand wird nur bei leerem Remote initialisiert. QS-A und QS-B sind ausschließlich im Simulationsnetz als qs-a und qs-b auf Port 8000 verfügbar. GET / liefert das Beispiel, ?scenario=missing entfernt die Nummer, ?scenario=error liefert HTTP 503. GET /orders/4711 auf A und /orders/8123 auf B liefern synthetische Aufträge.

## Lokale Anmeldung

Die Demo legt bei der ersten Einrichtung drei zufällige Kennwörter an. Benutzername und Dateiname in ~/.aitf/aitf-m01 stimmen überein. admin darf Konten verwalten, sap besitzt SAP, team besitzt SAP und Salesforce. Das jeweilige Kennwort nur lokal aus der Datei übernehmen. Unter „Benutzer verwalten“ können Admins zusätzliche Konten mit eigenem Passwort (mindestens zwölf Zeichen) anlegen, Rollen und Zuordnungen ändern oder sperren. Das eigene Konto ist gegen versehentliche Selbstsperre geschützt. Neue Passwörter werden nur als Argon2id-Prüfwerte gespeichert. Löschen der Startdateien setzt kein Passwort zurück.

Die Demo läuft nur auf Loopback. Sitzungen enden nach acht Stunden, Abmeldung oder Sperrung. Die API prüft pro Anfrage die aktuellen Rollen und Anwendungen. Änderungen benötigen X-Portal mit Wert 1, die Sitzung verwendet ein HttpOnly-Cookie mit SameSite Strict. Der Browser erhält keine Dienstschlüssel. Für einen späteren Netzbetrieb sind TLS und Secure-Cookies erforderlich. Der lokale Dateispeicher ist ein Entwicklungsadapter. In der Produktion ist ein dedizierter Geheimnisdienst über Vault.resolve einzubinden. Die Ausgabegrenze blockiert Binärdaten und maskiert bekannte Referenzen. Es gibt noch keinen realen KI-Ausgang.

Für Entra einen zweiten Identity-Adapter mit OIDC-Anmeldung und serverseitigem Callback einführen. Vor Umstellung jedes lokale Konto administrativ einem eindeutigen Mandanten und Objekt zuordnen, keine automatische Zuordnung nach E-Mail. Nach Prüfung von Aussteller, Zielgruppe, Signatur, Ablauf, State und Nonce nur aktive Zuordnungen zulassen. Rollen und Apps bleiben im Portal. Beim Wechsel Sitzungen widerrufen und den Passwortpfad ausschalten. Rückweg über explizite Konfigurationsänderung und erneute lokale Anmeldung. Kein automatischer Rückfall bei Providerfehlern.

## Native Tests ohne Portal

Der Git-Remote orders.git enthält die Dateien aus examples. Die Erstinstallation übernimmt sie vollständig. Eine ältere, unveränderte T01-Installation erhält die fehlenden Ressourcen als Folgecommit. Lokale Änderungen bleiben erhalten. Zum Ausprobieren nach setup mit laufenden Simulatoren im Projektstamm

```sh
docker run --rm --network aitf-m01_simulation -v "$PWD/examples:/tests:ro" --user 1000 aitf-app:1 robot --outputdir /tmp --test "Auftrag prüfen" /tests/suites
```

Die Quelle ist schreibgeschützt. Ohne eigene Ausgabeablage entfallen die Dateien mit dem Container. Für reproduzierbare Berichte einen für UID 1000 beschreibbaren Ordner nach /out einbinden und --outputdir /out wählen. Über --variable SCENARIO:missing fehlt die Auftragsnummer absichtlich. Mit --suite Vertrieb laufen beide Auftragstests. Mit --include regressionANDapi --exclude kunden bleibt die Buchungskreisprüfung. Der Kundenadapter in resources/kunden.resource verwendet QS-B.

Das Paket packages/rf wird beim Build offline installiert. leitstand_rf.plan übersetzt Auswahlen in native Argumente. Die Modelle in contracts legen das Transportformat fest. Zusätzlich erzwingt Plan die Eindeutigkeit von Ausführungs-ID und Kombination. Vor Prozessstart als JSON persistieren. Der Zustandsvertrag in leitstand_rf.state dient der Wiedergabe gespeicherter Folgen. Eine persistente Sperre zwischen Prozessen folgt mit dem Worker. Die Quelle wird über die RF Suite API ohne Importausführung gelesen. Die JSON-Datei ordnet den Tests ihre Schritte und Sollwerte zu.

### Übergabe an das Reporting

Originale output.xml, log.html und report.html bleiben einzeln erhalten. Rebot kombiniert mehrere Ausgaben ohne Überschreiben der Einzelresultate. Nur die RF Result API bestimmt nativen Status, Tags und Zeiten. Das Manifest ergänzt Commit, Herkunft, Prüfsummen und Kennungen für das Zuordnen und Deduplizieren. Der spätere Import projiziert je Ausführung, Test-ID, Schritt-ID und Folge den nativen Status und die Dauer in bereinigte PostgreSQL-Sichten. Metabase erhält ausschließlich Leserechte an diesen Sichten. Rohdateien, Meldungen, Zugangsdaten und Freitext bleiben ausgeschlossen. Der Übergabevertrag ist noch keine angeschlossene Reporting-Datenquelle.

## Weblauf der lokalen Referenz

Über setup die lokale Instanz starten und als admin anmelden. „Ohne MFA“ wählen, „Test starten“ und „Browser live öffnen“. Ein Container liest die Nummer und bestätigt den Auftrag über die lokale REST-Auskunft. Die Browseransicht bleibt zunächst schreibgeschützt. Wer die Steuerung übernimmt, kann die Notiz im Testbrowser anklicken und Text eingeben. Der Test läuft weiter. Zurückgeben beendet die Steuerung. Der Eintrag „Manuell beeinflusst“ enthält Akteur und Zeitraum. Die Links unter dem Ergebnis laden die nativen Dateien zur lokalen Ansicht herunter. report.html und log.html im selben Ordner speichern.

Unter „MFA erforderlich“ innerhalb von 20 Sekunden „Jetzt anmelden“ und im eingeblendeten Simulator „Bestätigung simulieren“ wählen. Es werden keine echten Anmeldedaten abgefragt. Vor der Bestätigung darf kein Auftragsschritt erscheinen. Alternativ die Ansicht schließen, neu öffnen oder die Frist verstreichen lassen. „Fehlendes Feld“ löst einen Testfehler aus. Bei jedem Neustart entstehen neue IDs. Der Anker in der URL wählt die Ausführung nach dem Neuladen erneut aus.

### Aufbau und Grenzen

Der lokale Python-Einstieg startet eine eigene Docker-CLI-Brücke. Die Brücke bindet sich über docker exec an den Worker des Projekts. Der privilegierte Teil bleibt damit außerhalb der Container. Der Worker prüft die Startberechtigung, sperrt seine Warteschlange in PostgreSQL und schreibt Ereignisse und Resultate. Nur das Profil demo, die drei Szenarien und die beim Start gebundene Image-ID sind zulässig. Kein benutzerdefinierter Docker-Befehl. Jeder Aufruf verwendet ein eigenes Unterverzeichnis des Volumes jobs. Der Testcontainer hat nur diesen Ausgabeort und temporären Speicher, kein externes Netz, keine Portal- oder Datenbankzugänge und keinen Docker-Socket. Vor einer Aktualisierung laufende Tests beenden. Bei unterbrochener Brücke setup erneut aufrufen. Keine automatische Wiederholung unsicherer Aufträge.

Die mitgelieferte Suite liegt in examples/managed und wird nur nach Vergleich aller Dateien mit dem Git-Stand aufgerufen. Der Runner öffnet Chromium und den lokalen QS-Dienst. Die Browser Library verbindet sich im Suite-Setup über Loopback mit derselben Instanz. Der interne Livezugang liefert flüchtige CDP-Bilder über einen Unix-Socket, die API prüft je Abruf Sitzung, Phase und App-Rechte. Die Demo läuft ohne TLS ausschließlich lokal. Noch keine Aussage zur Eignung für echte M365-Weiterleitungen, Passkeys oder native Dialoge. Die automatische Löschung der Ergebnisdateien folgt in T19. Keine realen Daten einspielen.

## Testkatalog

„Testkatalog“ liest den Git-Entwurfszweig catalog. Der Weblauf verwendet weiter die unveränderliche Referenz auf main. Ein Admin kann den Vertriebsbereich und die Suite-Auswahl ändern, Verantwortliche zuweisen und eine Suite zwischen v1 und v2 des Auftragsbausteins umstellen. Alte Stände sind über „Version“ lesbar. „Als neue Version wiederherstellen“ erzeugt einen neuen Commit. Bei paralleler Bearbeitung meldet das Portal einen Konflikt. Vor dem erneuten Speichern neu laden und fremde Änderungen prüfen. Der Katalog ist aus dem Checkout rekonstruierbar. Der Dienst liest Tests und Imports über das Robot-Modell und führt beim Einlesen keine Testbibliotheken aus.

Der Katalogzweig hat einen eigenen Anfangscommit mit den lokalen Beispielen. Alte Demoinstallationen übernehmen beim ersten Start die Ergänzungen. Ein Wechsel der Zuständigkeit verleiht weder Start- noch Bearbeitungsrechte. Der Stand ist noch kein freigegebener Test. Ausführbare Abhängigkeiten und Testdaten gehören in den versionierten Checkout, Zugänge in den separaten Geheimnisspeicher.

## Isolierte Entwurfsprüfung

Für den aktuellen Beispiel-Checkout im Projektstamm `python3 tools/dev.py validate` ausführen. Im Testkatalog den gewünschten Commit wählen und „Entwurf prüfen“ auslösen. Der lokale Starter richtet ein eigenes Prüfprofil ein. Die Warteschlange verwendet eine unabhängige PostgreSQL-Sperre. Eine Prüfung hat eine Prüf-ID, Commit und Richtlinienstand. Sie erzeugt keine Testlauf- oder Ausführungs-ID und zählt nicht zu Ergebnissen oder Trends.

Der Container erhält nur eine schreibgeschützte Kopie der Quellverzeichnisse suites, resources und catalog. Kein Netzwerk, kein Docker-Socket und keine Zielzugänge. Der freigegebene Plattformstand enthält deploy/approved.json mit Hashes der zugelassenen Ressourcen und der Bibliotheksbindung. Änderungen an dieser Datei gehören zum vertrauenswürdigen Plattformrelease. Für unbekannte Entwürfe niemals gleichzeitig die Freigabeliste aus dem Entwurf erneuern. Die Quellen werden vor Robocop und RF auf Erweiterungen, Dateigrenzen, Symlinks, Resource-Bindungen und statisch auflösbare Aufrufe geprüft. Zugelassen sind die bekannten Auftrags- und Kundenkeywords mit Schritt-ID. Das Profil unterstützt bewusst nur diesen engen Ausschnitt der RF-Syntax. Unbekannte statische Fachwörter können im Dry-Run diagnostiziert werden, eine Freigabe erhalten sie nicht. Unabhängig vom Befund erfolgt keine Aktivierung.

Bei Erfolg meldet die CLI passed. policy steht für eine abgelehnte Quelle oder Bindung, lint für einen Robocop-Fehler, dryrun für einen Robot-Befund, error für einen technischen Abbruch. Der automatische Test prüft zusätzlich ein isoliertes QS-Netzprofil gegen die lokalen Simulatoren. Das Profil besitzt keine produktiven Zieladressen oder Geheimnisse.

### Fachansicht und Entwürfe

„Entwürfe“ öffnen und „Neu · stock“ auswählen. Das SAP-Konto kann den erwarteten Buchungskreis ändern. Ein vierstelliger Sollwert wie 2000 besteht die Strukturprüfung und scheitert im echten RF-Lauf an der simulierten Auskunft 1000. Für Kundenkennungen gilt das Format K-8123. Nach „Schritt speichern“ den Unterschied zur Basis kontrollieren, „Stand prüfen“ wählen und den geprüften Commit beim Admin einreichen. Die Schaltfläche bleibt bis zum erfolgreichen Dry-Run gesperrt. Jeder weitere Speicherstand benötigt eine neue Prüfung. Direkte RF-Bearbeitung über CodeMirror steht nur Admins zur Verfügung. Geänderte Dateien mit unklaren Schrittkennungen bleiben zur Reparatur als Entwurf erhalten. Die strukturierte Bearbeitung unterstützt die expliziten Sollargumente der beiden Prüfungsschritte. Sie erhält Kommentare und übrige Zeilen.

Migration 005 ergänzt Entwürfe, Bearbeiter und den Prüfbezug. Beim Start werden im lokalen Katalog nur die bekannten unveränderten Demo-Ressourcen des Vorgängers mit optionalen Sollargumenten neu versioniert. Zur Rückkehr Git- und Datenbanksicherung gemeinsam mit dem zugehörigen Image wiederherstellen. Die unveränderlichen Git-Referenzen unter refs/heads/edits halten auch Zwischenstände vor. Nach einem Abbruch zwischen Git-Push und Datenbankbestätigung kann eine nicht referenzierte Fassung zurückbleiben. Nur ein bestätigter Eintrag in draft ist im Portal auswählbar. Keine Git-Referenzen manuell als freigegeben behandeln.
