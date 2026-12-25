# Testleitstand

Lokaler Entwicklungsstand des Robot-Framework-Portals. Der [Arbeitsverlauf](.AGENTS/05-nachweise/Verlauf.md) führt offene Abnahmen. Keine Produktivfreigabe. Ausschließlich synthetische Daten verwenden.

## Installation und Start

Vorausgesetzt sind Docker mit Compose, Git und Python ab 3.9. Der erste Build lädt mehrere GB. Getestete Entwicklungsumgebung ist Docker Desktop auf Apple Silicon mit knapp 8 GiB Docker-RAM. Alle Pakete bleiben in Docker. Im Projektstamm ausführen

```sh
python3 tools/dev.py doctor
python3 tools/dev.py setup
python3 tools/dev.py stop M01
python3 tools/dev.py demo M08
python3 tools/dev.py authorize M08
```

Setup startet M01. Der anschließende Wechsel zu M08 richtet einen getrennten Bestand für den gesamten lokalen MVP ein. Der letzte Befehl verbindet das technische Lesekonto mit der internen Metabase-Instanz. Den Abschnitt zur Metabase-Anmeldung beachten. Für M08 heißen das Docker-Projekt aitf-m08 und der Ordner für die lokalen Kennwörter ~/.aitf/aitf-m08. Zum Beenden `python3 tools/dev.py stop M08` ausführen. Die folgenden Beispiele verwenden jeweils die ausdrücklich genannte Demokennung.

`python3 tools/dev.py check T32` prüft die gesamte MVP-Testsammlung in einem neuen Projekt. `python3 tools/dev.py verify all` prüft zusätzlich alle acht Meilensteine in getrennten Projekten. Für beide Befehle ausreichend Zeit einplanen und den Rechner wach halten. Builds und Tests nacheinander ausführen, da die Entwicklungsimages gemeinsame Namen verwenden. Im [Prüfregister](.AGENTS/05-nachweise/Kriterien.csv) sind lokale und externe Ergebnisse getrennt. Die [Fragenliste](.AGENTS/05-nachweise/Offene-Fragen.md) nennt fehlende Zugänge und Entscheidungen.

Setup startet die Entwicklungsinstanz und wartet auf alle Gesundheitsprüfungen. Die ausgegebene Adresse ist normalerweise http://127.0.0.1:8080. Bei belegtem Port verwendet die Instanz einen freien lokalen Port. Der Start ist wiederholbar. Stop erhält Daten und Schlüssel. Für Dienstprotokolle in Docker Desktop das Projekt aitf-m01 öffnen. Automatische Prüfungen verwenden je Aufruf ein neues Projekt mit eigenen Schlüsseln und Volumes und entfernen es abschließend. Testberichte erscheinen als JSON-Zeilen in der Ausgabe. Mit verify M02 werden M01 und M02 nacheinander in eigenen Projekten geprüft.

Der lokale Betreiber darf in deploy/config.json den Titel (1 bis 60 Zeichen) und timezone (IANA) ändern. Anschließend setup wiederholen. Unbekannte Felder, falsche Zonen und andere Werte als demo und false für profile und external verhindern den Start. Zwei Caddy-Dienste veröffentlichen Portal und Bericht nur auf der Loopback-Adresse. Interne Netze trennen Simulatoren, Portal und Metabase. Metabase erhält eine eigene PostgreSQL-Instanz. Die gemeinsame Sicht für Laufzustände ist angeschlossen. Die Berichte und der interne MCP-Client greifen nur lesend auf freigegebene Daten zu. Die Schlüssel in ~/.aitf/aitf-m01 gehören zur jeweiligen Installation. Nur der lokale Betreiber darf den Ordner lesen. Vor Update verschlüsselt mit den Daten sichern. Keine Schlüssel in Versionsverwaltung oder Prüfprotokolle kopieren.

## Wartung und Rückkehr

Für eine [kalte Vollsicherung und Wiederherstellung](#t29--lokale-sicherung-und-wiederherstellung) den Quellstand und die acht Datenvolumes gemeinsam sichern. Die [Anleitung zum Update](#t32--update-und-rückkehr) beschreibt die Startsperre und die manuelle Rückkehr. Nie eine ältere Anwendung auf einem neueren Datenbankschema starten.

Für die Entwicklung liegen die Werkzeugdefinitionen in deploy. Python-Abhängigkeiten stehen mit Hashes in requirements.lock, Web-Abhängigkeiten in apps/web/pnpm-lock.yaml. Der Build erzeugt den TypeScript-Vertrag aus FastAPI. GET /openapi.json liefert die aktuelle Spezifikation. GET /api/v1/health ist öffentlich und enthält nur Version, Bereitschaft, Titel und Zone. Der Git-Bestand wird nur bei leerem Remote initialisiert. QS-A und QS-B sind ausschließlich im Simulationsnetz als qs-a und qs-b auf Port 8000 verfügbar. GET / liefert das Beispiel, ?scenario=missing entfernt die Nummer, ?scenario=error liefert HTTP 503. GET /orders/4711 auf A und /orders/8123 auf B liefern synthetische Aufträge.

## Lokale Anmeldung

Die Demo legt bei der ersten Einrichtung drei zufällige Kennwörter an. Benutzername und Dateiname in ~/.aitf/aitf-m01 stimmen überein. admin darf Konten verwalten, sap besitzt SAP, team besitzt SAP und Salesforce. Das jeweilige Kennwort nur lokal aus der Datei übernehmen. Unter „Benutzer verwalten“ können Admins zusätzliche Konten mit eigenem Passwort (mindestens zwölf Zeichen) anlegen, Rollen und Zuordnungen ändern oder sperren. Das eigene Konto ist gegen versehentliche Selbstsperre geschützt. Neue Passwörter werden nur als Argon2id-Prüfwerte gespeichert. Löschen der Startdateien setzt kein Passwort zurück.

Die Demo läuft nur auf Loopback. Sitzungen enden nach acht Stunden, Abmeldung oder Sperrung. Die API prüft pro Anfrage die aktuellen Rollen und Anwendungen. Änderungen benötigen X-Portal mit Wert 1, die Sitzung verwendet ein HttpOnly-Cookie mit SameSite Strict. Der Browser erhält keine Dienstschlüssel. Für einen späteren Netzbetrieb sind TLS und Secure-Cookies erforderlich. Der lokale Dateispeicher ist ein Entwicklungsadapter. In der Produktion ist ein dedizierter Geheimnisdienst über Vault.resolve einzubinden. Die Ausgabegrenze blockiert Binärdaten und maskiert bekannte Referenzen. Es gibt noch keinen realen KI-Ausgang.

Für Entra einen zweiten Identity-Adapter mit OIDC-Anmeldung und serverseitigem Callback einführen. Vor Umstellung jedes lokale Konto administrativ einem eindeutigen Mandanten und Objekt zuordnen, keine automatische Zuordnung nach E-Mail. Nach Prüfung von Aussteller, Zielgruppe, Signatur, Ablauf, State und Nonce nur aktive Zuordnungen zulassen. Rollen und Apps bleiben im Portal. Beim Wechsel Sitzungen widerrufen und den Passwortpfad ausschalten. Rückweg über explizite Konfigurationsänderung und erneute lokale Anmeldung. Kein automatischer Rückfall bei Providerfehlern.

## Navigation, Suche und Profil

Nach der Anmeldung bleibt die Kopfleiste auf jeder Seite sichtbar. Der runde Knopf rechts öffnet „Profil“ und „Abmelden“. Im Profil stehen Benutzername, Rolle, zugeordnete Anwendungen und Zeitzone. Links führt das Hauptmenü zu Testläufen, Testkatalog und Entwürfen. Der Pfeil unten wechselt zwischen Text und Symbolen. Die Auswahl bleibt beim Seitenwechsel erhalten. Auf schmalen Bildschirmen beginnt das Menü eingeklappt.

Die Überschrift jeder Gruppe klappt die zugehörigen Einträge auf und zu. Die Auswahl bleibt beim Seitenwechsel erhalten. Für Admins stehen vier zusätzliche Gruppen zur Verfügung.

| Menügruppe | Bereiche |
| --- | --- |
| Stammdaten | Definitionen, Parameter, Benutzer und Statusbezeichnungen |
| Teststeuerung | Zeitgrenzen, Stabilität und Laufzeit, Analyseregeln |
| KI und Integration | KI-Zugänge und Verbrauch, Skills und Lesequellen, Jira und Übergaben |
| Betrieb | Erzeugte Daten, Aufbewahrungsfristen, Dienstzustand und Neustarts |

Unter „Definitionen“ die gewünschte Quelle suchen. Der kleine Pfeil am Auswahlfeld öffnet die Quelle direkt im Dialog. Zum Beispiel bei einem neuen Parameter neben „Anwendung“ die fehlende Anwendung anlegen und in Git speichern. Mit „Zurück zum Formular“ oder Escape zur bisherigen Eingabe zurückkehren und den neuen Wert auswählen. Vorgegebene Listen wie Anbieteradapter und Rollen zeigen die verfügbaren Werte und ihre Herkunft. Neue Anbieter benötigen einen Adapter, neue Rollen eine Änderung am Berechtigungskonzept.

Unter „Benutzer verwalten“ lassen sich Konten nach Name, Rolle oder Anwendung filtern, anlegen und bearbeiten. Das eigene Konto ist vor Selbstsperrung geschützt.

- Ohne Agent durchsucht „mein Prompt oder Suche“ den aktuellen Testkatalog nach Suite, Testkennung, Name, Prüfziel, Tags und Schritten. Enter oder die Lupe startet die Suche. Ein Treffer öffnet den Test im Katalog. Die Eingabe bleibt dabei im Browser. Die semantische Suche steht wie bisher im Testkatalog zur Verfügung.
- Der runde Knopf links im Eingabefeld öffnet die Agentenauswahl. „Report“ verwendet den Skill für Bericht und „Test erstellen“ den für Erstellen. Nach Erstinstallation sind beide gesperrt. In der lokalen Demo als admin das Modell text-local wie unten beschrieben prüfen und dem gewünschten Skill zuordnen. Für die Erstellung ist zusätzlich ein SAP-Zugriff erforderlich. Die Berechtigungen und das Modell werden beim Auftrag erneut geprüft.
- Bei „Report“ zum Beispiel „Fehler je Suite in den letzten 7 Tagen“ eingeben, zur Benutzerverwaltung wechseln und „Nur QS-A“ senden. Der Bericht behält den Zusammenhang. „Test erstellen“ legt einen Vorschlag an. Mit „Entwurf bearbeiten“ das Ergebnis in der geführten Prüfung öffnen. Der Prompt erteilt keine Freigabe zum Schreiben oder Starten.
- „Verlauf anzeigen“ öffnet die bisherigen Antworten des gewählten Agenten. Escape schließt die Anzeige. „Neue Unterhaltung“ entfernt den sichtbaren Verlauf. Beim Wechsel zwischen Seiten bleiben Gespräche und die noch nicht gesendeten Texte im Kopfbereich erhalten. Abmeldung oder vollständiges Neuladen leert diesen Zustand. Bereits gespeicherte Erstellungsstände bleiben im eigenen Konto verfügbar.

## Native Tests ohne Portal

Der Git-Remote orders.git enthält die Dateien aus examples. Die Erstinstallation übernimmt sie vollständig. Eine ältere, unveränderte T01-Installation erhält die fehlenden Ressourcen als Folgecommit. Lokale Änderungen bleiben erhalten. Zum Ausprobieren nach setup mit laufenden Simulatoren im Projektstamm

```sh
docker run --rm --network aitf-m01_simulation -v "$PWD/examples:/tests:ro" --user 1000 aitf-app:1 robot --outputdir /tmp --test "Auftrag prüfen" /tests/suites
```

Die Quelle ist schreibgeschützt. Ohne eigene Ausgabeablage entfallen die Dateien mit dem Container. Für reproduzierbare Berichte einen für UID 1000 beschreibbaren Ordner nach /out einbinden und --outputdir /out wählen. Über --variable SCENARIO:missing fehlt die Auftragsnummer absichtlich. Mit --suite Vertrieb laufen beide Auftragstests. Mit --include regressionANDapi --exclude kunden bleibt die Buchungskreisprüfung. Der Kundenadapter in resources/kunden.resource verwendet QS-B.

Das Paket packages/rf wird beim Build offline installiert. leitstand_rf.plan übersetzt Auswahlen in native Argumente. Die Modelle in contracts legen das Transportformat fest. Zusätzlich erzwingt Plan die Eindeutigkeit von Ausführungs-ID und Kombination. Vor Prozessstart als JSON persistieren. Der Zustandsvertrag in leitstand_rf.state dient der Wiedergabe gespeicherter Folgen. Der Worker koordiniert Ausführungen über PostgreSQL. Die Quelle wird über die RF Suite API ohne Importausführung gelesen. Die JSON-Datei ordnet den Tests ihre Schritte und Sollwerte zu.

### Übergabe an das Reporting

Originale output.xml, log.html und report.html bleiben einzeln erhalten. Rebot kombiniert mehrere Ausgaben ohne Überschreiben der Einzelresultate. Nur die RF Result API bestimmt nativen Status, Tags und Zeiten. Das Manifest ergänzt Commit, Herkunft, Prüfsummen und Kennungen für das Zuordnen und Deduplizieren. Der Import projiziert je Ausführung, Test-ID, Schritt-ID und Folge den nativen Status und die Dauer in bereinigte PostgreSQL-Sichten. Metabase erhält ausschließlich Leserechte an diesen Sichten. Rohdateien, Meldungen, Zugangsdaten und Freitext bleiben ausgeschlossen. Der erste Bericht verwendet die Sicht reporting.laeufe.

## Weblauf der lokalen Referenz

Über setup die lokale Instanz starten und als admin anmelden. „Ohne MFA“ wählen, „Test starten“ und „Browser live öffnen“. Ein Container liest die Nummer und bestätigt den Auftrag über die lokale REST-Auskunft. Die Browseransicht bleibt zunächst schreibgeschützt. Wer die Steuerung übernimmt, kann die Notiz im Testbrowser anklicken und Text eingeben. Der Test läuft weiter. Zurückgeben beendet die Steuerung. Der Eintrag „Manuell beeinflusst“ enthält Akteur und Zeitraum. Die Links unter dem Ergebnis laden die nativen Dateien zur lokalen Ansicht herunter. report.html und log.html im selben Ordner speichern.

Unter „MFA erforderlich“ innerhalb von 20 Sekunden „Jetzt anmelden“ und im eingeblendeten Simulator „Bestätigung simulieren“ wählen. Es werden keine echten Anmeldedaten abgefragt. Vor der Bestätigung darf kein Auftragsschritt erscheinen. Alternativ die Ansicht schließen, neu öffnen oder die Frist verstreichen lassen. „Fehlendes Feld“ löst einen Testfehler aus. Bei jedem Neustart entstehen neue IDs. Der Anker in der URL wählt die Ausführung nach dem Neuladen erneut aus.

### Aufbau und Grenzen

Der lokale Python-Einstieg startet eine eigene Docker-CLI-Brücke. Die Brücke bindet sich über docker exec an den Worker des Projekts. Der privilegierte Teil bleibt damit außerhalb der Container. Der Worker prüft die Startberechtigung, sperrt seine Warteschlange in PostgreSQL und schreibt Ereignisse und Resultate. Nur die Profile demo, catalog und validation und die beim Start gebundene Image-ID sind zulässig. Kein benutzerdefinierter Docker-Befehl. Jeder Aufruf verwendet ein eigenes Unterverzeichnis des Volumes jobs. Der Testcontainer hat nur diesen Ausgabeort und temporären Speicher, kein externes Netz, keine Portal- oder Datenbankzugänge und keinen Docker-Socket. Vor einer Aktualisierung laufende Tests beenden. Bei unterbrochener Brücke setup erneut aufrufen. Keine automatische Wiederholung unsicherer Aufträge.

Die mitgelieferte Suite liegt in examples/managed und wird nur nach Vergleich aller Dateien mit dem Git-Stand aufgerufen. Der Runner öffnet Chromium und den lokalen QS-Dienst. Die Browser Library verbindet sich im Suite-Setup über Loopback mit derselben Instanz. Der interne Livezugang liefert flüchtige CDP-Bilder über einen Unix-Socket, die API prüft je Abruf Sitzung, Phase und App-Rechte. Die Demo läuft ohne TLS ausschließlich lokal. Noch keine Aussage zur Eignung für echte M365-Weiterleitungen, Passkeys oder native Dialoge. Für die Löschung der Ergebnisdateien gelten die in T19 beschriebenen Fristen. Keine realen Daten einspielen.

## Testkatalog

„Testkatalog“ liest den Git-Entwurfszweig catalog. Die initiale Webreferenz kommt von main. Weitere Suites werden einzeln aus geprüften Katalogständen aktiviert. Ein Admin kann den Vertriebsbereich und die Suite-Auswahl ändern, Verantwortliche zuweisen und eine Suite zwischen v1 und v2 des Auftragsbausteins umstellen. Alte Stände sind über „Version“ lesbar. „Als neue Version wiederherstellen“ erzeugt einen neuen Commit. Bei paralleler Bearbeitung meldet das Portal einen Konflikt. Vor dem erneuten Speichern neu laden und fremde Änderungen prüfen. Der Katalog ist aus dem Checkout rekonstruierbar. Der Dienst liest Tests und Imports über das Robot-Modell und führt beim Einlesen keine Testbibliotheken aus.

Der Katalogzweig hat einen eigenen Anfangscommit mit den lokalen Beispielen. Alte Demoinstallationen übernehmen beim ersten Start die Ergänzungen. Ein Wechsel der Zuständigkeit verleiht weder Start- noch Bearbeitungsrechte. Der Stand ist noch kein freigegebener Test. Ausführbare Abhängigkeiten und Testdaten gehören in den versionierten Checkout, Zugänge in den separaten Geheimnisspeicher.

## Isolierte Entwurfsprüfung

Für den aktuellen Beispiel-Checkout im Projektstamm `python3 tools/dev.py validate` ausführen. Im Testkatalog den gewünschten Commit wählen und „Entwurf prüfen“ auslösen. Der lokale Starter richtet ein eigenes Prüfprofil ein. Die Warteschlange verwendet eine unabhängige PostgreSQL-Sperre. Eine Prüfung hat eine Prüf-ID, Commit und Richtlinienstand. Sie erzeugt keine Testlauf- oder Ausführungs-ID und zählt nicht zu Ergebnissen oder Trends.

Der Container erhält nur eine schreibgeschützte Kopie der Quellverzeichnisse suites, resources und catalog. Kein Netzwerk, kein Docker-Socket und keine Zielzugänge. Der freigegebene Plattformstand enthält deploy/approved.json mit Hashes der zugelassenen Ressourcen und der Bibliotheksbindung. Änderungen an dieser Datei gehören zum vertrauenswürdigen Plattformrelease. Für unbekannte Entwürfe niemals gleichzeitig die Freigabeliste aus dem Entwurf erneuern. Die Quellen werden vor Robocop und RF auf Erweiterungen, Dateigrenzen, Symlinks, Resource-Bindungen und statisch auflösbare Aufrufe geprüft. Zugelassen sind die bekannten Auftrags- und Kundenkeywords mit Schritt-ID. Das Profil unterstützt bewusst nur diesen engen Ausschnitt der RF-Syntax. Unbekannte statische Fachwörter können im Dry-Run diagnostiziert werden, eine Freigabe erhalten sie nicht. Unabhängig vom Befund erfolgt keine Aktivierung.

Bei Erfolg meldet die CLI passed. policy steht für eine abgelehnte Quelle oder Bindung, lint für einen Robocop-Fehler, dryrun für einen Robot-Befund, error für einen technischen Abbruch. Der automatische Test prüft zusätzlich ein isoliertes QS-Netzprofil gegen die lokalen Simulatoren. Das Profil besitzt keine produktiven Zieladressen oder Geheimnisse.

### Fachansicht und Entwürfe

„Entwürfe“ öffnen und „Neu · stock“ auswählen. Das SAP-Konto kann den erwarteten Buchungskreis ändern. Ein vierstelliger Sollwert wie 2000 besteht die Strukturprüfung und scheitert im echten RF-Lauf an der simulierten Auskunft 1000. Für Kundenkennungen gilt das Format K-8123. Nach „Schritt speichern“ den Unterschied zur Basis kontrollieren, „Stand prüfen“ wählen und den geprüften Commit beim Admin einreichen. Die Schaltfläche bleibt bis zum erfolgreichen Dry-Run gesperrt. Jeder weitere Speicherstand benötigt eine neue Prüfung. Direkte RF-Bearbeitung über CodeMirror steht nur Admins zur Verfügung. Geänderte Dateien mit unklaren Schrittkennungen bleiben zur Reparatur als Entwurf erhalten. Die strukturierte Bearbeitung unterstützt die expliziten Sollargumente der beiden Prüfungsschritte. Sie erhält Kommentare und übrige Zeilen.

Migration 005 ergänzt Entwürfe, Bearbeiter und den Prüfbezug. Beim Start werden im lokalen Katalog nur die bekannten unveränderten Demo-Ressourcen des Vorgängers mit optionalen Sollargumenten neu versioniert. Zur Rückkehr Git- und Datenbanksicherung gemeinsam mit dem zugehörigen Image wiederherstellen. Die unveränderlichen Git-Referenzen unter refs/heads/edits halten auch Zwischenstände vor. Nach einem Abbruch zwischen Git-Push und Datenbankbestätigung kann eine nicht referenzierte Fassung zurückbleiben. Nur ein bestätigter Eintrag in draft ist im Portal auswählbar. Keine Git-Referenzen manuell als freigegeben behandeln.

## Freigabe und Vorführung M02

```sh
python3 tools/dev.py verify M02
python3 tools/dev.py demo M02
```

Das erste Kommando prüft beide Meilensteine in getrennten kurzlebigen Projekten. Das zweite startet die interaktive Vorführung. Deren Konten liegen im lokalen Verzeichnis `~/.aitf/aitf-m02`. Die Instanz bleibt bis `python3 tools/dev.py stop M02` erreichbar. Für einen frischen Stand beginnt die Vorführung mit „order-demo“. Die Suite prüft die Auftragsauskunft und eine synthetische Salesforce-Kundenreferenz. Nur admin und team besitzen anfangs die nötigen Rechte für beide Anwendungen.

1. Als sap anmelden, in „Entwürfe“ einen neuen Bestandstest über „Neu · stock“ öffnen. Den Sollwert von 1000 auf 2000 ändern. Speichern, prüfen und einreichen.
2. Als admin neu anmelden und den zuletzt eingereichten Entwurf öffnen. Quelltext und Diff vergleichen, „Freigeben“ wählen und anschließend „Stand aktivieren“. Ein abgewiesener Entwurf muss erneut vorgelegt werden. Änderungen nach einer Freigabe brauchen eine neue Prüfung und Entscheidung. Admin-Entwürfe ohne Fachbeitrag sind nach erfolgreicher Prüfung direkt aktivierbar.
3. In der Laufansicht die aktive Suite stock wählen und starten. Der Test schlägt erwartungsgemäß fehl. Die Simulatorauskunft liefert 1000. Das Ergebnis enthält den aktivierten Git-Stand. Eine neue Änderung auf 1000 speichern und prüfen. Nur ein Admin kann aktivieren. Bis dahin bleiben der erste Commit und der frühere Lauf nachvollziehbar.
4. Unter „Entwürfe“ lässt sich eine aktive Fassung deaktivieren und wieder einschalten. Die Liste der Startmöglichkeiten wird beim Öffnen der Laufansicht geladen. Der Server prüft die aktuelle Aktivierung bei jeder Annahme. Eine Änderung der Statusbezeichnungen wirkt ausschließlich auf die Anzeige. Benutzer und Zuordnungen unter „Benutzer verwalten“ anpassen. Nur der weiterhin voll berechtigte Starter und Admins dürfen laufende Tests abbrechen.

Bei einem Konflikt bleibt die bisher aktivierte Version erhalten. Eine überholte Katalogbasis erfordert einen Entwurf auf dem neuen Stand. Der Portalstart fixiert den geprüften Commit und die Anwendungsrechte im Auftrag. Der Worker prüft die Zuordnung nochmals und stellt nur die festgelegte Suite aus diesem Commit bereit. Die Katalogausführung nutzt das interne Simulationsnetz. Die interaktive Browserübergabe ist bisher an die mitgelieferte Webreferenz gebunden.

### Persönlicher Berichtszugang

Der Kontodienst richtet eine lokale Metabase-Instanz ein und entfernt deren mitgelieferte Beispieldatenbank im isolierten Projekt. Nur für die Demo vorgesehene leere Volumes verwenden. Die API speichert die Kennung des Berichts „Testläufe“. Der Datenbankbenutzer reporting hat Zugriff auf die kuratierte Sicht reporting.laeufe. Sie enthält Laufkennung, Suite, Zustand, Zeit und manuellen Einfluss. Ein zweites, technisches Lesekonto ist für den internen Berichtsclient reserviert. Die Anbindung über MCP steht noch aus.

- Als admin in der Benutzerverwaltung beim gewünschten Konto „Metabase-Passwort neu setzen“ wählen. Die Zugangsdaten erscheinen einmal und können über „Ausblenden“ entfernt werden. Das neue Passwort getrennt und vertraulich an den jeweiligen Nutzer übergeben. Es ersetzt das vorherige Passwort. Kein SMTP-Dienst ist angebunden.
- Als Nutzer in der Laufansicht „Metabase-Bericht öffnen“ wählen. Das Portal zeigt die persönliche Anmeldeadresse. Im Browser führt der Link zu localhost, normalerweise auf Port 3000. Der Bericht hat eine eigene Anmeldung. Passwort nach der ersten Anmeldung über die persönlichen Einstellungen ändern. Die getestete Version erzwingt das nicht. Die einmalige Anzeige macht das Passwort nicht nach einmaliger Nutzung ungültig.
- Bei beiden Konten den Filter für Zustand setzen und die Tabelle als CSV exportieren. In Metabase separat abmelden. Der alte Link muss wieder die Anmeldung verlangen. Eine Sperrung im Portal deaktiviert auch das Metabase-Konto. Bei Fehlern des Kontodienstes den Portalstatus überprüfen und den Startbefehl wiederholen. Er gleicht die Konten erneut ab.
- Im Portal haben Admins und Fachanwender denselben Metabase-Zugriff ohne natives SQL. Auch das technische Lesekonto ist auf den Query Builder beschränkt. Die eingebaute Administratorgruppe behält systembedingt native SQL-Rechte. Nur der isolierte Kontodienst besitzt ein solches Konto. Der veröffentlichte Caddy-Zugang lässt privilegierte Sitzungen und technische Konten nicht auf die Berichts-API zugreifen. Ein Starttest prüft eine administrative SQL-Anfrage auf HTTP 403. Sein Zugang liegt im lokalen Geheimnisspeicher und wird nicht automatisch rotiert. Bei Verdacht den Dienst sperren und das Passwort in Metabase und im Geheimnisspeicher gemeinsam erneuern. Der lokale Aufbau erlaubt keine Freigabe für den produktiven Betrieb.

Migration 006 ergänzt die Freigabehistorie, aktive Fassungen, App-Bindungen und die Berichtssicht. Zum Rückweg alle vier Projektvolumes mit den passenden Geheimnissen und Images aus der Sicherung vor dem Update wiederherstellen. Weitere offene Entscheidungen stehen in den [gebündelten Fragen](.AGENTS/05-nachweise/Offene-Fragen.md).

## Umgebungen und einzelne Varianten

Unter „Stammdaten“ die Seite „Parameter verwalten“ öffnen. Über die sechs Schaltflächen direkt zu Anwendungen, Umgebungen, Zielverbindungen, Loginprofilen, Vertriebsbereichen oder Parametern wechseln. Die Zahl zeigt die Einträge je Bereich. Per Suchfeld nach Kennung, Bezeichnung oder Wert filtern. In der Liste „Details“ für Abhängigkeiten und „Bearbeiten“ für Änderungen wählen. Für neue Einträge zuerst die benötigten Bezüge wählen. Eindeutige Ziele und Anmeldewerte werden aus der Umgebung ergänzt. Jede Änderung wird nach „In Git speichern“ im Zweig settings als eigene Version gespeichert. „Zuordnung prüfen“ validiert einen Vorschlag ohne Änderung des gespeicherten Stands. Die Anzeige der abhängigen Einträge hilft vor dem Abschalten einer Anwendung oder Umgebung. Deaktivierte Bezugsobjekte verhindern neue Starts, die sie benötigen.

1. Anwendungen mit Kennung und Version pflegen. Bei Bedarf unter „Benutzer verwalten“ zuweisen. Eine Zuordnung allein erlaubt keine Anmeldung an einem Zielsystem.
2. Umgebung anlegen und lokalen Simulator auswählen. Für jede beteiligte Anwendung eine Zielverbindung und ein Loginprofil derselben Umgebung anlegen. Zu QS-A gehören qs-a, sim-A und das Signal „Testkonto QS-A“, zu QS-B entsprechend qs-b, sim-B und „Testkonto QS-B“. Die Referenzen sind Kennungen für die synthetische Anmeldung. Der Simulator fordert keine externen Anmeldedaten an. Die Prüfungen erzwingen getrennte Ziele und Referenzen. Das gewählte Demoszenario steuert, ob eine Bestätigung verlangt wird.
3. Zuordnung für Buchungskreis und vollständigen Vertriebsbereich hinterlegen. Die Felder Verkaufsorganisation, Vertriebsweg und Sparte bleiben Zeichenketten. Referenzdaten für Kunde, Produkt und Auftrag getrennt angeben. Die Fachparameter enthalten nur nicht vertrauliche Festwerte.
4. In der Laufansicht zuerst die Umgebung auswählen. Per Kennung oder Bezeichnung suchen. Bei genau einem Treffer wird der Vertriebsbereich vorausgewählt. Der MVP verwendet eine Kombination je Start. Die Beispiele wählen zu 1000 in QS-A den Bereich 1100 / 01 / 00 mit Auftrag 4711 und in QS-B den Bereich 2000 / 02 / 00 mit Auftrag 8123.
5. Die Anzeige nennt Parameterstand, Kunde und Produkt. Ein in der Zwischenzeit geänderter Git-Stand erfordert ein erneutes Laden. Die einmal angenommenen Werte bleiben im Laufplan erhalten. Nur aktuelle Kontorechte erlauben den Start und die Steuerung.

Robot erhält COMPANY, ORGANIZATION, CHANNEL und DIVISION als getrennte Variablen. Die weiteren Variablen NUMBER, CUSTOMER, PRODUCT und TARGET stammen aus derselben Zuordnung. Nicht vertrauliche Fachparameter erhalten das Präfix PARAM_. Das Modul leitstand_rf.variants validiert mit derselben Logik die Konfigurationsdatei, ihre Commit-ID, die gewählte Kombination als JSON und die Liste der Anwendungen. Der CLI-Aufruf läuft im Anwendungsimage.

```sh
docker run --rm --network none aitf-app:1 python -m leitstand_rf.variants examples/settings.json "$(git rev-parse HEAD)" '{"environment":"QS-B","company":"1000","organization":"2000","channel":"02","division":"00"}' SAP Salesforce
```

Die Offline-Probe bezieht sich auf die Beispiele des gebauten Images. Für eine Portalversion die Datei settings.json aus dem konkreten settings-Commit verwenden. Migration 007 ergänzt Parameterbezug und Startauswahl und ersetzt die feste Anwendungsmenge durch die Git-Zuordnung. Vor Aktualisierung alle laufenden Aufträge abschließen. Bereits aktivierte Fassungen bleiben an ihren Commit gebunden. Alte Demo-Definitionen mit fester Nummer sind nur für QS-A geeignet. Für die Vorführung der neuen Referenz ein frisches Meilensteinprojekt verwenden. Rückweg über gemeinsamen Stand von Git, Datenbanken und Ausgabevolumes.

## Scopes und Datenübergabe

In der Laufansicht eine gültige Variante auswählen und „Scopes und Datenübergabe“ öffnen. Das Beispiel „Auftragsprüfung“ erfordert SAP und Salesforce. Als team mit „Scope starten“ auslösen. Im MVP laufen alle Suites nacheinander. Die Auftragsprüfung wartet auf die gelesene Auftragsnummer, die Stammdatenprüfung hat keinen Vorgänger. In der Detailansicht zwischen den Ausführungen wechseln und die Quell-ID der Eingabe NUMBER prüfen. In QS-A wird 4711 und in QS-B 8123 erwartet. Für den zweiten Vergleich einen neuen Lauf starten.

Als Admin einen Scope erstellen oder anpassen. Suites markieren, pro Suite die Vorgänger wählen und bei Bedarf NUMBER oder CUSTOMER als Eingabe markieren. Eigene Daten stammen aus der gewählten Zuordnung. Bei bevorzugter Übernahme wird bei fehlendem Wert der eigene verwendet. Bei erforderlicher Übernahme blockiert ein fehlender Wert die Folgesuite. Eine gescheiterte Quelle blockiert sie bei allen drei Regeln. Bei mehreren passenden Ausgaben Quelle und Feld auswählen. Die Vorschläge des Vertrags leitstand_rf.scopes.Suggestions müssen dieselbe Prüfung durchlaufen. „Scope in Git speichern“ erzeugt eine Revision im Zweig scopes. Bei Konflikt oder Zyklus bleibt der alte Stand gültig. Neu laden verwirft lokale Änderungen.

„Pflichtwert fehlt“ simuliert eine erfolgreiche Quelle ohne Ausgabe. „Auftragsnummer fehlt im Browser“ lässt den Lesetest selbst scheitern. Beide Fälle müssen die Folgesuite mit Ursache und ohne Robot-Ergebnis anzeigen. Die Stammdatenprüfung bleibt unabhängig.

Migration 008 ergänzt Scope-Pläne, Ursachen, Ausgaben und Eingabebeziehungen. Der Start ergänzt den Zweig scopes, falls er fehlt. Eine bekannte unveränderte Referenz wird auf main versioniert erweitert. Bei bereits aktivierten Altständen vor der Verwendung der Übergaben die freigegebenen Fassungen prüfen. Für die Demo ein frisches Projekt nutzen. Für die Rückkehr auf den Vorgänger die vor dem Update gesicherten Datenbanken, Git und Ausgaben mit den zugehörigen Images und Geheimnissen gemeinsam wiederherstellen.

## Startfenster und Prozessgrenzen

Unter „Teststeuerung“ können Admins über „Zeitgrenzen verwalten“ die Werte für manuelle Starts und Proben getrennt ändern. Die Angaben sind ganze Sekunden. Der Start speichert eine Kopie der Profilversion. Bereits angenommene Aufträge behalten ihre Grenzen. Für den lokalen Betrieb sind die maximalen Eingaben auf sieben Tage für Start und Laufdauer sowie einen Tag für die Anmeldung begrenzt.

- Das Startfenster beträgt standardmäßig 1.800 Sekunden. Bei unabhängigen Suites beginnt es mit Annahme des Auftrags. Bei abhängigen Suites beginnt es nach ihrem letzten erfolgreichen Vorgänger. Start nur vor dem angezeigten Endzeitpunkt. Bei vollständigem Fristablauf vor dem ersten Start wird der ganze Plan als verpasst ausgewiesen.
- Jeder reguläre Start nutzt dieselbe serielle Warteschlange. Statische Prüfung und Dry-Run haben einen getrennten Worker. Ein Robot-Prozess führt eine ganze Suite aus. Bei einem Fehler beendet Robot den Aufruf nach dem Test, führt Teardowns aus und kennzeichnet die übrigen Fälle mit robot:exit. Eine unabhängige Suite darf anschließend starten.
- Die Laufdauergrenze beträgt standardmäßig 7.200 Sekunden je Prozess. Die Zeit für die interaktive Anmeldung zählt separat. Die kürzere Anmeldefrist aus Startprofil und Loginprofil gilt. Für die lokalen Loginprofile sind 20 Sekunden eingestellt. Beim Ablaufen der Laufdauergrenze sendet der Runner SIGINT an Robot. Nach vier Sekunden folgt bei Bedarf SIGTERM, zwei Sekunden später SIGKILL. Ohne RF-Datei erscheint nur der technische Abbruch. Verfügbare native Ergebnisse bleiben einsehbar.
- „Abbrechen“ betrifft die ausgewählte Ausführung. Eine davon abhängige Suite bleibt blockiert. „Gesamten Lauf abbrechen“ beendet alle noch offenen Einträge. Die Anwendung prüft die aktuelle Berechtigung auch beim Abbruch.
- „Suite neu starten“ startet die gesamte Einzelprüfung mit eigener Auswahl. „Scope neu starten“ wiederholt den gesamten Scope einschließlich der Datenquellen. Das Portal vergibt neue Kennungen. Die Simulation des Fehlers bleibt ausgewählt. Für einen anderen Ablauf eine neue Auswahl treffen. Nach Änderung der Scope- oder Parameterfassung den neuen Stand prüfen und erneut über die Auswahl starten.

Migration 009 ergänzt die Startprofile und protokolliert pro Ausführung Annahme, frühesten Zeitpunkt, Frist, Prozessstart und Zeitgrenzen. Vor dem Wechsel alle Aufträge abschließen. Die Rückkehr erfolgt aus der Sicherung vor dem Wechsel mitsamt den passenden Git-, Datenbank- und Ausgabeständen. Die erweiterte Leseprüfung mit drei Testfällen ist im frischen Demo-Projekt enthalten. Eine schon aktive Freigabe wird durch das Update nicht überschrieben.

## Einzelne Robot-Suite direkt aus Git

Aus dem Projektstamm zuerst mit `python3 tools/dev.py setup` die lokalen Images erstellen. Für die folgenden Aufrufe genügen danach der Git-Stand und das Anwendungsimage. Die CLI verwendet weder Portalzugänge noch die Verwaltungsdatenbank. Ein eigener Container ohne Netzwerkzugang startet den lokalen Simulator über die Loopback-Adresse und ruft die Robot-CLI auf. Die Anmeldung ist ausschließlich simuliert. Der Starter bindet keine Volumes des Portals ein.

```sh
python3 tools/robot_cli.py order-read
python3 tools/robot_cli.py order-demo --area Auswahl-B
python3 tools/robot_cli.py stock
python3 tools/robot_cli.py sales-orders
python3 tools/robot_cli.py customers
```

Die CLI liest standardmäßig HEAD. Nur eingecheckte Änderungen sind sichtbar. Mit `--repository` ein lokales Repository und mit `--ref` den Branch, Tag oder Commit angeben. Erwartet wird die Struktur von examples, entweder im Unterordner examples oder direkt im Stamm der gewählten Git-Fassung. Benötigt werden catalog, suites, resources, managed und settings.json. Ressourcen und die Browserreferenzen müssen zum Prüfprofil des gebauten Images passen. Die Zuordnung stammt aus derselben Git-Version. Ohne explizites `--area` nutzt customers Auswahl-B, die anderen Beispiele Auswahl-A.

Pro Aufruf entsteht unter .local/robot-cli ein eigener Ordner mit plan.json, manifest.json, output.xml, log.html und report.html. Der Befehl zeigt den Pfad an. Rückgabewert 0 bedeutet erfolgreich, 1 bedeutet ein natives Ergebnis ohne PASS und 2 steht für einen technischen Abbruch. Der CLI-Bestand liegt außerhalb der Portalverwaltung. Nur synthetische Daten verwenden, Belegordner zugriffsgeschützt aufbewahren und spätestens zum Ablaufdatum im Manifest löschen. Bei einer Rückkehr auf den vorherigen Stand dieselbe Image- und Git-Fassung wie vor dem Update verwenden. T12 ändert das Datenbankschema nicht.

Automatische Auslöser, Übernahme von CI-Ergebnissen und die Koordination eines ganzen Scopes über unabhängige Pipelines gehören zum Vollausbau. Für den MVP startet das Portal Scopes manuell. Die CLI führt jeweils eine vollständige Suite aus.

## Fachliche Prüfschritte

In der Auftragsprüfung testet S01 die sichtbare Nummer in der Detailansicht. „Folgefenster fehlt“ belässt den Browser ohne Fehlertext auf der Ausgangsseite. „Nummer ist leer“ liefert das Feld ohne Inhalt und „Sichtbare Fehlermeldung“ zeigt trotz richtiger Nummer eine Fehlermeldung. In allen drei Fällen muss S01 scheitern, S02 darf keine Abfrage absenden.

S02 übergibt die gelesene Nummer aus S01 an die lokale CPI-Simulation. Der Schritt vergleicht die Antwort mit Nummer, Buchungskreis und Kunde und prüft den Kundenbezug über die lokale Salesforce-Auskunft. „REST meldet anderen Auftrag“ liefert HTTP 200 mit einer abweichenden Auftragsnummer und muss scheitern. Ein reiner REST-Schritt wie die Bestandsprüfung kommt ohne zusätzliches Browserfenster aus.

Unter dem nativen Teststatus zeigt die Laufansicht die Schritt-ID und die Erwartung aus der Git-Fassung. Bei übernommenen Auftragsnummern werden Quelle und Wert angezeigt. „Gesamt“ entspricht der Dauer des Robot-Keywords einschließlich Pausen. „Reaktion“ zeigt bei Erfolg die Zeit von der Browseraktion bis zum Lesen des Feldes, bei reinen Leseprüfungen die Lesedauer. Bei REST ist es die Summe der beteiligten Anfragezeiten einschließlich der Antworten. Künstliche Sleep-Pausen zählen nicht mit. Fehlt der positive Nachweis, bleibt die Reaktionszeit leer. Alte Ergebnisse werden nicht nachträglich um Messungen ergänzt.

Die Felder werden im bestehenden Ergebnissatz gespeichert. Beim Update wird nur eine bekannte unveränderte Beispielversion in Git ergänzt. Alte Freigaben bleiben bestehen. Vor Rückkehr auf den vorherigen Stand die zugehörige Sicherung wiederherstellen. Die lokalen Ziele verwenden synthetische Daten und haben keine Verbindung zum Firmennetz.

## Lokale Buchung und Schreibjournal

Mit dem Konto team oder admin in der Laufansicht die aktive Suite order-create auswählen. Die Buchungssimulation ist auf die internen Ziele QS-A und QS-B begrenzt. Eine Bestellreferenz gilt für genau eine fachliche Schreibabsicht. Der Start speichert Ziel, Aktion, Referenz und Prüfquelle in PostgreSQL vor der Zuteilung. Die freigegebene Robot-Suite fragt zuerst die Prüfquelle AuftragNachReferenz ab. Der lokale Dienst speichert die Wirkung in einem eigenen, dauerhaften SQLite-Bestand je Umgebung. Er ist kein Anschluss an einen echten SAP- oder Salesforce-Dienst.

1. „Antwortverlust nach Buchung“ wählen und „Test starten“. Die simulierte Buchung ist beim Ziel angekommen, der Aufrufer sieht einen Gateway-Timeout. Im Schreibjournal die Bestätigung und die Anzahl der Versandversuche prüfen.
2. „Suite neu starten“ wählen. Die Ausführungsnummer wechselt, die Referenz bleibt gleich. Die Prüfung erkennt die bestätigte Buchung und verhindert einen zweiten Versand. Der neue Test meldet den Konflikt, da er eine neue Anlage prüfen soll.
3. „Wirkung bleibt unklar“ oder „Verspätete Bestätigung“ wählen. Bei letzterer ist die Buchung nach 30 Sekunden über die Prüfquelle sichtbar. Solange die Wirkung unklar ist, bleibt das Schreiben gesperrt. Auch ein fachlich abgelehnter Vorgang wird nicht wiederholt.
4. Bei „Endgültig nicht ausgeführt“ bestätigt der Simulator den ersten Versand als wirkungslos. Nur ein ausdrücklich gestarteter vollständiger Neustart darf nach erneuter Prüfung buchen. Es gibt keine automatische Wiederholung. „Test starten“ erzeugt für einen neuen Vorgang eine eigene Referenz.

Das Journal enthält die fachlichen Kennungen und das Prüfergebnis. Die aktuell gültige Wirkung wird bei jedem Neustart beim lokalen Ziel abgefragt. Die Angaben im abgeschlossenen Lauf beziehen sich auf den dortigen Prüfzeitpunkt. Auch ein neuer CLI-Aufruf von order-create verwendet ausschließlich seinen kurzlebigen lokalen Simulator und erzeugt einen eigenen Vorgang. Eine gemeinsame Buchungsverwaltung zwischen CLI und Portal wird nicht unterstützt.

Migration 010 ergänzt Schreibabsicht und Journal. Beim Start kommt das Volume simulation_data hinzu. Es gehört bei Sicherung und Wiederherstellung zum selben Stand wie Git, Ausgaben und beide Datenbanken. Vor der Rückkehr auf einen älteren Stand die Verarbeitung stoppen und alle Bestände sichern. Einen unklaren Zustand niemals durch Löschen des Journals oder des Zielbestands auflösen.

## Manuelle Bereinigung und Proben

„Fehler nach Buchung“ ausführen. Unter „Erzeugte Daten“ sehen Administratoren die angelegten Objekte beider Anwendungssimulatoren samt Umgebung, Kennung, Lauf und Ausführung. Auch nach verlorener Antwort oder Folgefehler bleiben die Objekte im Zielbestand. Das Portal liest die tatsächlichen Objektkennungen beim Abschluss und zusätzlich alle zehn Sekunden nach. Ein fachlicher Fehler ist kein Beleg für ausgebliebene Wirkungen. Bei einem ausgefallenen Ziel spätere Einträge abwarten und offene Schreibvorgänge über die Prüfquelle klären.

Erst nach der manuellen Bereinigung außerhalb des Portals das passende Objekt suchen, „Als bereinigt markieren“ und „Bereinigung bestätigen“ wählen. „Nur offene Einträge“ abschalten, um Akteur und Zeitpunkt zu sehen. Das Portal löscht keine Zielobjekte. Die zwei simulierten Anwendungen legen je ein eigenes Objekt im gemeinsamen lokalen SQLite-Bestand der Umgebung an. Getrennte echte QS-Anschlüsse sind offen.

Unter „Entwürfe“ die Bestandsprüfung ändern, speichern und „Stand prüfen“ wählen. Nach bestandener statischer Prüfung im Bereich „Lesende Probe“ eine Testumgebung auswählen. Warnung beachten und „Probe starten“. Der Simulator liefert für den Buchungskreis 1000. Bei einem abweichenden Sollwert ist ein fachlicher Fehlschlag zu erwarten. Die Probe erhält eigene Kennungen und teilt ihre Warteschlange mit den Entwurfsprüfungen. Die unveränderten RF-Dateien bleiben nach dem Entfernen des Containers über die Laufansicht verfügbar. Das Portal kennzeichnet Proben und schließt sie vom regulären Bericht aus. Schreibende Proben sind hier gesperrt.

Migration 011 ergänzt das Objektverzeichnis und die Bindung zwischen Probe und geprüftem Entwurf. Beim ersten Start übernimmt der lokale Simulator frühere bestätigte Buchungen. Für die Rückkehr alle Dienste stoppen und den zusammengehörigen Sicherungssatz vor Migration 011 inklusive simulation_data wiederherstellen. Spätere Buchungen und Markierungen vor einem Rücksprung separat sichern und abgleichen.

## Ausfallprobe im Wegwerfprojekt

`python3 tools/dev.py check T16` erzeugt ein eigenes Prüfprojekt. Während der simulierten MFA-Anmeldung beendet die Prüfsteuerung genau einen RF-Container dieses Projekts. Die Kennung stammt aus der laufenden Ausführung. Nur das Testprogramm erhält Zugriff auf das kurzlebige Signalverzeichnis. Der Runner hat keinen Docker-Zugang. Beim Lesen des Ergebnisses ohne Abschluss zeigt der Bericht „Runner-Verbindung verloren“. Die Steuerungsrechte enden, die abhängige Ausführung wird blockiert. Der unabhängige Zweig bleibt ausführbar. Ein Neustart aus dem Portal erzeugt neue Kennungen.

Bei Ausfall des Starters die laufenden Container des betroffenen Projekts und noch offene Schreibabsichten kontrollieren. Den betroffenen Runner beenden, bevor die Warteschlange wieder aktiviert wird. Beim Wiederstart der zuständigen Warteschlange werden verwaiste laufende Einträge technisch abgebrochen. Keine automatische Wiederholung. Der deaktivierte lokale Adapter für Quellvorschläge meldet 503. Die serielle Ausführung benötigt keinen KI-Dienst. DB-Puffer, CI-Import und automatische Wiederzustellung gehören zum Vollausbau. Keine zusätzliche SQL-Migration in T16. Für die Rückkehr auf T15 Dienste anhalten und das vorherige Image und Starterprogramm gemeinsam verwenden.

## Prozessbericht

Den Scope „Auftragsprüfung“ mit „Auftragsnummer fehlt im Browser“ starten. Die erste Prüfung scheitert, zwei weitere tragen das native Tag robot:exit. Im Prozessbericht ist eine eigenständige Ursache verlinkt. Die blockierte Folgesuite hat kein RF-Ergebnis. Der unabhängige Zweig erhält seinen eigenen Status. Ein endgültiger Testfehler hat Vorrang. Ohne fachlichen Versuch lautet das Ergebnis „Nicht ausgeführt“. Bestehen Prüflücken nach einem fachlichen Versuch, lautet es „Unvollständig“. Erst wenn alle Pflichtprüfungen bestanden sind, ist der Lauf erfolgreich.

Gemeinsame Setup- und Teardown-Fehler werden über die RF-Suite und den Ausführungsschlüssel zusammengeführt. Die native Ergebnisdatei bleibt unverändert. Die Gruppierung ergänzt das gespeicherte JSON neuer Ergebnisse ohne Schemawechsel. Bei älteren Ergebnissen ohne diese Zuordnung bleibt der Ursachenzähler offen. Beim Rückweg auf T16 bleiben die ergänzenden Felder erhalten.

## Metabase-Dashboards und interner Berichtszugang

Die Laufansicht verlinkt die vier Dashboards „Laufübersicht“, „Schrittzeiten“, „Teststabilität“ und „Ausführungsdiagnose“. Mit dem persönlichen Metabase-Konto anmelden. Die Fragen verwenden ausschließlich kuratierte Sichten. Der Standardexport kann über die jeweilige Frage als CSV heruntergeladen werden. Die Übersicht enthält den UTC-Zeitpunkt zusätzlich im ISO-Format mit Offset. Im Portal gilt die konfigurierte IANA-Zone. Die Ausführungskennung stellt die Verbindung zum authentifizierten Portal her.

Bei „Stabilität und Laufzeit bewerten“ das Fenster für die Instabilität auf drei oder fünf setzen. Verglichen werden gleiche Suite, Variante, Testversion, Anwendungen mit Version, Test, Schritt und Aufruf. Die Ampel verwendet stets die fünf letzten erfolgreichen Vergleichswerte und deren Median. Unter fünf Werten bleibt sie grau, ein fachlicher Timeout hat Vorrang. Die Testzeit enthält keine vorgelagerte Anmeldung. Bei überlappenden menschlichen Wartezeiten wird nur die Vereinigung abgezogen. Die native Robot-Dauer bleibt erhalten.

### Technisches Lesekonto im lokalen Simulator

Die menschliche Metabase-Nutzung und der MCP-Client haben getrennte Anmeldungen. Nur der Betreiber des lokalen Docker-Projekts richtet das technische Konto ein. Nach Start von M05 mit `python3 tools/dev.py authorize M05` die einmalige Zustimmung für den lokalen Simulator auslösen. Dieser Befehl meldet ausschließlich das synthetische technische Konto im abgeschotteten Browser an und bestätigt die angezeigten Leserechte. Für fremde oder produktive Instanzen ist die Automatisierung gesperrt zu halten. Der Zugang zum lokalen Docker-Daemon entspricht hier der Betreiberberechtigung.

Der Backend-Client verwendet den [Metabase-MCP-Server](https://www.metabase.com/docs/latest/ai/mcp) über Streamable HTTP und den nur im Compose-Netz erreichbaren TLS-Port 8443. Das Trust-Volume enthält das öffentliche CA-Zertifikat. Die Erstautorisierung verwendet den internen Login im Testnetz, PKCE und einen kurzlebigen Loopback-Empfänger. Der Zugriffstoken bleibt im Arbeitsspeicher. Im privaten Volume report_secrets liegt die erneuerbare Berechtigung, getrennt von Testartefakten und Git. Bei einer Wiederherstellung neu autorisieren. Bei einem Widerruf bleibt die manuelle Berichtsfunktion verfügbar. Das Portal darf in diesem Fall keine direkte Ersatzabfrage an die Datenbank stellen.

Die Leseschnittstelle akzeptiert nur die vier Namen uebersicht, laufzeiten, stabilitaet und diagnose unter POST /api/v1/reports/saved/{name}. Für uebersicht und diagnose kann der Filter state übergeben werden. Der interne Client begrenzt auf 50 Zeilen, lehnt freie Abfragen, SQL und Schreibwerkzeuge ab und fragt die freigegebene Frage neu ab. Portalnutzer und Bericht werden im Audit dokumentiert. Diese Schnittstelle liefert Daten für die spätere Dialogfunktion. Die Metabase-Kopplung selbst nutzt kein Sprachmodell.

Migration 012 ergänzt die Berichtsgrenzen, Laufurteile und Verweise auf Dashboard und Frage. Für die Rückkehr müssen beide Datenbanken und das alte Image zum selben Sicherungszeitpunkt gehören. Der Probe- und der reguläre Warteschlangendienst dürfen dabei nicht laufen. Ältere Läufe ohne strukturierte Ursachen erhalten keine nachträglich geschätzte Bewertung.

## Aufbewahrung und Rücksicherung

Unter „Aufbewahrungsfristen“ kann der Admin die Fristen je Datenart anpassen. Bei zusammen gespeicherten Rohbelegen gilt die kürzeste betroffene Frist. Maßgeblich für den Zugriff ist die Frist in PostgreSQL ab Laufende. Eine Verlängerung reaktiviert keine bereits abgelaufenen Belege. Die Anwendung zeigt abgelaufene Belege an und verweigert den Download. Der Dienst retention prüft alle fünf Minuten, ob der tägliche Durchgang fällig ist. Letzten Abschluss und gelöschte Belegsätze kontrollieren. Ungeklärte Schreibvorgänge und noch zu bereinigende Datensätze bleiben geschützt.

Nach einer Rücksicherung erst PostgreSQL mit Migration 013 und die passenden Volumes bereitstellen. **Vor dem Öffnen der Zugänge** im Projektstamm bei gestoppten Arbeitern, Portal und Berichten für M05 ausführen.

```sh
VAULT="$HOME/.aitf/aitf-m05" docker compose -p aitf-m05 -f deploy/compose.yaml run -T --rm --no-deps retention python -m apps.worker.retention --restore
```

Nur bei Exit 0 Dienste starten. Bei einem Fehler Zugänge geschlossen halten, Dateirechte und Datenbank prüfen und erneut ausführen. Der erzwungene Durchlauf beseitigt auch aus Sicherungen zurückgekehrte Rohbelege. Die Löschung ist endgültig. Eine Rückkehr zum vorherigen Programmstand erfordert eine passende Sicherung und die Anwendung derselben Löschfristen vor Wiederfreigabe. Externe Sicherungsmedien und die Daten im Zielsystem verwaltet der Betreiber gesondert.

## Zentraler KI-Zugang im lokalen Profil

„Stammdaten“ → „Definitionen“ → „Geheimnisreferenzen“ oder den Pfeil am Feld „Geheimnisreferenz“ öffnen. Einen eindeutigen Namen mit bis zu 40 Zeichen anlegen. Zulässig sind Buchstaben ohne Umlaute, Ziffern, Unterstrich und Bindestrich mit einem Buchstaben am Anfang. Der Name verweist auf den Modellsimulator (model_key) oder auf ein simuliertes Login (sim-A oder sim-B). Jede Liste zeigt nur die passenden Namen. Die Namen werden im Zweig settings versioniert. Keine Schlüssel oder Passwörter eingeben. Ein neuer Name für eine bestehende Quelle legt kein neues Geheimnis an.

Im Menü „KI und Integration“ findet der Admin unter „KI-Zugänge und Verbrauch“ die Übermittlungsregeln und Modellversionen. Beim ersten Start ist der Bildversand gesperrt. Zusätzliche Feldnamen, etwa „Anschrift, Telefon“, werden in strukturierten Daten unabhängig von der Schreibweise auch in verschachtelten Objekten geschützt. Geheimnisfelder, registrierte Geheimnisse und Binärdaten werden generell unterdrückt. Anmeldedaten dürfen nie als Geschäftsdaten erfasst werden. Für unstrukturierte, unbekannte Kennwörter ohne Kennzeichnung kann eine automatische Erkennung keine Garantie geben. Die Bildquelle für den Live-Browser ist auf die positiv bestätigte Demoansicht ohne manuelle Übernahme begrenzt.

1. „Labor“ und text-local verwenden. Anbieter wählen, Zugang versionieren, „Verbindung prüfen“ ausführen. In „Zuordnung je Skill“ ein Häkchen in der Spalte des geprüften Zugangs setzen. Der Wechsel zu einem anderen Zugang ersetzt die bisherige Zuordnung sofort. Abwählen sperrt den Skill. Für Bildskills sind nur Zugänge mit bestandener Bildprüfung verfügbar. Es gibt keine vorausgewählte Verbindung. Eine neue Version desselben Namens sperrt die alte Zuordnung für neue Aufträge bis zur erneuten Prüfung und Zuordnung.
2. Für eine Bildprobe in der lokalen Simulation den globalen Bildversand erlauben, vision-local mit „Modell erkennt Bilder“ speichern und testen. Der Test schickt ein lokal erzeugtes blaues Quadrat. Bei gesperrtem Bildversand entfällt dieser Versand, der Fähigkeitstest bleibt dann unvollständig. Das Feld „Modell erkennt Bilder“ beschreibt nur die Fähigkeit. Der globale Schalter wird vor jedem einzelnen Versuch neu gelesen.
3. Zum Vergleich search-local testen. Der Simulator führt es in der Liste, lehnt aber die Textgenerierung ab. Mit „Ausfall simulieren“ scheitern auch bereits zugeordnete Modellanfragen. „Simulator einschalten“ stellt die Simulation wieder her. Die Robot-Warteschlange benötigt keine KI.
4. „Zahlen aktualisieren“ lädt die Statistik je Anbieter, Modell und Skill. Gezählt werden Aufrufversuche einschließlich technischer Fehler. Eingabegrenze in Byte, Ausgabegrenze in Token, Preise in Euro pro Million Token. Ohne beide Preise oder bei fehlenden Nutzungswerten erscheinen keine geschätzten Gesamtkosten. Die optionale Kostenbegrenzung prüft vor dem Versand konservativ die Eingabegröße und die maximale Ausgabe mit allen bisherigen Versuchen. Diese Modellrechnung ist ausschließlich für den Simulator geprüft.

API-Endpunkt und Modellkennung sind Textfelder. Eine vollständige HTTP- oder HTTPS-Adresse ohne Zugangsdaten, Abfrage oder Fragment verwenden. Reservierte .invalid-Adressen sind unzulässig. Modellkennungen wie team/modell:2026.12 sind möglich. Beim Öffnen erscheint der zuletzt gespeicherte Zugang. „Laden“ holt die aktuelle Version eines anderen Zugangs ins Formular. Individuelle Endpunkte lassen sich versionieren. Die lokale Demo kennzeichnet sie mit „Nur gespeichert“ und blockiert Verbindungstests und Zuordnungen. Ausschließlich die Simulatoradressen sind für Aufrufe freigegeben.

Die bestehende Datenbank bleibt unverändert. Vor der Rückkehr zu einer früheren Anwendung den passenden Git-Stand von settings und die gesicherten Modellkonfigurationen gemeinsam wiederherstellen. Frühere Versionen kennen freie Modelladressen und optionale Referenznamen in settings.json nicht.

Der Adapter verwendet das [OpenAI-Python-SDK](https://github.com/openai/openai-python) 3.74.1 mit festem Ziel und deaktivierten SDK-Wiederholungen. Die lokalen Verträge bilden GET /models und POST /chat/completions ab. Das Profil OpenAI verwendet /v1, [Amber Search ohne Werkzeuge](https://developers.ambersearch.de/api-reference/openai/introduction) verwendet /api/beta/openai/v1. Beide erreichen ausschließlich den internen Dienst model. Die lokale Referenz model_key liegt beim Projekt im Geheimnisspeicher. Keine echten Schlüssel eintragen. Nur isolierte Prüfprojekte halten die letzten 32 synthetischen Nachrichten für den Vertragstest im Speicher. Sie sind dort mit Testschlüssel zwei Minuten abrufbar. Keine Browserfreigabe des Modellservers. Reale Mandanten, Preise, Endpunkte, Modellfähigkeiten und Netzfreigaben sind offen.

Migration 014 ergänzt die Feldregeln, versionierte Zugänge und Zuordnungen, Auftragsbindung und Nutzungsstatistik. Die Bereinigung folgt der Nutzungsfrist. Vor dem Wechsel Datenbank und Git sichern. Bei Rückkehr Dienste stoppen, vorheriges Image und passende Sicherung gemeinsam zurückspielen. Lokale Modelltests erzeugen keine kostenpflichtigen Aufrufe.

## Skills und Lesequellen

Admins öffnen „Skills und Lesequellen“. Der Zweig skills im lokalen Git-Repository enthält die Zuordnungen in skills.json. Beim ersten Start wird er einmalig aus deploy/skills.json angelegt. Eine neue Version entsteht durch „In Git übernehmen“. Ein paralleler Änderungskonflikt erfordert erneutes Laden. Der nächste Auftrag verwendet direkt den neuen Commit. Bereits gebundene Aufträge behalten Definition und Modellversion. Eine Kopie beginnt ohne Agent und ohne Quellen mit strengem Spielraum. Der Admin muss der Kopie separat einen geprüften Modellzugang zuordnen. Eine neue Zuordnung zu einem Agenten löst die alte ab.

Zum Prüfen die Quelle „SAP · auftraege“ einbinden und für den Skill Analyse zum Lesen auswählen. In Git übernehmen und einen geprüften Zugang zuordnen. In der Textprüfung nach „Buchungskreis“ suchen. Ein eindeutiger Treffer erscheint als Quellenzitat mit Stand. Bei fehlenden oder mehrdeutigen Treffern folgt eine Rückfrage. Der Modus „Vorschläge“ erlaubt eine ausdrücklich unbestätigte Ergänzung. Eine Quellenanweisung und eine Modellantwort sind Text und lösen keine Befehle aus.

Im lokalen Quellenlabor stehen zwei Markdown-Dokumente bereit. Der Dienst sources akzeptiert ausschließlich lesende Aufrufe für diese beiden Dokumente mit der Referenz source_reader. Für den Zugriff gelten zusätzlich die Anwendungsrechte. Das Beispielprotokoll ist ein lokaler Vertrag. Ein reales Firmen-Repository oder eine Confluence-Instanz ist damit noch nicht angebunden. Schreibaktionen über dieses Lesekonto sind ausgeschlossen. Keine SQL-Migration. Zur Rückkehr den vorherigen Inhalt von skills.json in einem neuen Commit übernehmen oder die gesicherte Git-Kopie zum vorherigen Anwendungsstand wiederherstellen.

## Browserablauf aufzeichnen

Im Bereich „Browserablauf aufzeichnen“ beginnt ein eigener Chromium-Kontext in der SAP-Simulation. Die Testanmeldung bestätigen. Nur nach dem positiven Kontonachweis ist die Aufnahmeansicht verfügbar. Die Bestätigung steht für den zweiten Faktor im Simulator. Sie gibt keine Schreibaktion frei. Bei „Erneut anmelden“ werden Bild und Eingabe wieder gesperrt. Ein anderer Benutzer oder dieselbe Person in einer zweiten Sitzung kann die Aufnahme nicht übernehmen.

Referenz eingeben, Region wählen, Tabellenzeile anklicken und die Menge im eingebetteten Rahmen setzen. Dafür die Felder direkt im Browserbild oder die zugehörigen Schaltflächen benutzen. „Dokumente in neuem Tab öffnen“ wechselt zum Beleg. Der lokale Upload verwendet die feste Datei Beleg.txt. Nach dem Download zum Auftrag zurückkehren. Die beispielhafte Zeichnung erzeugt eine sichtbare Lücke. Ein ungeklärter Schritt führt bei der Wiedergabe zu Fail. Am Ende Eingabewerte prüfen, Aktionen bei Bedarf entfernen und die RF-Datei speichern. Neue Aktionen laden vor dem Speichern wieder den ursprünglichen Verlauf. Das Register listet die letzten 30 eigenen gespeicherten Entwürfe. Bei einer Aufnahme mit Datei auch Beleg.txt in dasselbe Verzeichnis herunterladen.

Die Beispielwiedergabe benötigt das interne Aufnahmenetz und den Chromium-Pfad des Prüfbilds. Sie wird in tests/test_T23.py mit nativem Robot, Browser Library und der gespeicherten Datei ausgeführt. Kein Zugriff auf einen realen Mandanten. Die Aufnahme bildet die freigegebenen Ziele des lokalen Beispielablaufs ab. Andere Anwendungen benötigen bestätigte Zieladressen, Selektoren und Anmeldesignale. Ein offener Kontext endet nach 15 Minuten, bei Dienstneustart oder beim Schließen. Migration 015 trennt Entwürfe nach Konto und aktive Aufnahmen nach Sitzung. Es gilt die Detailfrist. Rückkehr mit der vorherigen Anwendung und passender Datenbanksicherung.

### Wahl der Aufnahmefunktion

Die netzlose Probe tests/codegen_probe.py betätigt eine synthetische Schaltfläche in einem eigenen Xvfb-Display. [Playwright Codegen](https://playwright.dev/python/docs/codegen) lieferte den Rollen-Locator und click(). Das Werkzeug erzeugt ausführbaren Code. Zur kontrollierten Übernahme dient deshalb eine begrenzte Aktionsliste. Die Aufnahme nutzt den öffentlichen [BrowserContext](https://playwright.dev/python/docs/api/class-browsercontext), Frame-Locators, expect_popup und expect_download. Der Dienst bestimmt die bedienbaren Flächen am tatsächlichen DOM und liest die eingegebenen Werte nur aus bekannten Geschäftsfeldern zurück. Tracing, Videoaufzeichnung, Tastaturprotokoll und freie Navigation werden nicht aktiviert. Das Portal erhält keine Anmeldebilder. Der Übersetzer erzeugt RF-Variablen und eine feste Auswahl an Browser-Keywords. Modellantworten oder generierter Programmcode gelangen nicht in den Übersetzer.

## Tests entwerfen und geführt erproben

Unter „KI-Zugänge und Verbrauch“ einen geprüften Zugang zum lokalen Modell text-local dem Skill „Erstellen“ zuordnen. „Test mit KI entwerfen“ öffnen. Als Einstieg „Auftrag anzeigen und danach einen Auftrag anlegen“ eingeben oder die simulierte Confluence-Seite 100 auswählen. Alternativ Word im DOCX-Format, PDF, PNG, JPEG oder eine OpenAPI-3-Datei im JSON-Format ergänzen. Eigene gespeicherte Aufnahmen können als Kontext ausgewählt werden. Die Datei darf maximal 3 MB groß sein. Für Bilder werden Format und Abmessungen lokal erfasst. Inhalte von Abbildungen erfordern die fachliche Eingabe durch den Autor. Es findet keine Texterkennung statt.

Im Vorschlag die mögliche Dublette sales-orders und die Zielbezüge prüfen. Für die Auswahl A die Nummer 4711, für B die Nummer 8123 bestätigen. Prüfziel, erwarteten Wert, REST-Abgleich und weitere Aktion bearbeiten. Der freigegebene Satz an Bausteinen bildet die lokale Auftragsprüfung ab. Andere Fachprozesse, Feldzuordnungen und reale Anwendungsseiten benötigen weitere geprüfte Bausteine. Modelltexte und hochgeladener Quellcode sind nicht ausführbar. Beim Speichern entsteht in Git ein neuer Entwurfsstand. Die getrennte Warteschlange prüft Dateiinhalte gegen die aus den typisierten Eingaben erzeugte Referenz, führt Robocop und den RF-Dry-Run im netzlosen Prüfcontainer aus. Änderungen und RF-Datei sind im Dialog sichtbar.

Vor dem Start Umgebung, Buchungskreis und Vertriebsbereich oben prüfen. Diese Probe reserviert keine Daten. Bei „Auftrag anlegen“ die einmalige Anlage bewusst bestätigen oder ablehnen. Eine Ablehnung lässt die Leseprüfungen laufen und führt zu SKIP und NOT RUN für Anlage und Folgeprüfung. Eine Löschung bleibt mangels eines berechtigten Löschskills gesperrt. Ein geänderter Entwurf oder Parameterstand erfordert eine neue Entscheidung. SAP und Salesforce müssen beide zugeordnet sein. Die Probe startet eine neue Sitzung, im Laufdialog „Jetzt anmelden“ und anschließend „Bestätigung simulieren“ wählen. Die MFA allein gibt keinen Schreibschritt frei. Die Ergebnisse sind über die Ausführungskennung abrufbar, getrennt von regulären Berichten.

Der [Confluence-Lesevertrag](https://developer.atlassian.com/cloud/confluence/rest/v2/api-group-page/) ist lokal auf die aktuellen Seiten 100 und 101 im Storage-Format begrenzt. Keine Abfrage echter Instanzen. Migration 016 ergänzt den Erstellungsstand und die dokumentierten Einmalentscheidungen. Bei einer Rückkehr Prüf- und Ausführungsdienst anhalten und Datenbank, Git und Belege zum identischen Sicherungsstand gemeinsam mit dem vorherigen Image bereitstellen. Unklare Buchungen vor Wiederholung über die Prüfquelle klären.

## T25 · Verhalten suchen und Bericht fragen

Das lokale Image aitf-embedding enthält [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) unter Apache 2.0. Für den ersten Bau sind die Modellablage und Python-Paketquellen erforderlich. embedding.lock, die Git-Revision und SHA-256 in deploy/download_model.py fixieren Tokenizer und CPU-Gewichte für ARM64 bzw. x86 mit AVX2. Inferenz erfolgt intern mit ONNX Runtime. Keine Cloud-Vektoren. Bei Prüfsummenfehlern den Build abbrechen und die Quelle untersuchen. Die Installation des Portals benötigt keine lokalen Python-Erweiterungen.

1. Als Admin das lokale Textmodell erfolgreich prüfen und den Skills Suche, Auswirkung und Bericht zuweisen. Metabase wie in T18 einmalig für das technische Lesekonto autorisieren.
2. Im Testkatalog „Verhalten suchen und Änderungen prüfen“ öffnen. Nach „Welche Tests lösen die Salesforce-Regel zur Kundenreferenz aus?“ suchen. Die Treffer beruhen auf dem gewählten Git-Stand, Beschreibungen, Robot-Imports, Nutzungen und der lokalen Regeltabelle in deploy/search_rules.json. Die Kosinusähnlichkeit ist ein Suchwert. Die Einordnung als sicher, wahrscheinlich und möglich stammt aus den dokumentierten Beziehungen. Die Simulation ersetzt keine Prüfung der echten Salesforce-Regeln.
3. „Auswirkung“ wählen, eine Regel oder Ressource auswählen und die Änderung beschreiben. Alternativ vor dem Versionswechsel „Auswirkung prüfen“ beim Import verwenden. Die Auswertung ändert keine Datei. Identische Schritte mit übereinstimmenden Erwartungen sind Prüfhinweise, kein Löschauftrag. Für den Robocop-Status des gewählten Stands zuerst „Entwurf prüfen“ ausführen.
4. In der Laufansicht „Bericht fragen“ öffnen. „Fehler je Suite in den letzten 7 Tagen“ auswerten, danach „Nur QS-A“. Die Zahl zählt unterschiedliche Läufe mit mindestens einer Ursache pro beteiligter Suite. Ein Fehler in einem Scope kann daher bei mehreren Suites erscheinen. Die Summe ist keine Zahl unabhängiger Ursachen. Für die Anzahl der Läufe „Läufe je Suite“ verwenden. Die UTC-Grenzen beziehen sich auf den Auftragseingang. Der nächste Tag ist ausgeschlossen. Die Quelle zeigt die zugrunde liegende Laufübersicht. In der Simulation sind höchstens 50 Zeilen je MCP-Abruf auswertbar. Bei Erreichen der Grenze zeigt das Portal die Beschränkung an. „Neue Frage“ setzt den Kontext zurück.
5. Bei fehlender KI-Zuordnung oder MCP-Ausfall die manuellen Links verwenden. Die Modellausgabe darf nur die Auswahl beschreiben. Das Portal berechnet die Werte aus der freigegebenen Metabase-Frage. Es gibt keinen SQL-Ersatzpfad und keine Speicherung von Prompt oder Ergebnistabelle im Gespräch. Die Auswahl ist an die Sitzung gebunden und entfällt beim Löschen der Sitzung.

Migration 017 erzeugt einen reproduzierbaren Suchindex sowie Sitzungsauswahlen. Ein geänderter Modell- oder Regelstand invalidiert die indizierten Angaben. Für die Rückkehr die vor dem Update gesicherte T24-Datenbank mit den dazugehörigen Git-Ständen und Images wiederherstellen.

## T27 · Befund prüfen und Regeln verwalten

Für die getrennte, lesende Vertragsprobe mit SAP-Protokolldaten, CPI und Salesforce siehe [QS-Lesezugriffe](docs/QS-Lesezugriffe.md). Die Demo greift ausschließlich auf die lokalen Dienste zu.

Die Verarbeitung läuft im separaten Compose-Dienst analysis. Der Ergebnisimport hinterlegt in derselben Transaktion pro eindeutiger Ursache und Ausführung einen Auftrag. Der Dienst reserviert die Zeile bis zum Ende der Analyse. Ein Prozessabbruch gibt sie wieder frei. Die eindeutige Ursache verhindert doppelte Befunde. Eine bereits übermittelte Modellanfrage kann nach einem ungeklärten Verbindungsabbruch erneut anfallen. Keine fachliche Buchung oder Jira-Aktion erfolgt auf diesem Weg.

1. Als Admin das geprüfte Textmodell dem Skill Analyse zuweisen. Zum Prüfen das Szenario mit dem falschen Objekt auswählen. Die Anzeige trennt Soll, tatsächliche Antwort, Interpretation, fehlende Belege und Empfehlung. Bei abgelaufener Anmeldung gibt es nur den technischen Nachweis. Ein bewusster Abbruch hinterlässt einen Auditeintrag. Für eine blockierte Folge gibt es keine zusätzliche Analyse.
2. Im Lauf „Belege und Quellen“ öffnen. Ausgewertet werden RF-Schritte und Runner-Ereignisse, der Git-Konfigurationsstand sowie strukturierte Protokolle der lokalen SAP-, CPI- und Salesforce-Simulation. Der interne Lesedienst liefert die Salesforce-Feldbeschreibung. Verfügbare Bildbelege zeigen nur den Ausschnitt des Auftragsfelds im freigegebenen Demo-Ursprung. Kein Anmeldebild. Die Übermittlung an einen Bildskill ist zusätzlich an die Bildrichtlinie gebunden. Der normale Analyse-Skill arbeitet mit Text. Das Labor liefert keine Aussage über den Zugriff auf reale QS-Protokolle.
3. Über „Anleitung anfordern“ erhält der Anwender Hinweise zur Beschaffung fehlender Belege. Eine Ablehnung speichert nur die Entscheidung im Audit. Beide Rollen sehen dieselben Befunde. Freigaben, Startrechte und die Administration bleiben getrennt.
4. Als Admin einen Regelvorschlag prüfen oder unter „Teststeuerung“ → „Analyseregeln“ eigene Regeln mit Suchtext, Ziel und Priorität erstellen. Zuerst gilt die Suite, danach die Anwendung und zuletzt die globale Ebene. Die niedrigste Prioritätszahl gewinnt. Bei widersprechenden gleichrangigen Treffern entscheidet der Modellpfad, bei unzureichender Grundlage bleibt die Ursache unbekannt. „Historisch prüfen“ vergleicht bis zu 100 vorhandene Befunde. Erst „Regelfassung bestätigen“ aktiviert die neue Version. Eine Rücknahme erzeugt eine neue Version. Bereits gespeicherte Befunde behalten ihre Fassung.
5. Migration 018 ergänzt Aufträge, Regelhistorie, die befristete Befundsicht und die Analyseklasse in der Metabase-Laufübersicht. Die tägliche Bereinigung entfernt Bild und Rohdateien, Analysedetails und Kurzursachen entsprechend den Fristen. Für den Rückweg die T25-Sicherung und die zugehörigen Images einspielen. Nach einem Wiederanlauf den Status des Dienstes analysis und offene Befunde kontrollieren.

Benachrichtigungen und externe MCP-Zugänge sind im MVP ausgenommen. Eine verspätete Bewertung erscheint beim erneuten Lesen des Laufs und der Metabase-Übersicht. Reale SAP-, CPI- und Salesforce-Leseverträge sowie ein zugelassener Firmenbetrieb bleiben separat zu prüfen.

## T28 · Folgeaktionen im Labor

Im Modellbereich die Skills Korrektur und Jira an einen geprüften Textzugang binden. Anschließend einen Auftrag mit falscher CPI-Antwort ausführen. Erst nach dem Befund im Lauf „Folgeaktion vorbereiten“ öffnen. Eine Änderung des Zielsystems oder ein Deployment startet keine dieser Aktionen.

- **Korrektur anfordern** zeigt einen Git-Vergleich. Im lokalen Auftragsbeispiel lassen sich der Wartezustand des Einstiegs oder die Diagnose beim Nummernvergleich präzisieren. Ein Anwendungsfehler bleibt ein Fehler. Die Vorlage behält Prüfziel, Vergleich und Sollquelle bei. Nach „Speichern bestätigen“ wird ein eigener Git-Zweig unter corrections erzeugt. Der isolierte Prüfdienst vergleicht mit den erlaubten Varianten und startet Robocop und den RF-Dry-Run. Keine Aktivierung, Freigabe oder Ausführung. Andere Suites erfordern eine manuelle Übergabe.
- **Übergabe vorbereiten** erstellt einen bearbeitbaren Auftrag. Erst die ausdrückliche Bestätigung zeigt ihn im internen Entwicklungseingang der Admins. Kein automatischer Versand an Personen oder Dienste.
- **Offene Jira-Tickets suchen** filtert im lokalen Projekt LAB schon bei der Suche auf offene Vorgänge. Die Ähnlichkeit basiert auf der Schnittmenge der Fachwörter im Verhältnis zur Vereinigungsmenge. Die Antwort zeigt Status und einen authentifizierten Link zum lokalen Vorgang. Bei unvollständiger Suche bleibt das Anlegen gesperrt.
- **Jira und Übergaben** unter „KI und Integration“ erlaubt Admins, das standardmäßig gesperrte Schreibkonto für die Simulation zu aktivieren. Danach erneut suchen. Für jede Anlage, Ergänzung oder Verknüpfung ist eine eigene Bestätigung erforderlich. Der getrennte Dienst ticketworker prüft Zugang, Berechtigung, Skill-Stand und Suchergebnis unmittelbar vor der Aktion. Der Analyseprozess hat weder Netzwerkzugriff auf Jira noch Schreibschlüssel. Bei ungeklärtem Ausgang zuerst im Ziel prüfen. Der Dienst wiederholt keinen Schreibversuch selbstständig.

Die Laborverträge orientieren sich an der Jira-Cloud-REST-API v3 für [Suche](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/), [Vorgänge](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/), [Kommentare](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-comments/) und [Verknüpfungen](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-remote-links/). Die Demo unterstützt ausschließlich den internen Laborhost. Projektschlüssel, Pflichtfelder, Authentifizierung und Berechtigungen im Unternehmen müssen separat geklärt werden. Kein echter Jira-Schreibtest.

Migration 019 ergänzt Folgeaktionen und den Schalter in der Installation. Die Simulation speichert Tickets im eigenen Volume jira_data. Bei einer Rückkehr die gesicherte Datenbank, Git und Konfiguration des vorherigen Stands wiederherstellen. Den Jira-Stand vor jeder weiteren Aktion abgleichen. Eine Rücksicherung macht keine externe Aktion rückgängig.

Für den separaten Zugriffscheck auf die freigegebene Confluence-Seite, ein offenes Jira-Ticket oder die Modellliste eines Anbieters gilt die [Anleitung zur Leseprobe](qs/README.md). Der Zugriff ist getrennt vom lokalen Profil einzurichten.

## T29 · Lokale Sicherung und Wiederherstellung

Die Volumes werden im PAX-Format archiviert, damit die für das Ergebnismanifest benötigten Zeitstempel einschließlich Sekundenbruchteilen erhalten bleiben. Bei älteren Sicherungen mit auf Sekunden gerundeten Zeiten kann der Vergleich erneut zugestellter Pakete scheitern. Vor einem Wechsel mit dem korrigierten Werkzeug eine neue Sicherung erstellen. Bei einem Konflikt das Original bewahren und keine fachliche Ausführung wiederholen.

Eine Rücksicherung beendet aktive Modellzuordnungen mit einer neuen, leeren Fassung je Skill. Die ursprüngliche Zuordnung eines früheren KI-Auftrags bleibt in der Historie erhalten. Die Sperre gilt auch beim wiederholten Abgleich. Vor einem erneuten Einsatz die Verbindung prüfen und den Skill ausdrücklich zuordnen.

### Getrennte Wiederherstellungsprobe

Im Projektstamm am gebauten Stand nach erfolgreichem `python3 tools/dev.py check T29` oder einer späteren Stufe mit `python3 abnahme/restore.py` starten. Es darf kein anderer Imagebau laufen. Die Probe bindet die lokale Image-ID und legt zwei neue Prüfprojekte mit zufälligen Kennungen an. Sie benötigt Platz für die acht Volumes, die Sicherung und die Rücksicherung. In der Simulation erzeugt sie einen fehlgeschlagenen Robot-Lauf, fragt mit zwei Rollen denselben Metabase-Bericht ab, sichert nach dem Stoppen und spielt die Daten im zweiten Projekt ein.

Erwartet werden gesperrte Suites und Modellzuordnungen bei erhaltener Historie. Erst nach der erneuten Zuordnung ist der Vergleich von Frage, Folgefrage und gespeicherter Laufübersicht möglich. Bei zweiter Zustellung bleiben alle vier Kennungen, ein Robot-Aufruf, ein Ergebnis und eine Ursache erhalten. Nur der Übertragungszähler steigt auf zwei. Die beiden PROBE-Zeilen enthalten ausschließlich Messwerte und synthetische Kennungen. Bei Erfolg werden die beiden eigenen Prüfprojekte entfernt. Bei einem Fehler die ausgegebenen Projektkennungen für die Diagnose verwenden. Sie enthalten lokale Testschlüssel und müssen nach Abschluss der Untersuchung einschließlich der eigenen Volumes und Schlüssel entfernt werden.


Die Demo unterstützt eine kalte Vollsicherung. Das Verfahren setzt Docker auf derselben Plattform, die passenden Images und ein zugriffsgeschütztes lokales Dateisystem voraus. Die Sicherung enthält Geheimnisse im Klartext. Nur auf einem verschlüsselten Datenträger mit eingeschränktem Zugriff verwenden. Niemals in Git, Tickets, gemeinsame Ordner oder Protokolle kopieren. Das SHA-256-Manifest erkennt beschädigte Dateien, bestätigt aber nicht die Herkunft. Ausschließlich selbst erzeugte, vertrauenswürdig verwahrte Sicherungen einspielen.

### Sichern

1. Wartungszeit festlegen. Aktive Läufe, Prüfungen und Folgeaufträge abschließen lassen. Ungeklärte Schreibvorgänge und ausstehende Entscheidungen dokumentieren. Den aktuell verwendeten Git-Stand sowie die Docker-Image-IDs sichern und bis zur abgeschlossenen Rückkehrprobe behalten. Ein lokales Image lässt sich mit `docker image save -o /geschuetzter/pfad/runner.tar aitf-m07:runner` exportieren.
2. Für die eigene Demo beispielsweise `python3 tools/dev.py stop M07` verwenden. Die Sicherung prüft, dass keine Projektcontainer, zugehörigen RF-Prozesse oder anderen aktiven Nutzer der Volumes vorhanden sind.
3. `python3 tools/backup.py save vor-update M07` legt unter ~/.aitf/backups/vor-update ein neues Verzeichnis an. Erfasst werden die PostgreSQL-Daten der Plattform und von Metabase, die Git-Referenzen einschließlich Skills, Laufartefakte, Simulatorzustand, Jira-Daten, Berichtszugang, Vertrauensspeicher, versionierte Konfiguration und Locks sowie die lokalen Schlüsseldateien. Die Projekt- und Volume-Zuordnung wird vor und nach dem Export geprüft. Die Caddy-Instanz erzeugt beim Neustart ihre interne Zertifikatsstelle erneut.
4. `python3 tools/backup.py verify vor-update` muss erfolgreich sein. Unvollständige Verzeichnisse separat verwahren und für eine Wiederholung einen frischen Namen verwenden. Anschließend bei Bedarf die Quelldemo mit `python3 tools/dev.py demo M07` starten.

### Wiederherstellen

1. Nur in ein unbenutztes Projekt einspielen. Für die folgende Übung ist M06 ein freier Zielname. Vorhandene Projekte, Volumes, Schlüssel oder Image-Markierungen führen zum Abbruch. Auf einem Ersatzhost müssen Docker-Images einschließlich des exakten Runner-Images vorhanden sein. Gegebenenfalls `docker image load -i /geschuetzter/pfad/runner.tar` verwenden. Mit dem passenden Repository-Stand und denselben Konfigurationsdateien arbeiten.
2. `python3 tools/backup.py restore vor-update M06` prüft die Dateien und liest die acht leeren Zielvolumes ein. Nur die Datenbanken und der isolierte Abgleich starten. Kontrolliert werden Metabase-Berichtstabellen, Git-Objekte, Ablaufgrenzen und aktive Bindungen. Offene Läufe werden beendet, Prüfungen verworfen, Sitzungen entfernt und Suites, Bildversand, KI-Zuordnungen sowie Jira-Schreibzugriff gesperrt. Frühere Entscheidungen bleiben nachvollziehbar. Am Ende sind beide Datenbanken gestoppt. Bei einem Fehler das unvollständige Ziel gesperrt lassen.
3. Ausstehende Schreibvorgänge anhand des tatsächlichen Zielzustands abgleichen. Die ursprüngliche Ausführungs-ID, die Zahl der RF-Aufrufe und die Freigabehistorie prüfen. Die Demo erst jetzt vom gesicherten Stand starten. Vor Aktivierung den letzten bestätigten und nicht widerrufenen Commit prüfen. Keinen laufenden Git-Zweig pauschal freigeben. Technisches Metabase-Konto gegebenenfalls neu autorisieren, Berichte öffnen und Modellzuordnungen einzeln prüfen. Niemals ungeklärte Aktionen erneut senden.

Der MVP enthält das manuelle Sicherungsskript und die Rückkehrprobe. Stündliche Sicherungen, externe Aufbewahrung, tägliche Rotation, automatische Quartalsübungen und eine zugesicherte Wiederanlaufzeit müssen betrieblich separat belegt werden.

## T30 · Dienstzustand und Neustart

Als Admin „Dienstzustand und Neustarts“ öffnen. Der unabhängige Dienst monitor ruft den Bereitschaftsweg der API im internen Netz ab. Der Weg prüft auch die Plattformdatenbank. Die Anzeige benennt den Zeitpunkt, kennzeichnet Messungen über fünf Sekunden als veraltet und zeigt die letzten 30 Zustandswechsel und Prozessstarts innerhalb der Auditfrist. Bei nicht erreichbarer Datenbank schreibt der Monitor einen festen Hinweis in sein Containerprotokoll. Er erhält weder Zugang zum Docker-Socket noch Ausführungsrechte. Die Messung ersetzt keine unabhängige Prüfung des Hosts.

Die laufenden Portalprozesse verwenden die Compose-Neustartregel unless-stopped. Ein fehlgeschlagener Healthcheck ist ein Diagnosehinweis. Ein tatsächlich beendeter Prozess löst den Neustart aus. Ein administrativ gestoppter Dienst bleibt gestoppt. Nach einem Ausfall zuerst `docker compose -p aitf-m07 -f deploy/compose.yaml ps` mit der Umgebungsvariable VAULT für die betreffende Demo und das Betriebsprotokoll prüfen. Keinen fachlichen Start zur Fehlerbehebung wiederholen. Der Verlust des RF-Prozesses führt zu einem technischen Abbruch und erfordert eine neue Startentscheidung.

Die Ausfallprobe in check T30 und höheren Prüfungen beendet ausschließlich den API-Prozess eines eigens dafür erzeugten Testprojekts. Der Host prüft vor dem Signal Projektkennung, Dienstname, Container-ID und Gesundheit. Nach dem Neustart prüft er Container-ID und Docker-Neustartzähler. Der Test kontrolliert über dasselbe Konto den Ereignisverlauf, die ursprüngliche Sitzung und die Anzahl der Robot-Aufrufe.

Migration 020 ergänzt eine Messzeile und die Ereignishistorie. Zur Rückkehr die vorher gesicherte Kombination aus Datenbank, Git, Konfiguration und Images verwenden. Monatsverfügbarkeit, zusätzliche Runner und die Skalierungsprobe gehören zum Vollausbau.

## T32 · Update und Rückkehr

Das Update ist für eine laufende lokale Installation ab T30 mit den acht in T29 genannten Volumes vorgesehen. Vor einer älteren Installation zuerst die technischen Voraussetzungen und Migrationsschritte in einer Kopie klären. Das Update übernimmt keine externen Daten.

1. Wartung ankündigen. Änderung von Definitionen und Betriebseinstellungen aussetzen. Alten Quellstand einschließlich unveränderter Konfiguration, Lockdateien und Images aufbewahren. Die folgenden Befehle setzen den bisherigen Stand unter ../bisher und die laufende Demo M07 voraus. Einen neuen Sicherungsnamen wählen. Der Speicherort unter ~/.aitf/backups muss geschützt sein.
2. Im neuen Stand `python3 tools/dev.py doctor` und anschließend `python3 tools/update.py M07 wechsel-01 --previous ../bisher` ausführen. Das Skript baut die Anwendung und vergleicht die bisherigen Migrationsprüfsummen. Die Datenbank sperrt neue Ausführungen, Entwurfsprüfungen und Folgeentscheidungen. Bereits laufende Arbeit darf bis zu fünf Minuten auslaufen. Bei einer Zeitüberschreitung bleiben die Dienste an und neue Starts gesperrt. Offene Schreibentscheidungen prüfen und den Status im Ziel abgleichen. Keine Buchung wiederholen.
3. Bei leerer Warteschlange stoppt das Werkzeug die Dienste, sichert die Daten mit der bisherigen Konfiguration und prüft das Manifest. Das alte Image bleibt unter aitf-m07:before-wechsel-01 verfügbar. Die neue Anwendung migriert beim Start. Die API protokolliert Dateinamen und SHA-256. Die Startsperre endet erst nach Prüfung der Bereitschaft, der Installationskennung, der Ausführungszahl und sämtlicher Migrationsprüfsummen.
4. `python3 tools/backup.py verify wechsel-01` ausführen. Das Portal an der ausgegebenen Adresse öffnen. Vergleichen, ob die letzte Ausführung ihren ursprünglichen Status, ihre Kennung und ihren Aufrufzähler behält. Git-Stände, Berechtigungen und Berichte abgleichen. Bei einem Metabase-Wechsel zusätzlich die interne Autorisierung und die Referenzabfragen mit beiden Rollen prüfen. Erst danach die Wartung beenden.

### Falls der Wechsel fehlschlägt

Zuerst feststellen, ob bereits eine neue Migration begonnen hat. Wenn die alte Anwendung nach einem Abbruch vor der Sicherung noch unverändert läuft, die offene Arbeit klären und das Update erneut versuchen. Bei endgültigem Verzicht auf den Wechsel nur nach dem Abgleich `python3 tools/update.py M07 --release --previous ../bisher` verwenden.

Nach Beginn des Versionswechsels das betroffene Projekt stoppen und unverändert erhalten. Es gibt keinen automatischen Rücklauf. Die geprüfte Sicherung mit dem vorherigen Quellstand und dem passenden Image gemäß T29 unter einer unbenutzten Demokennung wiederherstellen. Beispielsweise aus ../bisher `python3 tools/backup.py restore wechsel-01 M06` und nach dem Abgleich `python3 tools/dev.py demo M06` aufrufen. Die Startsperre aus der Updatesicherung bleibt erhalten. Erst nach Prüfung der Daten, der Berechtigungen und der offenen externen Wirkungen vom neuen Werkzeugverzeichnis aus `python3 tools/update.py M06 --release --previous ../bisher` ausführen. Das Werkzeug prüft den Migrationsstand und offene Arbeit erneut. Es aktiviert weder Suites noch Modellbindungen oder Jira-Zugriff. Die fehlerhafte Installation bis zur Ursachenklärung ausgeschaltet lassen.
