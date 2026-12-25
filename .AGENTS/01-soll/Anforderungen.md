# Testframework – Hauptziele und Funktionsanforderungen

Das Unternehmen führt Robot Framework für automatisierte, anwendungsübergreifende Regressionstests ein. Eine Weboberfläche unterstützt die Teams bei Erstellung, Pflege, Ausführung und Auswertung. Dieselben Tests bleiben direkt aus Git in CI/CD-Pipelines ausführbar.

**Architekturgrundsatz.** Robot Framework (RF) führt Tests aus und bestimmt deren native Ergebnisse. Die Weboberfläche verwaltet Testdefinitionen und koordiniert Robot-Aufrufe. Sie verwendet die dokumentierten RF-Schnittstellen für Auswahl, Ausführung und Auswertung. Für die Bedienung der Zielsysteme kommen geeignete Testbibliotheken zum Einsatz. Eigenentwicklung beschränkt sich auf verbleibende fachliche und organisatorische Aufgaben.

**Leseschlüssel.** Die verlinkten Abschnitte des [Robot Framework User Guide][rf] beschreiben das native Verhalten. Kapitel 1–6 enthalten die fachlichen Ziele, Kapitel 7 die betrieblichen Vorgaben. Kapitel 8 ordnet diesen Vorgaben dauerhafte IDs und Abnahmekriterien zu.

| Nr. | Hauptziel | Erwartetes Ergebnis |
| --- | --- | --- |
| 1 | Zuverlässige automatisierte Regressionstests | Geschäftsprozesse laufen mit passenden Daten in der richtigen Reihenfolge. Fehler stoppen nur betroffene Abläufe. |
| 2 | KI-gestützte Testerstellung und Testpflege | Geschulte Anwender erstellen und ändern ausführbare Tests im Dialog mit der KI. |
| 3 | Intelligente Fehlerursachenanalyse | Der Analyseagent belegt Ursachen und schlägt überprüfbare nächste Schritte vor. |
| 4 | Skalierbarkeit und Wartbarkeit über Teams hinweg | Teams finden und verwenden gemeinsame Bausteine und passen Tests sicher an Prozessänderungen an. |
| 5 | Einfaches Reporting und transparente Testqualität | Vom Gesamtergebnis lässt sich bis zum fehlerhaften Schritt und seinen Belegen navigieren. |
| 6 | Unterstützung menschlicher und maschineller Anwender | Fachanwender, Admins, Pipelines und externe Werkzeuge nutzen jeweils die vorgesehenen Zugänge. |

## Glossar

| Begriff | Bedeutung |
| --- | --- |
| Applikation | Zu prüfendes Anwendungssystem, etwa SAP oder Salesforce |
| Umgebung | Zusammengehörige Instanzen der beteiligten Anwendungen, etwa QS |
| Geschäftsprozess | Fachlicher Ablauf innerhalb einer oder mehrerer Applikationen |
| Scope | Konfigurierte Zusammenstellung von Suites mit Abhängigkeiten und Feldzuordnungen |
| Suite | Native Robot-Framework-Testsuite |
| Testfall | Nativer RF-Test mit eigenständigem fachlichem Prüfziel |
| Prüfschritt | Fachlich abgrenzbarer Teil eines Testfalls, der mehrere Keywords umfassen kann |
| Keyword | Ausführbare Funktion in RF |
| Resource | RF-Datei mit wiederverwendbaren Definitionen |
| Testlauf oder Lauf | Gesamtheit der durch einen Start geplanten Ausführungen unter einer systemweit eindeutigen Lauf-ID |
| Variante | Eindeutige Kombination ausgewählter fachlicher Parameter |
| Ausführung | Geplante Einheit eines Laufs für genau eine Suite und Variante. Sie führt zu höchstens einem Robot-Aufruf, gegebenenfalls eingeschränkt auf einzelne Tests |
| Ausführungs-ID | Systemweit eindeutige, unveränderliche Kennung einer geplanten Ausführung und alleiniger Idempotenzschlüssel für deren abgeschlossenes Ergebnis |
| Retry | Begrenzte technische Wiederholung eines Prüfschritts oder Keywords innerhalb derselben Ausführung |
| Übertragungsversuch | Einzelner Sendevorgang für ein bestehendes Ergebnis. Dient ausschließlich der technischen Diagnose |
| Browser-Session-ID | Kennung einer konkreten Browserinstanz innerhalb einer Ausführung. Ein Wiederverbinden erzeugt keine neue Sitzung |
| Geschäftsschlüssel | Fachliche Identität einer beabsichtigten Schreibaktion über Laufgrenzen hinweg |
| Neustart | Erneuter vollständiger Start mit neuer Lauf-ID und neuen Ausführungs-IDs |
| Runner | Ausführungsinstanz für automatisierte Tests |
| Runner-Pool | Gruppe verfügbarer Runner |
| Agent | KI-Komponente mit einer festgelegten Aufgabe |
| Skill | Abgegrenzte, versionierte Fähigkeit eines Agenten |
| MCP | Model Context Protocol zur Anbindung externer Werkzeuge und Datenquellen |
| Artefakt | Erzeugte Ergebnisdatei oder Beleg einer Ausführung |

## 1. Zuverlässige automatisierte Regressionstests

### Identität einer Ausführung (EXEC-033)

Beim Erstellen des Laufplans erhält jede Kombination aus Lauf, Suite und Variante einmalig eine Ausführungs-ID. Dieselbe Kombination darf im Plan nur einmal vorkommen und höchstens einen RF-Aufruf auslösen. Eine Ausführung ohne fachliche Parameter verwendet die eindeutige Standardvariante. Die Auswahl einzelner Tests gehört zum Plan. Widersprüchliche Mehrfachplanungen derselben Kombination werden vor dem Start abgewiesen.

Auch eine später blockierte oder verpasste Ausführung behält ihre ID. Ohne tatsächlichen RF-Aufruf gibt es kein natives RF-Ergebnis. Wiederholte Zustellung eines Auftrags, erneutes Verbinden, technische Retries, Ergebnisübertragung und Dienstneustarts erzeugen weder eine weitere Ausführung noch eine neue Kennung. Nach einem Runner-Ausfall findet keine automatische Neuzuteilung statt. Ein erneuter vollständiger Start erhält neue Kennungen. Für die Prüfung auf Doppelbuchungen bleibt der fachliche Geschäftsschlüssel derselben beabsichtigten Aktion erhalten.

### Testumfang und Start

- **Systemübergreifende Prüfung.** Webanwendungen wie SAP und Salesforce sowie dazwischenliegende Schnittstellen in einem Geschäftsprozess testen. Über Testbibliotheken wie [Browser Library][browser] und [RequestsLibrary][requests] UI-Aktionen mit REST-Abfragen kombinieren, um Daten, Verarbeitungsergebnisse und Schnittstellenfehler zu prüfen.
- **Optionale UI-Vorabprüfung.** Nach einem Update entscheiden Anwender oder Admins, ob sie benötigte Felder und Bedienelemente separat auf Verfügbarkeit und Nutzbarkeit prüfen. Layout und Position spielen keine Rolle. Prozesstests lassen sich unabhängig von Durchführung und Ergebnis der Vorabprüfung starten.
- **Auswahl und Auslösung.** Einzelne Tests, Suites und Gruppen über die [native Testauswahl][selection] mit `--test`, `--suite`, `--include` und `--exclude` auswählen. Die Oberfläche übergibt die Auswahl an RF. Manuelle, zeitgesteuerte und ereignisgesteuerte Starts unterstützen, etwa nachts oder nach einem Deployment. Identität, Rechte und Deduplizierung der automatischen Starts regelt Kapitel 7.1. Für Zeitgrenzen und Abbruch gelten die Regeln unter „Parallelität und Fehlerverhalten“.

### Live-Ansicht und manuelle Anmeldung beim Teststart (EXEC-032)

**Test beobachten.** Nach dem Start eines Browsertests erscheint in der Laufdetailansicht direkt bei der jeweiligen Ausführung der Button **„Browser live öffnen“**. Während des Browserstarts ist „Browser startet …“ sichtbar. Sobald die Sitzung bereit ist, lässt sich die laufende Seite in Echtzeit beobachten, einschließlich sichtbarer Aktionen, Seiten- und Tabwechsel. Die Ansicht zeigt den tatsächlichen Browser des Runners. Sie lässt sich jederzeit während des Tests schließen und erneut öffnen. Der Test läuft unabhängig von der geöffneten Ansicht weiter. Bei reinen API-Tests entfällt der Button. Nach Sitzungsende ist er nicht mehr aktiv.

**Anmeldung als Rückfalloption.** Die vorgesehene automatisierte Testanmeldung bleibt der Standard. Diese Rückfalloption dient vorrangig der Explorationsphase und Proof-of-Concept-Tests, in denen MFA für das Testkonto noch nicht abgeschaltet ist. Zielbild sind Testkonten ohne MFA. Erfordert ein Dienst zu Beginn trotz Testkonfiguration eine manuelle Anmeldung, insbesondere wegen nicht abschaltbarer Mehrfaktorauthentifizierung (MFA), hält die Automatisierung vor den fachlichen Testschritten an. Der Hinweis **„Anmeldung erforderlich“** mit Dienst, Restzeit und Button **„Jetzt anmelden“** erscheint bei genau dieser Ausführung. Der berechtigte Anwender meldet sich im laufenden Testbrowser an und bestätigt gegebenenfalls den zweiten Faktor am vorgesehenen Gerät. Die Automatisierung umgeht keine MFA. Nach einem eindeutigen anwendungsspezifischen Anmeldenachweis setzt sie den Test einmalig in derselben Sitzung fort. Bloßes Schließen der Ansicht oder Klicken auf einen Button gilt nicht als Nachweis.

**Eingabe und Vertraulichkeit.** Die Live-Ansicht ist im Normalbetrieb schreibgeschützt. Ausnahmsweise kann ein berechtigter Anwender die Steuerung übernehmen (nächster Absatz). Für die Anmeldephase erhält nur die für diese Ausführung berechtigte Person vorübergehend Eingaberechte. Andere Zuschauer sehen während der Authentifizierung einen Platzhalter. Bei Erfolg, Abbruch, Rechteverlust oder Zeitablauf endet die Eingabemöglichkeit sofort. Zugangsdaten, MFA-Codes, Anmeldebilder und Sitzungsgeheimnisse dürfen weder aufgezeichnet noch in Logs, Berichte, Screenshots oder KI-Anfragen übernommen werden. Der globale Schalter für die externe Bildübermittlung bleibt unverändert. Eine Live-Verbindung ist keine KI-Übermittlung.

**Steuerung übernehmen (Ausnahmefunktion).** Neben „Browser live öffnen“ bietet die Laufdetailansicht berechtigten Anwendern den Button **„Steuerung übernehmen“**. Die Funktion ist verpflichtend, aber für Sonderfälle gedacht, etwa zur Klärung einer Maske oder zur manuellen Eingabe, und kein Regelverfahren. Berechtigt sind der Starter, der gebundene Ansprechpartner und Admins. Ist diese Bindung technisch nicht einfach lösbar, genügt ersatzweise jeder angemeldete Benutzer mit allen App-Rechten des Laufs. Es steuert genau eine Person exklusiv, Beobachter bleiben schreibgeschützt. Die Steuerung wirkt auf den tatsächlichen Testbrowser einschließlich aller Tabs. Der Test läuft während der Übernahme ohne Pause weiter und kann dadurch gestört werden. Die Übernahme endet durch Zurückgeben, nach höchstens 15 Minuten, bei Rechteverlust, Abbruch oder Sitzungsende, jeweils mit sofortigem Entzug der Eingabe. Die Ausführung wird mit Akteur und Zeitraum als **manuell beeinflusst** gekennzeichnet. Sie zählt weiterhin in Trends und Instabilität, das native RF-Ergebnis bleibt unverändert. Eingegebene Tasten und Texte werden nicht protokolliert. Gerät die Seite während einer Übernahme in eine Anmeldung, gelten sofort wieder die Regeln der Anmeldephase. MCP, Import und CI-Ergebnisse besitzen keine Übernahme.

**Betriebsregeln für die Umsetzung.** Für verwaltete Test- und Probeläufe gilt als Ausgangsentscheidung die Bindung der interaktiven Anmeldung an den gestarteten Lauf und dessen berechtigten Starter. Bei unbeaufsichtigten Starts kann ein vorab berechtigter Ansprechpartner vorgesehen werden. Bindung und Benachrichtigung regelt Kapitel 7.1. Die reine Ergebniseinsicht vermittelt keinen Zugriff auf eine laufende Sitzung. Jeder Zugriff ist auf die Ausführungs-ID und die zugehörige Browser-Session-ID begrenzt. Ein kopierter Link verleiht keine Rechte. Vor der Anmeldung bleibt der RF-Aufruf aktiv. „Anmeldung erforderlich“ ist ein Hinweis innerhalb der laufenden Ausführung, kein neuer RF-Status.

**Ausnahmen.** Bei Verbindungsverlust kann sich der Berechtigte innerhalb der laufenden Frist erneut verbinden. Ohne verfügbaren Ansprechpartner bei notwendiger MFA, bei Abbruch oder nach Ablauf der konfigurierten Anmeldefrist endet die betroffene Ausführung kontrolliert mit verständlichem Grund. Keine fachliche Aktion vor erfolgreicher Anmeldung, kein automatisches Wiederholen der MFA. Unabhängige Ausführungen laufen weiter. Native RF-Ergebnisse bleiben erhalten. Die unabhängige Git-Pipeline bleibt ohne Portal ausführbar. Bei reinen nachträglichen Ergebnisimporten gibt es keine aktive Sitzung.

### Erfolgskriterien und Laufzeitwerte

Im Testfall legt der Autor für jeden Prüfschritt fest, wie das fachliche Ergebnis ermittelt wird.

| Prüfart | Erfolgskriterium |
| --- | --- |
| UI | Der erwartete Zustand tritt ein, etwa ein Folgefenster oder eine neu angezeigte Auftragsnummer auf derselben Seite. Das Ausbleiben einer Fehlermeldung allein genügt nicht. |
| REST-API | Die REST-Antwort bestätigt das erwartete Ergebnis, etwa die Existenz des gerade angelegten Auftrags. Ein zusätzliches positives UI-Signal ist nicht erforderlich. |

- **UI-Fehler ignorieren.** Eine sichtbare Fehlermeldung führt zum Fehlschlag, sofern der Autor sie für diesen Prüfschritt nicht ausdrücklich über diese Option ausnimmt. Die Ausnahme betrifft ausschließlich die bezeichnete Meldung. Das positive Erfolgskriterium und alle übrigen Prüfungen bleiben verbindlich.
- **Wert aus der UI übernehmen.** Der Autor benennt das Quellfeld. Robot Framework liest zur Laufzeit den tatsächlich angezeigten Wert aus und übergibt ihn an die REST-Abfrage oder den nächsten Schritt. Fehlt ein benötigter Wert, schlägt der Schritt auch bei aktivierter Option „UI-Fehler ignorieren“ fehl.
- **Werte weiterverwenden.** Innerhalb eines Robot-Aufrufs gelten die nativen [Variablen und Gültigkeitsbereiche][variables] sowie die [Rückgabewerte von Keywords][keywords]. Für Folgesuites desselben Laufs und die Bereinigung benötigte Ausgaben mit Wert und Herkunft geschützt zum Lauf speichern. Die Orchestrierung übergibt sie an die zugehörigen Folgesuites innerhalb dieses Laufs als explizite [Eingabevariablen][inputs]. Geheimnisse unterliegen Ziel 6.

### Scopes, Reihenfolge und Datenübergabe

Ein **Scope** fasst mehrere Suites für einen gemeinsamen Start zusammen. Dieselbe Suite kann mehreren Scopes mit unterschiedlichen Abhängigkeiten angehören. Je Scope bestimmen die Abhängigkeiten die Reihenfolge. Die Orchestrierung startet jede unabhängig zu stoppende Kombination aus Suite und Variante in einem eigenen Robot-Aufruf. Unabhängige Zweige dürfen parallel laufen.

**Feldzuordnung im Scope.** Für jedes Zielfeld mit Vorgängerdaten wählt der Anwender in zwei Auswahllisten zuerst die Vorgängersuite und dann deren Ausgabefeld. Die KI schlägt passende Zuordnungen vor. Eindeutige Treffer werden automatisch vorbelegt. Liefern etwa „Auftrag anlegen“ und „Auftrag kopieren“ beide eine Auftragsnummer, muss der Anwender die gewünschte Quelle vor dem Start eindeutig bestimmen. Die Zuordnung wird mit dem Scope in Git gespeichert. Die Konfiguration weist zyklische Abhängigkeiten zurück.

Jede Suite bleibt mit eigenen Testdaten einzeln startbar. Die Orchestrierung ermittelt vor dem Start je Eingabe den Wert für die betreffende Variante und übergibt ihn einmalig über die [native Variablenübergabe][inputs]. Im Scope gilt je Eingabe eine der folgenden Regeln. Der Lauf protokolliert den verwendeten Wert und seine Herkunft unter Beachtung des Geheimnisschutzes.

| Regel | Verhalten |
| --- | --- |
| Eigene Daten | Immer den in der Suite hinterlegten Wert verwenden. |
| Vorgängerdaten bevorzugen (Standard) | Den Wert aus dem zugehörigen Vorgängerlauf übernehmen, sofern vorhanden. Andernfalls den eigenen Wert verwenden. |
| Vorgängerdaten erforderlich | Ohne passenden Wert die Folgesuite blockieren. |

**Startentscheidung je Variante.** Nur Vorgänger derselben Variante im selben Lauf berücksichtigen. Bei mehreren Vorgängern hat ein Blockierungsgrund Vorrang vor einer Wartebedingung. Die folgenden Regeln gelten auch bei eigenen Ersatzdaten.

| Zustand oder Bedingung | Entscheidung für die Folgesuite |
| --- | --- |
| Mindestens ein Vorgänger ist fehlgeschlagen, übersprungen, verpasst, abgebrochen oder selbst blockiert | Direkt und indirekt abhängige Suites blockieren. Grund und ursprünglich verursachende Suite anzeigen. |
| Ein erfolgreicher Vorgänger liefert einen erforderlichen Wert nicht | Blockieren und das fehlende Feld nennen. |
| Mindestens ein Vorgänger ist noch nicht abgeschlossen und kein Blockierungsgrund liegt vor | Warten. |
| Alle Vorgänger sind erfolgreich und die erforderlichen Werte liegen vor | Starten. Für fehlende optionale Werte eigene Testdaten verwenden. |

Unabhängige Suites und andere Varianten bleiben von der Blockierung unberührt.

### Umgebungen und Ausführungsvarianten

- Pro Lauf genau eine Umgebung wählen. Diese bündelt zusammengehörige Systeme, etwa die Q-Systeme von SAP, CPI und Salesforce. Dieselbe Testdefinition lässt sich in verschiedenen Umgebungen verwenden.
- Umgebungsspezifische Daten und globale Referenzdaten getrennt pflegen. Vom Test erzeugte Daten und vorhandene Bestandsdaten unterscheiden. Für ihre Behandlung gelten die Regeln unter „Datenbereinigung“.
- Admins können fachliche Parameter und Werte ohne Programmierung zentral pflegen und auch nachträglich Applikationen zuordnen. Sie stehen dann allen bestehenden und künftigen Suites dieser Applikationen zur Verfügung. Beim Start werden die verwendeten Parameterstände und Werte für den Lauf festgehalten. Kennzeichnung und Filterung, Datenauswahl, Mehrfachausführung und Weitergabe sind kombinierbar.

#### Auswahl von Buchungskreis und Vertriebsbereich

Die Zuordnung **1000 → 100 / 10 / 00** dient als Beispiel. Die verfügbaren Zuordnungen stammen aus der jeweiligen Testumgebung.

1. **Buchungskreis wählen.** Nach der Umgebung wählt der Anwender einen Buchungskreis, z. B. `1000`. Die Suche unterstützt Kennung und Bezeichnung.
2. **Vertriebsbereiche auswählen.** Die Oberfläche bietet nur die für diesen Buchungskreis und die gewählte Umgebung hinterlegten Vertriebsbereiche an. Der [Vertriebsbereich](https://help.sap.com/docs/SAP_ERP/a428aae377ba4a1199c3ecc8b7f5f33d/6f8bc95360267214e10000000a174cb4.html?locale=de-DE) erscheint als zusammengehörige Auswahl in der Reihenfolge **Verkaufsorganisation / Vertriebsweg / Sparte**. Bei genau einem Treffer wird dieser sichtbar vorausgewählt. Bei mehreren Treffern markiert der Anwender einen oder mehrere vollständige Einträge.
3. **Varianten hinzufügen.** Mit „Auswahl hinzufügen“ übernimmt der Anwender die Kombinationen in eine Vorschau. Er kann weitere Buchungskreise hinzufügen, einzelne Zeilen entfernen und je Zeile die Testdaten prüfen. Eine Änderung des Suchfilters verändert bereits hinzugefügte Zeilen nicht.

**Vorschau für eine Suite mit einer ausgewählten Variante**

| Buchungskreis | Verkaufsorganisation | Vertriebsweg | Sparte | Vertriebsbereich | Ausführungen |
| --- | --- | --- | --- | --- | --- |
| 1000 | 100 | 10 | 00 | 100 / 10 / 00 | 1 |

- Der Admin pflegt die gültigen Zuordnungen zentral je Umgebung und versioniert sie mit den Parametern in Git. Alle Kennungen sind Textwerte. Die Eingabe `00` bleibt erhalten. Die Oberfläche leitet keine Kennung rechnerisch aus einer anderen ab.
- Die Vorschau zählt jede gültige Kombination nur einmal. Es werden keine weiteren Kombinationen automatisch gebildet. Bei fehlender Zuordnung zeigt die Oberfläche einen Hinweis. Für Tests mit erforderlichem Vertriebsbereich ist ein Start ohne gültige Auswahl ausgeschlossen.
- Pro ausgewählter Kombination und beteiligter Suite entsteht eine Ausführung mit eigenen Daten, eigenem Ausführungszustand und, soweit von RF geliefert, eigenem Ergebnis. Kunde und Produkt können je Kombination abweichen. RF erhält die vier Kennungen als getrennte Variablen. Folgesuites erhalten nur Vorgängerwerte derselben Kombination im selben Lauf.
- Web und Pipeline validieren die Kombinationen vor dem Start gegen denselben versionierten Stand. Eine ungültige Zuordnung wird mit Angabe der betroffenen Kombination gemeldet.

### Parallelität und Fehlerverhalten

- Varianten derselben Suite laufen standardmäßig nacheinander. Parallelität wird pro Suite ausdrücklich aktiviert. Freie Runner, zulässige Mehrfachanmeldungen, Abhängigkeiten und bekannte Datenkonflikte begrenzen die Ausführung.
- **Exklusive Testdaten.** Testersteller kennzeichnen exklusiv benötigte Datenfelder. Die KI kann Felder vorschlagen. Bei zentral gesteuerten Starts reserviert die Plattform die betreffenden Datensätze der gewählten Umgebung vor der Ausführung automatisch (erst zur Laufzeit bekannte Schlüssel: Kapitel 7.1). Konkurrierende Läufe warten im Zustand „Wartend“, bis alle benötigten Daten frei sind, höchstens jedoch bis zum Ende ihres Startfensters (Kapitel 7.1).
- **Freigabe der Reservierung.** Die Reservierung gehört immer dem gesamten zentralen Lauf. Abhängige Suites desselben Laufs können sie kontrolliert übernehmen. Gleichzeitige konkurrierende Schreibzugriffe bleiben ausgeschlossen. Die Plattform gibt die Reservierung erst nach abgeschlossener Bereinigung frei, auch bei Abbruch. Scheitert die Wiederherstellung, bleibt der Datensatz bis zur erfolgreichen Bereinigung oder dokumentierten Klärung durch den Admin gesperrt. Ohne ausstehende Bereinigung erfolgt die Freigabe automatisch nach Abschluss oder Abbruch des gesamten Laufs. Nach einem Runner-Absturz prüft die Plattform vor der Freigabe den Runner-Zustand. Admins können Reservierungen manuell aufheben. Eigenständige CI/CD-Pipelines sind von der zentralen Reservierung ausgenommen. Admins koordinieren deren Datennutzung organisatorisch. Bei unbekannter Belegung verbleibt ein Überschneidungsrisiko.
- **Zeitgrenzen und Abbruch.** Für Testfälle und Benutzerkeywords die [nativen Timeouts][timeouts] verwenden. Für einen geordneten Abbruch gelten die [RF-Abbruchmechanismen][stop]. Die Laufverwaltung überwacht zusätzlich die Laufdauer je Ausführung (Laufdauergrenze, Kapitel 7.1) und erkennt blockierte Prozesse. Fehlt bei einem Prozessausfall ein vollständiges Ergebnis, den technischen Abbruch ausweisen und keine fehlenden RF-Status erfinden.
- **Wiederholungen.** Für vorübergehende technische Fehler begrenzte automatische Wiederholungen zulassen. Anzahl und Pause global konfigurieren, bei Bedarf je Applikation überschreiben. Erstaufruf und jeden Retry mit Reihenfolge am zugehörigen Schritt oder Keyword unter derselben Ausführungs-ID protokollieren. Für gefahrlos wiederholbare Prüfungen [`Wait Until Keyword Succeeds`][wait] einsetzen, sofern alle dabei erneut versuchten Fehler zulässig sind. Für differenzierte Fehlerbehandlung [`TRY/EXCEPT`][try] oder passende Bibliothekskeywords verwenden. RF-Test- und Keyword-Timeouts werden durch das Wartekeyword nicht erneut versucht.
- Die Ausführung entscheidet vor dem Retry anhand der Fehlerart, unabhängig von der späteren KI-Analyse. Beispiele für mögliche Retry-Gründe sind vorübergehende Antwortzeitüberschreitungen des Zielsystems, Verbindungsabbrüche und vorübergehende Überlastung. Bei Zertifikats-, Anmelde-, Rechte-, Konfigurations- und Fachfehlern sowie unbekannter Ursache erfolgt kein automatischer Retry.
- **Geschäftsschlüssel.** Für jede schreibende Aktion vor dem Absenden einen eindeutigen, auch nach einem Prozessausfall auffindbaren Geschäftsschlüssel hinterlegen. Er muss die fachlich beabsichtigte Operation unabhängig von der technischen Lauf-ID identifizieren. Für jede Aktion die verlässliche Prüfquelle und das Vorgehen bei fehlender Bestätigung festlegen.
- **Unklarer Schreibvorgang.** Ist etwa nach einem Timeout unklar, ob das Zielsystem einen Auftrag angelegt hat, über die REST-API prüfen, ob der Vorgang stattgefunden hat und erfolgreich war. Diese Prüfung vor einer möglichen Wiederholung gilt unabhängig von der gewählten fachlichen Prüfart. Bei bestätigtem Erfolg fortfahren. Bei verzögerter Verarbeitung genügt ein vorläufig fehlender Treffer nicht als Nachweis der Nichtausführung. Nur bei nachweislich ausgebliebener Ausführung und zulässiger Fehlerart erneut schreiben. Bei bestätigtem Misserfolg eines ausgeführten Vorgangs oder unklarem Ergebnis den Schritt als fehlgeschlagen werten und die betroffene Suite stoppen.
- **Erster endgültiger Fehler.** In jedem unabhängig zu stoppenden Robot-Aufruf [`--exitonfailure`][stop] verwenden. Beim ersten fehlgeschlagenen Test endet der gesamte betreffende Aufruf. Unabhängige Aufrufe laufen weiter. RF führt die vorgesehenen Teardowns standardmäßig aus. Aus dem Abbruch resultierende Folgekennzeichnungen lösen keine zusätzlichen Ursachenanalysen aus. Für die Zählung gilt Ziel 5.
- **Vollständiger Neustart.** Nach einem endgültigen Fehler oder Abbruch wird die betroffene Suite für die gewählte Variante bei einem erneuten Start vollständig von Beginn an ausgeführt. Der Start erhält eine neue Lauf-ID und für alle neu geplanten Ausführungen neue Ausführungs-IDs. RF wählt die gesamte Suite über [`--suite`][selection] aus und durchläuft Suite-Setup und sämtliche Testfälle nach den regulären Fehlerregeln. Bereits erfolgreiche Tests werden nicht ausgelassen. Der alte Lauf bleibt als eigenes Ergebnis erhalten. Eine Einzelauswahl von Tests bleibt als unabhängige Diagnose möglich.
- **Eingaben beim Neustart.** Ein Einzelstart verwendet die eigenen Testdaten der Suite. Sind zwingend Vorgängerdaten im Scope erforderlich, wird der Scope neu gestartet. Frühere Laufzeitwerte und Ergebnisse dienen nicht als Eingabe. Der Geschäftsschlüssel dient beim Neustart ausschließlich der Duplikatprüfung. Eine bereits bestätigte Buchung darf nicht erneut ausgeführt werden. Solange sich ein früherer Schreibvorgang nicht eindeutig klären lässt, bleibt das Schreiben gesperrt. Der vollständige Neustart gilt auch dann. Die begrenzten technischen Retries innerhalb eines laufenden Tests bleiben unverändert.

### Datenbereinigung

Technische Ressourcen in den [nativen Teardowns][teardown] freigeben. Die fachliche Bereinigung wird gemeinsam mit dem Test definiert. Die KI unterstützt den Autor dabei. Alle erzeugten Datensätze mit Zielsystem und eindeutiger Kennung protokollieren. Die Bereinigung erfolgt nach Ende des gesamten Laufs, auch bei Fehlschlag oder Abbruch.

| Datenart | Aktion |
| --- | --- |
| Neu angelegte Testdaten | Die vom Lauf erzeugten Datensätze gezielt bereinigen. |
| Unveränderte Bestandsdaten | Keine Aktion. |
| Veränderte Bestandsdaten | Nur bei ausdrücklich definierter Wiederherstellung den ursprünglichen Zustand vor der Änderung sichern und anschließend wiederherstellen. |
| Nicht löschbare Geschäftsvorgänge | Die vorgesehene Stornierung oder fachliche Gegenbuchung ausführen. |

Fehlschläge je Datensatz als eigene Bereinigungsfehler protokollieren und gemäß Ziel 5 melden. Das ursprüngliche fachliche Testergebnis bleibt erhalten. Fehlgeschlagene Bereinigungsaktionen lassen sich separat erneut starten. Bereits erledigte Aktionen, insbesondere Gegenbuchungen, dürfen dabei nicht doppelt ausgeführt werden. Für Löschaktionen im geführten Probelauf gelten die Bestätigungen aus Ziel 2.

## 2. KI-gestützte Testerstellung und Testpflege

### Wege zum ausführbaren Test

| Ausgangspunkt | Funktion der KI |
| --- | --- |
| Vorhandene Dokumentation | Testbeschreibungen aus SAP-Werkzeugen, Confluence oder Word einschließlich Screenshots, Prüfschritten und Daten auswerten. Fehlende Angaben im Dialog klären. |
| Beschreibung in natürlicher Sprache | Aus einem freien Auftrag den Ablauf entwickeln. Hinterlegte OpenAPI-Beschreibungen, APIs und Metadaten prüfen, bei Bedarf sichtbar durch die Anwendung navigieren und gezielt nachfragen. |
| Aufgezeichneter Prozess | Einen vom Menschen im Browser ausgeführten Prozess betriebssystemunabhängig aufnehmen, analysieren und die reproduzierbaren Schritte als nativen Test abbilden. |
| Fehlgeschlagener Testlauf | Aus dem Analyseergebnis die kleinste erforderliche Änderung am bestehenden Test vorschlagen. Fachliches Prüfziel und Prüfkriterien erhalten. Keine proaktive Überwachung von Änderungen oder Deployments zur Erzeugung von Anpassungsvorschlägen. |

### Prozessaufzeichnung im Browser

Die erste Ausbaustufe nutzt vorhandene Aufzeichnungswerkzeuge aus dem Umfeld der eingesetzten Browserbibliothek für SAP Fiori, Salesforce im Web und weitere Webanwendungen.

- Klicks, Eingaben, Dropdown-Felder, Tabellen, Fenster- und Tabwechsel, eingebettete Frames sowie Datei-Uploads und Downloads erfassen.
- Bei Mehrfaktorauthentifizierung eine kontrollierte manuelle Übergabe oder geeignete Testauthentifizierung vorsehen. Native Windows-Anwendungen und SAP GUI Desktop gehören zu einer späteren Ausbaustufe.
- Die KI erkennt fachliche Schritte, extrahiert variable Eingaben, identifiziert wiederverwendbare Keywords, schlägt Erfolgskriterien vor und erzeugt native RF-Tests. Nicht reproduzierbare Aktionen werden im Entwurf sichtbar markiert und mit dem Anwender geklärt.

### Erstellung und Prüfung im Dialog

1. Die KI berücksichtigt vorhandene Tests, Fachbegriffe, Geschäftsprozesse und Namenskonventionen. Sie trennt Daten von Testlogik, verwendet passende Keywords wieder und bildet bei Bedarf neue, sinnvoll abgegrenzte Bausteine. Bei der Prozessaufnahme klärt sie das Erfolgskriterium jedes Prüfschritts. Ist es unklar, fragt sie gezielt nach. Der Anwender kann das maßgebliche UI-Element markieren oder benennen und bei einer REST-Prüfung die Quelle des benötigten Werts zeigen.
2. Sie erzeugt native Robot-Framework-Tests und eine verständliche fachliche Beschreibung. Anwender können das Ergebnis prüfen und nachbearbeiten. Die KI erkennt doppelte Fälle oder Bausteine und schlägt Zusammenführungen vor.
3. **Statische Prüfung.** Bei Erstellung und Bearbeitung den [RF-Dry-Run mit `--dryrun`][dry] verwenden. Er prüft die Teststruktur und Keyword-Aufrufe im von RF unterstützten Umfang. Bibliothekskeywords werden dabei nicht ausgeführt. Die KI erläutert erkannte Probleme und schlägt Korrekturen vor.
4. **Geführter Probelauf.** Für die Prüfung realer UI-Reaktionen und Folgemasken die Tests mit RF in der gewählten, autorisierten Testumgebung ausführen. Das Anlegen von Daten erfordert die Zustimmung des Menschen. Das Löschen erfordert zusätzlich einen geeigneten Skill und eine eigene Bestätigung. Ohne Zustimmung bleibt die Aktion aus, davon abhängige Schritte gelten fachlich als ungeprüft. Reguläre automatisierte Läufe folgen den Datenregeln aus Ziel 1. Der geführte Probelauf reserviert keine Datensätze. Die Oberfläche warnt vor dem Start, dass reguläre Läufe auf denselben Daten gestört werden können. Identität und Laufart der Prüfungen regelt Kapitel 7.1.

Die Bedienung soll nach einer Einführung durch die IT ohne tiefe Programmierkenntnisse möglich sein. Die Regeln für Entwürfe und Freigaben stehen in den Zielen 4 und 6.

### Ausführung KI-generierter Tests in Docker

- KI-generierte Entwürfe werden bereits zur statischen Prüfung und bei jedem Probelauf in einem eigenen, technisch eingeschränkten Docker-Container ausgeführt. Das gilt auch bei einem Start aus einer Pipeline. Der Container enthält den Robot-Runner und die zugelassenen Bibliotheken. Die bestehenden Testsysteme, beispielsweise QS, bleiben außerhalb des Containers.
- Der Runner verwendet ein freigegebenes Image, läuft ohne Root-Rechte oder privilegierten Modus und erhält keinen Zugriff auf den Docker-Socket oder beliebige Verzeichnisse des Hosts. Testquellen werden schreibgeschützt eingebunden. Schreibzugriff ist auf das Arbeits- und Ergebnisverzeichnis des Laufs begrenzt.
- Vor der Ausführung eines Entwurfs prüft der Runner die verwendeten Bibliotheken, Ressourcen und ausführbaren Erweiterungen gegen die zugelassenen Komponenten. Ungeprüfter Python-Code, freie Systembefehle und unzulässige dynamische Aufrufe sind gesperrt. Die technische Isolation gilt unabhängig vom Inhalt des generierten Tests.
- Der Probelauf darf ausschließlich die für die gewählte Testumgebung zugelassenen Ziele und benötigten technischen Dienste erreichen. Er verwendet Testkonten mit den erforderlichen Rechten. Produktivzugänge werden weder bereitgestellt noch per Netzwerk zugelassen. Die statische Prüfung benötigt keine Zugangsdaten zu den Zielsystemen.
- Nach dem Lauf werden die vorgesehenen Ergebnisse gesichert und der Container entfernt. Die Bereinigung der im externen Testsystem angelegten Daten folgt Ziel 1. Das Entfernen des Containers allein löscht keine QS-Daten.

Technische Referenz für die Isolation ist die [Docker-Dokumentation zur Container-Sicherheit](https://docs.docker.com/engine/security/).

## 3. Intelligente Fehlerursachenanalyse

### Vom Fehler zum Befund

1. **Auslösen.** Nach Abschluss einer fehlgeschlagenen Suite je Variante startet die Analyse automatisch, sobald die Rohdaten vorliegen. Fehlt nach einem technischen Abbruch die vollständige Ergebnisdatei, erstellt die Plattform aus verfügbaren Runner-Ereignissen einen technischen Fehlerbericht mit Abbruchgrund und fehlenden Belegen. Fehlende RF-Ergebnisse werden nicht ergänzt. Die Analyse läuft außerhalb von Robot Framework und wartet nicht auf andere Suites des Scopes.
2. **Klassifizieren.** Zuerst suite-spezifische Regeln prüfen, danach applikationsspezifische und zuletzt globale. Innerhalb jeder Ebene gilt die vom Admin festgelegte Priorität. Der erste eindeutige Treffer entscheidet. Bei fehlender oder widersprüchlicher Zuordnung bewertet die KI die Belege. Bleibt die Ursache unklar, lautet die Einstufung „Unbekannte Ursache“. Die Entscheidung über technische Retries erfolgt unabhängig davon während der Ausführung gemäß Ziel 1.
3. **Ursache prüfen.** Soll und Ist, Screenshots, Anwendungsprotokolle, API-Anfragen und Antworten auswerten. Über freigegebene Lesezugriffe Daten, Salesforce-Metadaten, SAP- und CPI-Protokolle sowie Konfigurationsbeschreibungen aus Git hinzuziehen. Für die Übermittlung an externe KI-Dienste gelten die Regeln aus Ziel 6.
4. **Fehlende Belege beschaffen.** Erst die verfügbaren Fähigkeiten ausschöpfen. Fehlt der Zugriff, den Menschen gezielt um Mithilfe bitten. Nach Zustimmung erläutern, wo er Informationen findet und wie er Screenshots, Konfigurationen oder Text bereitstellen kann.
5. **Ergebnis belegen.** Geprüfte Quellen, Prüfschritte und Befunde zusammenführen. Fakten und Interpretation klar trennen. Bleibt die Ursache offen, dies ausdrücklich benennen und die fehlenden Nachweise aufführen.

Admins können Regeln ohne Programmierung erweitern, priorisieren, versionieren, an historischen Läufen prüfen und zurücknehmen. Die KI darf aus wiederkehrenden Mustern neue Regeln vorschlagen. Über die Übernahme entscheidet der Admin.

### Fehlerklassen

Die Beispiele dienen als Hinweise. Die Zuordnung richtet sich nach der belegten Ursache.

| Klasse | Beispiel |
| --- | --- |
| Technischer Fehler | Netzwerkunterbrechung |
| Anwendungsfehler | Interner Serverfehler der Anwendung |
| Fachlicher Fehler | Falsch berechneter Rechnungsbetrag |
| Testdatenfehler | Benötigter Kunde fehlt |
| Testautomatisierungsfehler | Veralteter Selektor für ein UI-Element |
| Berechtigungsfehler | Fehlende SAP-Berechtigung |
| Konfigurationsfehler | Falsche Zieladresse |
| Authentifizierung | MFA-Frist abgelaufen oder Ansprechperson fehlt |
| Infrastrukturfehler | Ausgefallener Runner |
| Zeitgrenze erreicht | Ausführung überschreitet die Laufdauergrenze oder wartet zu lange auf einen exklusiven Schlüssel. Die Plattform setzt die Klasse deterministisch ohne KI. |
| Unbekannte Ursache | Belege reichen für keine eindeutige Zuordnung aus |

### Folgeaktionen unter menschlicher Kontrolle

Der Analyseagent arbeitet ausschließlich lesend. Er verändert weder Tests noch Anwendungsdaten, Code oder Konfigurationen. Seine Ausgabe enthält neben dem Befund nach Möglichkeit eine konkrete Handlungsempfehlung.

- **Manuelle Prüfung oder Korrektur.** Anwendung und Datensatz direkt verlinken, soweit möglich, und die erforderlichen Schritte beschreiben.
- **Übergabe.** Einen konkreten Auftrag mit Befund und Belegen für einen spezialisierten Teständerungs- oder Entwicklungsagenten vorbereiten. Der Mensch entscheidet über die Weitergabe.
- **Jira.** Vor einer Neuanlage ausschließlich offene Tickets auf ähnliche Ursachen prüfen. Treffer mit Status, Ähnlichkeit und Link zeigen. Der Benutzer kann ein Ticket verknüpfen, ergänzen oder einen neuen Entwurf mit Fehlerbeschreibung, Belegen und Reproduktionsschritten bearbeiten. Jede Schreibaktion erfordert seine ausdrückliche Freigabe und einen dafür berechtigten Skill oder MCP-Zugang.

## 4. Skalierbarkeit und Wartbarkeit über Teams hinweg

### Struktur, Suche und Auswirkungsanalyse

- Suites entlang von Geschäftsprozessen organisieren. Ein Testfall hat ein eigenständiges Prüfziel und besteht aus Testschritten. Wiederverwendbare [Benutzerkeywords][keywords] in gemeinsamen [Resource-Dateien][resource] pflegen. Tests einmal definieren und über native [Tags][selection] wie Applikation, Priorität und Testart gruppieren.
- Jedem Testfall einen verantwortlichen Benutzer zuordnen können. Die Verantwortung verleiht keine zusätzlichen Rechte.
- Die Oberfläche zeigt die fachliche Struktur und die zugehörigen Schritte aus den nativen Robot-Dateien. Admins können diese direkt auf Dateiebene bearbeiten.
- Eine semantische Suche findet Tests anhand des beschriebenen Verhaltens. Die erweiterte Suche ermittelt auch indirekte Prüfungen, etwa welche Tests eine bestimmte Salesforce-Validierungsregel auslösen würden.
- Direkte und verschachtelte Verwendungen gemeinsamer Bausteine sichtbar machen. Vor der Übernahme einer Änderung die betroffenen Tests und Suites ermitteln und die fachlichen Auswirkungen mit KI bewerten. Redundante, veraltete oder wartungsintensive Tests kennzeichnen.
- Weitere Applikationen, Schnittstellen und Technologien sollen sich ohne grundlegenden Umbau der bestehenden Tests anbinden lassen.

Für jede untersuchte Änderung zeigt die Auswirkungsanalyse direkt und indirekt betroffene Tests und Suites, verwendete Keywords, relevante Eingabedaten, die Begründung je Zuordnung und empfohlene Regressionstests. Das gilt auch für Änderungen an externen Regeln, etwa einer Salesforce-Validierungsregel. Die KI führt keine eigenständigen Teständerungen durch.

| Einstufung | Grundlage |
| --- | --- |
| Sicher betroffen | Direkte oder anderweitig eindeutig nachgewiesene Abhängigkeit |
| Wahrscheinlich betroffen | Indirekte fachliche oder technische Abhängigkeit mit plausibler Wirkung |
| Möglicherweise betroffen | Hinweise ohne ausreichenden Nachweis, etwa bei dynamischen Keyword-Aufrufen |

### Versionen und Freigabe

**Git ist die einzige verbindliche Quelle für Testdefinitionen.** Alle Suites, Testfälle und gemeinsamen Bausteine müssen vollständig aus dem Repository ausführbar sein. Änderungen über die Oberfläche werden in Git eingecheckt. Historie und Wiederherstellung früherer Stände müssen verfügbar sein.

- **Parameter und Scopes.** Scope-Definitionen einschließlich Abhängigkeiten, Parameterdefinitionen und feste, nicht vertrauliche Werte in Git versionieren. Admins pflegen die Parameter über die Oberfläche. Die Versionierung erfolgt automatisch im Hintergrund.
- **Keyword-Versionen.** Jede Suite bindet gemeinsame Keywords über native [Resource-Imports][resource] und Bibliotheksimporte ein. Der freigegebene Git-Stand und die festgelegten Bibliotheksversionen bestimmen die konkrete Fassung einschließlich indirekter Abhängigkeiten. Sollen Suites unterschiedliche Fassungen verwenden, bleiben diese unter eindeutigen Importpfaden verfügbar. Neue Fassungen werden erst durch ausdrückliche Übernahme wirksam.
- **Laufdaten und Geheimnisse.** Dynamisch erzeugte Werte und tatsächlich verwendete Laufparameter geschützt in den Ergebnisdaten erfassen. Passwörter, Tokens und API-Schlüssel ausschließlich aus der Geheimnisverwaltung beziehen.

**Freigabe für den regulären Betrieb über die Weboberfläche**

| Urheber des Entwurfs | Erforderliche Freigabe | Aktivierung |
| --- | --- | --- |
| Fachanwender | Der Admin muss jede neue oder geänderte Fassung ausdrücklich freigeben. | Erst nach Freigabe durch den Admin möglich. Der Admin kann beide Aktionen verbinden. |
| Admin ohne angeforderte Fachprüfung | Keine Freigabe durch einen Fachanwender erforderlich. | Der Admin kann den Stand direkt aktivieren. |
| Admin mit angeforderter Fachprüfung | Der vom Admin angefragte Fachanwender muss den vorgelegten Stand freigeben. | Der Admin aktiviert den fachlich freigegebenen Stand. |

- Jede Änderung erzeugt einen getrennt prüfbaren Entwurf. Die aktive Version bleibt verfügbar. Diese Regel gilt auch für gemeinsam verwendete Keywords.
- Fachanwender reichen eigene Entwürfe beim Admin ein (gemischte Autorschaft: Kapitel 7.1). Nur bei einer ausdrücklichen Anfrage eines Admins können sie dessen Entwurf freigeben oder zur Überarbeitung zurückgeben. Eine offene oder abgelehnte erforderliche Freigabe sperrt die Aktivierung.
- Jede Freigabe gilt ausschließlich für den geprüften Git-Stand. Bei Änderungen ist die erforderliche Prüfung für den neuen Stand durchzuführen. Urheber, Anforderung der Prüfung, Entscheidung, Zeitpunkt und Git-Stand bleiben nachvollziehbar.
- Nur der Admin kann Versionen für künftige reguläre Webstarts aktivieren oder deaktivieren. Laufende Tests bleiben unverändert. Neue gemeinsame Keywords werden erst nach ausdrücklicher Übernahme wirksam.
- Der Admin kann Statusbezeichnungen ändern oder ergänzen. Dies ändert keine Freigaberegel. Eine eigenständige Pipeline wählt ihren Git-Stand unabhängig vom Aktivstatus der Weboberfläche.

## 5. Einfaches Reporting und transparente Testqualität

**Architekturgrundsatz.** [Native Ergebnisdateien, Logs und Berichte][output] sowie [Rebot][rebot] bilden die Grundlage. Für laufübergreifende Dashboards, frei konfigurierbare Reports und historische Auswertungen ist lokal betriebenes Metabase verpflichtend. Eigenentwicklungen für verbleibende Lücken begründen.

### Dashboard und Berichte

- Ein gemeinsames Dashboard zeigt die letzten Läufe, Gesamtstatus, Ergebnisse je Applikation und Suite, Stabilität, Laufzeittrends und offene Fehleranalysen. Die Version jeder beteiligten Applikation wird je Lauf erfasst und in Trends angezeigt.
- Vom Dashboard über den Bericht bis zum konkreten Testschritt, seiner Fehlerursache und den Belegen navigieren. Alle angemeldeten Anwender erhalten anwendungsübergreifend dieselbe Detailtiefe.
- Anwender stellen Berichte und Dashboards mit den Standardfunktionen von Metabase ohne Programmierung zusammen. Für Exporte gelten die verfügbaren Standardformate.
- Ein KI-Agent beantwortet frei formulierte Fragen zu historischen Ergebnissen, Fehlerhäufungen und Zusammenhängen anhand der vorhandenen Daten. Eine pauschale Testabdeckungsquote ohne vollständige Referenzbasis ist ausgeschlossen.

### Gemeinsame Reports und Abfragen in natürlicher Sprache

Alle angemeldeten Portalnutzer haben unabhängig von Rolle, Verantwortung und App-Zuordnung dieselben Reportrechte über alle Anwendungen. Sie können dieselben zentralen Reports und Dashboards öffnen, filtern, auswerten, exportieren, eigene Auswertungen zusammenstellen und per Prompt abfragen. Keine zusätzliche rollen-, zeilen-, spalten- oder anwendungsspezifische Autorisierung in Metabase entwickeln. Native SQL-Abfragen sind in Metabase für alle Nutzer und für das technische Konto gesperrt. Auswertungen entstehen mit dem Query Builder und gespeicherten Fragen. Eine Synchronisation der Portalrollen, Metabase-SSO, Entra-Anbindung von Metabase und ein Nachbau fehlender Berechtigungsfunktionen sind außerhalb des Umfangs. Das Portal legt für jeden aktiven Portalnutzer ein persönliches lokales Metabase-Konto in genau einer gemeinsamen Gruppe an und deaktiviert es, sobald das Portalkonto gesperrt oder gelöscht wird. Die Kontoverwaltung nutzt dafür einen eigenen Metabase-Administratorzugang, der ausschließlich diesem Dienst gehört. Eine Rotation ist bewusst nicht vorgesehen. Das Risiko ist dokumentiert. Nutzer melden sich für die Metabase-Oberfläche zusätzlich mit ihrem persönlichen Metabase-Konto an. Der Bericht-fragen-Pfad verwendet ein einziges technisches, lesendes Metabase-Konto, das ein Admin einmalig autorisiert. Ist dieser Zugang nicht stabil betreibbar, entfällt „Bericht fragen“ ohne Ersatzzugriff auf die Datenbank. Manuelle Metabase-Berichte bleiben verfügbar. Der Portalzugang bleibt authentifiziert. Keine öffentlichen Berichtslinks. Administration, Testausführung, Live-Sitzungen und Freigaben bleiben separat geschützt.

Das Portal bietet im Reporting „Bericht fragen“ an. Der Report-Skill nutzt den internen MCP-Server von Metabase für Suche, Abfrage und Visualisierung. Nutzer können bestehende Berichte befragen und neue Ad-hoc-Auswertungen durch Folgefragen verfeinern. Antworten nennen Zeitraum, aktive Filter, Kennzahl, Datenstand und eine prüfbare Quelle. Bei unklarer Auswahl nachfragen. Leere Daten, fehlende Historie und technische Ausfälle unterscheiden. Der Promptpfad ist lesend. Dauerhafte Berichte werden über die regulären Metabase-Funktionen erstellt. Bei KI- oder MCP-Ausfall bleiben manuelle Metabase-Berichte verfügbar.

### Laufüberwachung und Stabilität

- **Native Ergebnisse.** Die von RF gelieferten Status, Tags und Fehlermeldungen aus [`output.xml`][output] unter Beachtung des Geheimnisschutzes übernehmen. Die von RF berechneten Suite- und Testergebnisse bleiben unverändert. `SKIP` und `NOT RUN` nur dort anzeigen, wo RF sie liefert.
- **Prozessbericht.** Beim [geordneten vorzeitigen Stopp][stop] erhalten verbleibende Tests von RF `FAIL` und das Tag `robot:exit`. Diese Fälle gesondert als abbruchbedingt nicht ausgeführt anzeigen und bei der Zahl eigenständiger Fehler ausnehmen. Den auslösenden Fehler einmal analysieren. Regulär übersprungene Tests und vor dem Start blockierte Folgesuites getrennt ausweisen. Für blockierte Suites entsteht kein RF-Ergebnis.
- **Suite-Setup und Suite-Teardown.** Jeden belegten gemeinsamen Setup- oder Teardown-Fehler als eine Ursache zählen und einmal analysieren, auch wenn RF dadurch mehrere Tests auf FAIL setzt. Einen eigenständigen Testfehler und einen späteren Teardown-Fehler getrennt erfassen. Native Status bleiben erhalten. Die fachliche Datenbereinigung folgt weiterhin Ziel 1.
- **Laufverwaltung.** Den aktuellen Schritt über die [Listener-Schnittstelle][listener] innerhalb der Zielzeit aus Kapitel 7 anzeigen. Ausführungszustand und fachliches Gesamtergebnis getrennt darstellen.
- Runner, Schnittstellen und Testumgebungen regelmäßig unabhängig von Testläufen prüfen. Erreichbarkeit, Antwortverhalten, Anmeldung und Laden der Startseite berücksichtigen. Prüfintervalle, Zeitgrenzen und Fehlversuche sind einstellbar. Grün bedeutet funktionsfähig, Gelb eingeschränkt, Rot wiederholt ausgefallen und Grau ohne aktuelle Prüfdaten. Runner-Auslastung getrennt anzeigen.
- Gesamtdauer aus dem nativen Keyword-Ergebnis übernehmen. Technische Reaktionszeit je fachlichem Schritt gesondert messen. Die Reaktionszeit beginnt mit der Aktion und endet mit der erwarteten Systemreaktion. Künstliche Wartezeiten des Tests bleiben außen vor.

#### Ausführungszustand und Gesamtergebnis

| Zustand | Bedeutung |
| --- | --- |
| Geplant | Der Startzeitpunkt liegt in der Zukunft. |
| Wartend | Vorgänger oder Ressourcen fehlen noch. Fristen und Bereitschaft regelt Kapitel 7.1. |
| Laufend | Die Ausführung ist aktiv. |
| Abgeschlossen | Die Ausführung ist regulär beendet, auch bei fehlgeschlagenen Tests. |
| Abgebrochen | Ein manueller oder technischer Stopp hat die Ausführung selbst beendet. Grund getrennt ausweisen. |
| Blockiert | Eine endgültig unerfüllte Abhängigkeit verhindert den Start dieser Ausführung. |
| Verpasst | Eine startbereite Ausführung konnte innerhalb ihres Startfensters (Kapitel 7.1) nicht starten. Ein vollständig verpasster Lauf erhält das Gesamtergebnis „Nicht ausgeführt“. Bei einzeln verpassten Vorgängern werden abhängige Suites endgültig blockiert. Unabhängige Suites laufen weiter. |

**Blockiert** ist ein endgültiger Zustand der betroffenen Ausführung vor dem RF-Start. Er tritt ein, wenn ein Vorgänger gemäß Kapitel 1 die Ausführung endgültig verhindert oder ein zwingender Übergabewert fehlt. Der Planer wechselt aus Geplant oder Wartend direkt nach Blockiert und speichert Ausführungs-ID, Ursache, ursprüngliche Quellausführung und gegebenenfalls das fehlende Feld. Die Sperrwirkung wird nur entlang abhängiger Zweige derselben Variante weitergegeben. Vorübergehend belegte Ressourcen führen zu Wartend. Eine bereits laufende Ausführung kann nicht mehr blockiert werden.

Bei einem Abbruch bleibt die unmittelbar gestoppte Ausführung Abgebrochen. Noch nicht gestartete Folgesuites, die deshalb nicht laufen dürfen, werden Blockiert. Verpasst bezeichnet das abgelaufene eigene Startfenster. Bei einem vollständig verpassten Gesamtstart gilt die Verpasst-Regel für den gesamten Start. Endzustände sind Abgeschlossen, Abgebrochen, Verpasst und Blockiert. Kein erneuter Start aus einem Endzustand unter derselben Ausführungs-ID.

Eine Blockierung erzeugt keinen RF-Aufruf, keinen RF-Status, keine eigene Fehlerursache für die Fehlerzählung und keine zweite Ursachenanalyse. Die Oberfläche verlinkt auf den auslösenden Vorgang. Der Abschluss und die Benachrichtigung warten bei blockierten Ausführungen auf keine Ergebnisdatei. Das Gesamtergebnis folgt weiterhin der Prioritätstabelle.

Bei Laufende die folgende Tabelle von oben nach unten auswerten. Die erste zutreffende Zeile bestimmt das Gesamtergebnis. Blockierungen, Abbruchgründe und Bereinigungsfehler bleiben separat sichtbar.

| Gesamtergebnis | Bedingung |
| --- | --- |
| Fehlgeschlagen | Mindestens ein endgültiger Testfehler liegt vor. Reine Abbruchfolgen zählen nicht. |
| Nicht ausgeführt | Keine fachliche Prüfung wurde durchgeführt. |
| Unvollständig | Mindestens eine Prüfung fand statt, aber erforderliche Prüfungen fehlen und es liegt kein endgültiger Testfehler vor. |
| Erfolgreich | Alle erforderlichen Prüfungen waren erfolgreich. |

#### Instabilität und Laufzeitbewertung

Vergleichbar sind Ausführungen desselben Testfalls und Prüfschritts mit gleicher Testversion, Applikation und Applikationsversion, Umgebung sowie gleichem Buchungskreis und Vertriebsbereich.

**Instabilität.** Das einstellbare Fenster umfasst die letzten drei oder fünf vergleichbaren Ausführungen. Kommen darin sowohl erfolgreiche als auch fehlgeschlagene Ergebnisse vor, den Test als potenziell instabil kennzeichnen. Abbruchfolgen, Zeitgrenzabbrüche, blockierte und übersprungene Fälle zählen nicht als Testfehler. Ergebnisfolge, Zeitraum, Hänger und Retries anzeigen. Die KI untersucht Ursachen und Zusammenhänge.

**Laufzeit.** Als Referenz den Median der letzten fünf erfolgreichen vergleichbaren Ausführungen vor der aktuellen Messung verwenden (Nettodauer ohne menschliche Wartezeiten, Kapitel 7.1). Die prozentuale Abweichung beträgt `100 × (aktuelle Dauer − Median) / Median`. Nur gleichartige Messgrößen vergleichen. Die Bewertung ändert kein Testergebnis.

| Bedingung in Prüfungsreihenfolge | Bewertung |
| --- | --- |
| Timeout, auch ohne Vergleichsdaten | Rot · kritisch |
| Weniger als fünf Vergleichswerte oder kein positiver Median | Grau · keine Bewertung |
| Absolute Verlängerung unter der konfigurierten Mindestabweichung oder höchstens 20 % langsamer | Grün · normal |
| Mehr als 20 % bis einschließlich 50 % langsamer | Gelb · auffällig |
| Mehr als 50 % langsamer | Rot · kritisch |

Der Admin kann die prozentualen Grenzen und die absolute Mindestabweichung ändern. Die Mindestabweichung verhindert Fehlalarme bei sehr kurzen Schritten.

### Ergebnisdaten und Aufbewahrung

Die zentrale Ergebnisdatenbank führt Läufe beider Runner-Pools zusammen. Der Admin kann die Fristen je Datenart zentral konfigurieren.

| Ebene | Inhalt |
| --- | --- |
| 1 – Übersicht | Überschrift, Gesamtergebnis, Fehlerklasse und Kurzursache |
| 2 – Ablauf und Analyse | Schritte, Status, Soll und Ist, verwendete Parameter, ermittelte UI-Werte und deren Herkunft, Lauf- und Reaktionszeiten, Retries, Fehlerkette, geprüfte Stellen und Links |
| 3 – Rohdaten | Screenshots, Protokolle, API-Eingaben und Antworten. Nach Fristablauf zwingend löschen. |

Für langfristige Trends die Ablaufdaten vor der Löschung verdichten und die Kennzahlen mit eigener, längerer Frist aufbewahren. Dazu gehören Minimum, Maximum, Mittelwert, Median und 95. Perzentil der Laufzeiten, Anzahl der Läufe, Erfolgs- und Fehlerquoten, Fehlerarten, Retries und Stabilitätsverlauf. Testfall, Schritt, Version, Umgebung und die Kombination aus Buchungskreis und Vertriebsbereich bleiben unterscheidbar.

| Datenart | Standardfrist |
| --- | --- |
| Screenshots | 30 Tage |
| Technische Protokolle | 30 Tage |
| API-Anfragen und Antworten | 30 Tage |
| Detaillierte Testergebnisse | 180 Tage |
| KI-Fehleranalysen | 180 Tage |
| Ergebnisübersichten | 2 Jahre |
| Verdichtete statistische Kennzahlen | 5 Jahre |

Vor Fristablauf die erforderlichen Kennzahlen verdichten. Die tägliche automatische Bereinigung entfernt abgelaufene Inhalte einschließlich Suchindexeinträgen und berücksichtigt abgeleitete Kopien sowie Sicherungen. Bei einer Wiederherstellung dürfen abgelaufene Inhalte nicht erneut zugänglich werden. Länger aufbewahrte Übersichten und Analysen dürfen keine Kopien abgelaufener Rohdaten enthalten. Die Oberfläche kennzeichnet fristbedingt nicht mehr verfügbare Details. Fristen weiterer Datenarten regelt Kapitel 7.1.

### Benachrichtigungen

Benachrichtigungen sind standardmäßig aus. Benutzer abonnieren in ihrem Profil Applikationen, Tags, Suites oder einzelne Testfälle. Sie wählen E-Mail oder Microsoft Teams und die Stufe **Nur bei Fehlern** oder **Immer**.

Sobald alle ausgewählten Varianten einer Suite einen Endzustand erreicht haben, versendet die Plattform je Benutzer, Suite, Lauf und Kanal höchstens eine reguläre Zusammenfassung. Mehrere passende Abonnements zusammenführen. Bei Testfall-Abonnements nur abonnierte Fälle berücksichtigen. Die Nachricht enthält das Gesamtergebnis, die erfolgreichen und fehlgeschlagenen Schritte sowie einen direkten Ergebnislink. Sie wartet weder auf andere Suites noch auf die KI-Analyse. Es gibt keinen automatischen regelmäßigen Berichtsversand.

| Ereignis | Nur bei Fehlern | Immer |
| --- | --- | --- |
| Erfolgreich | Nein | Ja |
| Fehlgeschlagen | Ja | Ja |
| Blockiert | Ja | Ja |
| Technisch abgebrochen | Ja | Ja |
| Manuell abgebrochen | Nein | Ja |
| Übersprungen | Nein | Ja |
| Verpasst | Ja | Ja |
| Bereinigungsfehler | Ja | Ja |

Bei vollständig verpasstem Start ermittelt die Plattform die betroffenen Abonnements anhand der geplanten Auswahl und verlinkt den verpassten Lauf. Sie wartet auf keine RF-Ergebnisdatei. Bei gemischten Varianten genügt ein für die gewählte Stufe relevantes Ereignis. Ein erst nach dem Abschluss der Suite erkannter Bereinigungsfehler wird als eigener Hinweis mit Bezug auf das betroffene Ergebnis gemeldet. Die reguläre Zusammenfassung wird nicht erneut versandt.

## 6. Unterstützung menschlicher und maschineller Anwender

### Benutzer und Berechtigungen

Zum Start genügt die Anmeldung mit Benutzername und Passwort. Die spätere Umstellung auf Single Sign-on über Microsoft Entra ID ist im Design vorzusehen.

Die Anwendung hat genau zwei Rollen. Jeder Benutzer ist entweder **Admin** oder **Fachanwender**.

| Rolle | Aufgaben und Befugnisse |
| --- | --- |
| Admin | Tests entwerfen, erproben, bearbeiten, löschen, versionieren, ausführen und aktivieren. Entwürfe der Fachanwender freigeben oder zurückgeben. Für eigene Entwürfe bei Bedarf die Freigabe durch einen Fachanwender anfordern. Alle verwalteten Läufe abbrechen. Zeitpläne und Deployment-Regeln verwalten. Benutzer, Applikationen, Umgebungen, Zielverbindungen, Runner, Startprofile, Auslöser, Parameter, Datenquellen, Agenten, Skills und MCP-Server verwalten. |
| Fachanwender | Eigene manuelle Läufe und Proben bei vollständiger aktueller Zuordnung abbrechen. Für zugeordnete Applikationen Tests und Suites starten, mit der KI Tests entwerfen und erproben sowie Änderungen dem Admin zur Freigabe vorlegen. Entwürfe des Admins ausschließlich auf dessen Anforderung fachlich prüfen und freigeben oder zurückgeben. |

**Gemeinsame Einsicht.** Der kleine zugelassene Benutzerkreis besitzt bereits Zugriff auf die betreffenden Geschäftsdaten. Beide Rollen dürfen deshalb für alle Applikationen sämtliche Testergebnisse und KI-Analysen einschließlich Belegen und enthaltener Geschäftsdaten einsehen. Die Einsicht erfordert keine Applikationszuordnung. Der Geheimnisschutz bleibt verbindlich.

**Applikationszuordnung.** Bei Fachanwendern bestimmt die Zuordnung den Umfang der ausführbaren und bearbeitbaren Tests. Für anwendungsübergreifende Starts und Probeläufe müssen alle beteiligten Applikationen zugeordnet sein. Es gibt keine gesonderten Autoren-, Ausführungs- oder Freigaberollen. Technische Schnittstellen erhalten ausschließlich die nachfolgend beschriebenen Funktionen.

### Layout der Weboberfläche (ACCESS-020)

Das [Mockup](mockups/Mockup-Layout.pdf) legt das Grundlayout aller Seiten nach der Anmeldung fest. Die folgenden Bedienregeln konkretisieren die Skizze. Aufbau und Bedienelemente sind verbindlich. Die [Ansichten der Verwaltung](mockups/verwaltung/README.md) zeigen Beispiele mit lokalen Testdaten.

#### Kopfleiste, Menü und Arbeitsfläche

| Bereich | Festlegung |
| --- | --- |
| Kopfleiste | Über die volle Breite. Eingabe und Profil bleiben auch beim Scrollen und auf schmalen Bildschirmen erreichbar. |
| Eingabefeld | Mittig mit dem Platzhalter „mein Prompt oder Suche“. Enter oder die Schaltfläche am rechten Feldrand sendet die Eingabe. |
| Agentenauswahl | Runder Button links am Feld. „Ohne Agent suchen“ ist die Ausgangsauswahl. „Report“ und „Test erstellen“ sind nur mit gültiger Zuordnung von Skill, Anbieter, Modell und erforderlichen Rechten wählbar. Gesperrte Einträge zeigen den Grund. |
| Profil | Runder Button rechts. „Profil“ öffnet „Mein Profil“ mit Benutzername, Rolle, Anwendungen und Zeitzone. „Abmelden“ beendet die Sitzung. |
| Menüleiste | Links unter der Kopfleiste über die verbleibende Höhe. Aktive Seite markieren. Jeder Menüpunkt ist direkt über eine Schaltfläche erreichbar. |
| Menübreite | Der runde Pfeil unten wechselt unabhängig von den Gruppen zwischen Symbolen mit Text und einer schmalen Symbolleiste. Auf kleinen Bildschirmen beginnt das Menü schmal. Die Symbole behalten ihre zugänglichen Namen. |
| Menügruppen | Jede Überschrift ist per Maus und Tastatur einzeln auf- und zuklappbar. Pfeil und zugänglicher Zustand zeigen die Auswahl. Andere Gruppen bleiben unverändert. Beim Seitenwechsel bleiben Menübreite und Gruppenzustände erhalten. Führt etwa ein Suchtreffer in eine geschlossene Zielgruppe, öffnet sich diese Gruppe. |
| Inhaltsbereich | Rechts vom Menü unter der Kopfleiste. Die Seite nutzt die verfügbare Breite. Listen, Formulare und Aktionen bleiben auch mobil bedienbar. |

**Suche und Unterhaltung.** Ohne Agent durchsucht das Feld den zugänglichen Testkatalog nach Suite, Testkennung, Name, Prüfziel, Tags und Schritten. Alle Suchbegriffe müssen vorkommen. Ein Treffer öffnet und fokussiert den Test im Katalog. Die Anfrage geht an kein Modell. Bei leerem Ergebnis erscheint eine verständliche Meldung.

„Report“ führt den Berichtsdialog einschließlich Folgefragen fort. „Test erstellen“ erzeugt einen Vorschlag, der sich mit „Entwurf bearbeiten“ im Editor öffnen lässt. Ein Prompt allein erteilt keine Freigabe. Entwürfe im Eingabefeld und angezeigte Antworten bleiben je Auswahl bei Seiten- und Agentenwechsel erhalten. „Verlauf anzeigen“ öffnet die bisherigen Ergebnisse. Escape schließt die Anzeige. „Neue Unterhaltung“ oder „Leeren“ setzt die jeweilige Ansicht zurück. Abmeldung oder vollständiges Neuladen leert den lokalen Dialogzustand. Gespeicherte Entwürfe bleiben erhalten.

#### Menügruppen und Zuständigkeiten

Die folgende Reihenfolge und die Bezeichnungen gelten im MVP. Nur der Arbeitsbereich steht beiden Rollen offen. Die fachlichen Rechte gelten auch bei direktem Aufruf und beim Öffnen einer Quelle.

| Menügruppe | Einträge in Reihenfolge | Sichtbar für |
| --- | --- | --- |
| Arbeitsbereich | Testläufe, Testkatalog, Entwürfe | Beide Rollen |
| Stammdaten | Definitionen, Parameter verwalten, Benutzer verwalten, Statusbezeichnungen | Admin |
| Teststeuerung | Zeitgrenzen verwalten, Stabilität und Laufzeit bewerten, Analyseregeln | Admin |
| KI und Integration | KI-Zugänge und Verbrauch, Skills und Lesequellen, Jira und Übergaben | Admin |
| Betrieb | Erzeugte Daten, Aufbewahrungsfristen, Dienstzustand und Neustarts | Admin |

Die allgemeinen Einstellungen haben eigene Seiten. Auf „Testläufe“ bleiben Start, Testdaten, Laufdetails, „Tests vorbereiten“ und „Berichte“. Die frühere Karte „Administration“ entfällt. Die Gruppen „Verwaltung“ und „Administration“ entfallen zugunsten der fachlichen Gruppierung. Statusbezeichnungen, Analyseregeln, Entwicklungseingang und Jira-Zugang sind auch ohne geöffneten Entwurf oder Fehlerbefund erreichbar. Kontextbezogene Aktionen wie das Prüfen eines konkreten Regelvorschlags bleiben beim Befund.

**Benutzer verwalten.** Konten nach Name, Rolle oder Anwendung filtern. Trefferzahl, Benutzername, Rolle, Anwendungen, Status und zulässige Aktionen anzeigen. Auf schmalen Bildschirmen die Tabelle als Karten darstellen. „Konto anlegen“ und „Bearbeiten“ öffnen die Kontodaten einschließlich Rollenauswahl, Anwendungszuordnung und Sperrstatus. Das eigene Konto ist in der Liste vor Selbstsperrung geschützt. Admins haben Zugriff auf alle Anwendungen. Für Fachanwender die Anwendungen einzeln per Checkbox zuweisen. Die persönliche Metabase-Anmeldung bleibt getrennt. Den persönlichen Metabase-Erstzugang nur einmal anzeigen und das Ausblenden ermöglichen.

#### Definitionen und Quellen an Auswahlfeldern

„Stammdaten“ → „Definitionen“ bündelt die Quellen. Admins können sie nach Namen suchen und unmittelbar öffnen.

| Bereich | Quellen |
| --- | --- |
| Zugänge und Berechtigungen | Geheimnisreferenzen, Benutzer, Loginprofile, Modellzugänge, Skills und Lesequellen |
| Systeme und Testdaten | Anwendungen, Umgebungen, Zielverbindungen, Vertriebsbereiche, Parameter |
| Testabläufe | Statusbezeichnungen, Startprofile, Scopes und Datenübergabe, Testkatalog, Suite-Versionen und Entwürfe, Browseraufnahmen |

- Neben jedem Auswahlfeld mit einer definierten Quelle steht für Admins ein kleines, benanntes Symbol „Quelle öffnen“. Es zeigt auf die zum Feld gehörende Quelle. Beispiele sind „Verantwortlich“ → Benutzer, „Aktive Suite“ → Suite-Versionen und Entwürfe sowie „Buchungskreis“ und „Vertriebsbereich“ → Vertriebsbereiche.
- Bei pflegbaren Werten öffnet sich dieselbe Pflege wie unter „Definitionen“ in einem Dialog. Fehlende Werte dort anlegen und speichern. „Zurück zum Formular“ oder Escape schließt den Dialog. Bereits gemachte Eingaben bleiben erhalten. Die Auswahl aktualisiert sich unter Beachtung der aktuellen Filter und Rechte. Das Ausgangsformular wird dabei nicht gespeichert.
- Bei fest vorgegebenen Werten wie Rollen, installierten Anbieteradaptern oder Simulatorzielen zeigt die Quelle Herkunft und zulässige Werte. Eine freie Erweiterung über das Formular ist hier ausgeschlossen. Reine Aktionsauswahlen haben keine eigene Stammdatenquelle.
- Geheimnisreferenzen sind eindeutige Namen für freigegebene Zugänge. Im lokalen Profil lassen sich weitere Namen für den Modellsimulator oder für die simulierte Anmeldung einer bestimmten Umgebung vergeben. Die neue Referenz erscheint nur in passenden Feldern. Das Anlegen eines Namens erzeugt kein neues Geheimnis. Keine Schlüssel, Kennwörter oder Dateipfade eingeben, speichern oder anzeigen.

#### Parameter verwalten

1. Auf der Seite „Umgebungen und Parameter“ ersetzen sechs ständig sichtbare Bereichsschaltflächen das frühere Bereichs-Dropdown. Ein Direktaufruf über eine Quelle öffnet nur den zugehörigen Bereich. Sie heißen „Anwendungen“, „Umgebungen“, „Zielverbindungen“, „Loginprofile“, „Vertriebsbereiche“ und „Parameter“. Jede zeigt die Zahl ihrer Einträge. Den aktiven Bereich hervorheben.
2. Die Liste nach Kennung, Bezeichnung oder Wert filtern. Kennung und Bezeichnung, wichtige Werte und Zuordnungen, Aktivstatus und Bearbeitungsaktion direkt anzeigen. „Details“ zeigt weitere Felder und abhängige Einträge. Zwischen leerem Bestand und einer Suche ohne Treffer unterscheiden.
3. „Eintrag anlegen“ oder „Bearbeiten“ öffnet das bereichsspezifische Formular bei der Liste. Eine bestehende Kennung bleibt fest. Ein Eintrag kann aktiviert oder deaktiviert werden. Beim Bereichswechsel vor dem Verwerfen einer offenen Bearbeitung nachfragen.
4. Nur passende Folgewerte anbieten. Eindeutige Bezüge vorbelegen. Nach einer Änderung von Anwendung oder Umgebung unpassende Verbindungen, Ziele und Loginangaben verwerfen. Im Testkatalog stammen die Vertriebsbereiche aus den aktiven Zuordnungen zum Buchungskreis. Bei einem Teststart gilt zusätzlich die gewählte Umgebung. Führende Nullen bleiben erhalten.
5. „Zuordnung prüfen“ validiert den Vorschlag ohne Speicherung. „In Git speichern“ versioniert die Änderung und meldet den bestätigten Stand. Konflikte sichtbar melden und fremde Änderungen bewahren. „Neu laden“ liest den aktuellen Stand.

**Zustände und Rechte.** Für die betroffenen Seiten und Dialoge leere Bestände, Ladevorgang, Fehler und fehlende Berechtigung unterscheidbar darstellen. Während der Verarbeitung keine doppelte Änderung zulassen. Bei verweigertem Zugriff geschützte Inhalte und Schreibaktionen zurückhalten. Ein erneutes Laden muss nach einem behebbaren Fehler möglich sein.

### Automatisierung und Integration

- **Native CI/CD-Ausführung.** Jede Suite mit den dokumentierten Abhängigkeiten, Testdaten und autorisierten Geheimnissen (Bezug über Workload-Identität, Kapitel 7.1) unmittelbar aus einem ausgecheckten Git-Stand über die [Robot-Kommandozeile][cli] ausführen können. Weder Weboberfläche noch Verwaltungsdienste, KI oder eine eigene REST-API dürfen dafür erforderlich sein. Bei vollständigen Scopes koordiniert die Pipeline die einzelnen Robot-Aufrufe anhand der versionierten Scope-Definition. Für Auswahl, Abbruch und Ergebnisse gelten dieselben RF-Funktionen wie bei Webstarts.
- **Getrennte Runner-Pools.** Pipeline und Weboberfläche verwenden unabhängige Ausführungsressourcen. Beide erzeugen ihre Lauf- und Ausführungs-IDs unabhängig vor der Ausführung und liefern zu den nativen Dateien ein Manifest mit den unveränderten Kennungen und der Zuordnung zu Suite und Variante. Der Quellpool ist Herkunftsinformation. Die zentrale Übernahme darf nachträglich erfolgen. Die Verwaltung sammelt sie zentral und ordnet sie der jeweiligen Suite, dem Testfall und dem konkreten Lauf zu.
- **MCP für externe Werkzeuge.** Für die von außen nutzbare Schnittstelle gelten die folgenden Zugriffsregeln.
- **Erweiterungen für Agenten.** Admins können zusätzliche MCP-Server, Anwendungen und Datenquellen anbinden, etwa Git-Repositories mit Systemkonfigurationen in Markdown.

### Ergebnisübernahme aus Web und CI (ACCESS-005, NFR-005)

Der Empfänger prüft die Berechtigung und die Zuordnung zum Laufplan vor der Übernahme. Unabhängige CI liefert ihren lokal erzeugten Planbezug mit. Ein neuer Datensatz aus CI benötigt keinen vorab registrierten Webauftrag. Für jedes abgeschlossene Ausführungsergebnis gilt die Ausführungs-ID allein als Importschlüssel. Die Inhaltsprüfsumme vergleicht unveränderlichen Inhalt unabhängig von Versandzeit, Übertragungsnummer und Verpackung.

| Eingang | Verhalten |
| --- | --- |
| Gültiges, noch nicht vollständig importiertes Ergebnis | Vollständig übernehmen oder begonnene Übernahme fortsetzen. Erst nach dauerhafter Speicherung bestätigen. |
| Dieselbe Ausführungs-ID, Zuordnung und Inhaltsprüfsumme | Erfolg erneut bestätigen. Keine weiteren Ergebnisse, Zählungen, Analysen oder Benachrichtigungen erzeugen. |
| Abweichende Prüfsumme oder geänderte Zuordnung bei derselben ID | Konflikt ausweisen und bisherige Daten unverändert erhalten. Keine Erfolgsbestätigung. |
| Zweite Ausführungs-ID für dieselbe Kombination aus Lauf, Suite und Variante | Konflikt ausweisen. Weder weitere Ausführung noch weiteres Ergebnis anlegen. |

Jeden Übertragungsversuch einschließlich Erstversand am Sender mit Ausführungs-ID, Folge, Zeit und technischem Ausgang protokollieren. Diese Angaben gehören ausschließlich in die Diagnose. Sie verändern weder die Prüfsumme noch fachliche Kennzahlen, Retry-Zähler oder den Teststatus. Ein erneuter Versand verwendet dasselbe abgeschlossene Ergebnis. Nachgereichte Artefakte und Listener-Ereignisse erhalten separate, der Ausführungs-ID untergeordnete Kennungen. Sie verändern das abgeschlossene Ergebnis nicht.

### Technische MCP-Zugänge

Der Admin verwaltet authentifizierte technische Zugänge. Sie bilden keine weitere Benutzerrolle. Je Zugang legt er zulässige Applikationen, Testumgebungen, Startparameter, die maximale Zahl paralleler Ausführungen und die Gültigkeitsdauer fest. Jeder Aufruf wird gegen diese Vorgaben geprüft und unter Beachtung des Geheimnisschutzes protokolliert. Für anwendungsübergreifende Starts müssen alle beteiligten Applikationen zugelassen sein.

| Funktion | Zugriff über MCP |
| --- | --- |
| Verfügbare Tests, Suites und Scopes auflisten und Testparameter abfragen | Erlaubt |
| Testfälle, Suites und Scopes starten | Nur aktivierte Testversionen im erlaubten Umfang |
| Laufstatus abfragen, Ergebnisse und Fehleranalysen lesen, Berichte abrufen | Erlaubt |
| Tests erstellen, ändern oder löschen | Verboten |
| Laufende Tests abbrechen | Verboten |
| Freigaben erteilen oder Konfiguration ändern | Verboten |

Ein MCP-Start darf die Aktivierung nicht durch Angabe eines beliebigen Git-Stands umgehen. Die eigenständige CI/CD-Ausführung aus Git bleibt davon unabhängig.

### Betrieb, Geheimnisse und KI-Steuerung

- Die gesamte Plattform muss auf eigener Infrastruktur unter Docker lokal betreibbar sein. Für den Betrieb der Plattformkomponenten dürfen ausschließlich KI-Produkte als Cloud-Dienste bezogen werden. Angebundene Zielsysteme und externe Unternehmensdienste wie Teams und Entra ID sind getrennte Integrationen. Die zentrale Datenbank soll mit geringem Administrationsaufwand auskommen.
- Passwörter, Tokens und API-Schlüssel ausschließlich zentral in einer Geheimnisverwaltung hinterlegen. Für unterstützte Keyword-Argumente den nativen Typ [`Secret`][secret] verwenden. Geheimnisse aus Protokollen, Screenshots und KI-Anfragen entfernen oder maskieren.
- **Übermittlung an externe KI-Dienste.** Nach Unternehmensvorgabe liegt für die eingesetzten KI-Dienste ein Vertrag zur Datenverarbeitung vor. Die von dieser Vereinbarung erfassten Geschäftsdaten dürfen zur Testerstellung, Testpflege, Analyse und Auswertung an diese Dienste übermittelt werden. Für diese Daten ist keine zusätzliche fallweise Freigabe erforderlich. Die nachfolgenden Regeln für strukturierte Daten und Screenshots sowie der Geheimnisschutz bleiben wirksam.
- **Strukturierte Geschäftsdaten.** Testumgebungen können unveränderte Kopien von Produktionsdaten enthalten. Für die Übermittlung strukturierter Daten an externe KI-Dienste ist eine lokale, deterministische Verarbeitung nach Regeln ohne Skriptprogrammierung vorgesehen.
- **Screenshots.** Ein einziger globaler Schalter erlaubt oder verbietet die Übermittlung von Screenshots an externe KI-Dienste für alle Anwendungen und alle KI-Funktionen. Es gibt keine Einzelfreigaben, anwendungsspezifischen Ausnahmen oder zusätzlichen Optionen zur Screenshot-Maskierung. Der allgemeine Geheimnisschutz gilt in beiden Einstellungen. Die lokale Ablage richtet sich nach Ziel 5.
- Fähigkeiten der Agenten als Skills bündeln. Je Skill den zulässigen Interpretationsspielraum einstellen, standardmäßig restriktiv. Die KI prüft verfügbare Quellen und fragt bei verbleibenden Unklarheiten nach. Unbelegte Annahmen dürfen nicht als Tatsachen erscheinen.
- Skills im Repository versionieren, duplizieren, einschränken und Agenten gezielt zuweisen. Sobald ein Admin einen Stand ins Repository übernimmt, steht er ohne zusätzliche Anwendungsfreigabe zur Verfügung.
- Reine Lesefähigkeiten und ausdrücklich autorisierte Schreibfähigkeiten getrennt anbieten. Die verfügbaren Funktionen und die Rechte des technischen Kontos im Zielsystem müssen die Grenze durchsetzen. Der Prompt allein genügt dafür nicht.

### Anbieter und Modelle

Die Plattform trennt die fachliche Logik eines Skills von der Anbieteranbindung. Austauschbare Adapter unterstützen OpenAI und Anthropic Claude über deren Anbieter-APIs mit API-Schlüsseln sowie Amber Search über dessen verfügbare Schnittstellen. Weitere Anbieter lassen sich über zusätzliche Adapter anbinden. Der [Entwicklerzugang für Amber Search](https://developers.ambersearch.de/) beschreibt die verfügbaren Schnittstellen. Welche Funktionen ein konkreter Zugang unterstützt, wird vor der Zuordnung geprüft.

| Konfigurationsgruppe | Vom Admin zu pflegende Angaben |
| --- | --- |
| Identifikation | Anzeigename, Anbieter, API-Endpunkt als Freitext, API-Version, Modellkennung als Freitext |
| Zugang | Referenz auf die Geheimnisverwaltung, Status aktiv oder inaktiv |
| Kapazität | Maximale Eingabe- und Ausgabegröße, Timeout, Anzahl technischer Wiederholungen, Parallelität |
| Fähigkeiten und Kosten | Bildverarbeitung, weitere benötigte Funktionen, optionales Kostenlimit |

**Modellzugänge bearbeiten.** Unter „KI und Integration“ → „KI-Zugänge und Verbrauch“ sind API-Endpunkt und Modellkennung frei beschreibbare Textfelder. Es gibt keine Bindung an eine vorgegebene Modellliste. Individuelle Eingaben einschließlich Pfad und Modellversion beim Speichern und Laden erhalten. Der Anbieterwechsel darf einen individuell eingegebenen Endpunkt nicht überschreiben. „Zugang versionieren“ legt eine neue Version an. Beim Öffnen die zuletzt gespeicherte Konfiguration anzeigen. „Laden“ übernimmt einen anderen gespeicherten Zugang ins Formular. Nach dem Versionieren die neue Fassung prüfen und betroffene Skills erneut zuordnen. Kapazität und Kosten sind ausklappbar.

**Speichern und Freigeben.** Ein gespeicherter Endpunkt ist noch keine Erlaubnis zum Versand. Im lokalen Profil sind aktive Zugänge mit eigenen Adressen als „Nur gespeichert“ erkennbar. Ausschließlich freigegebene Simulatorziele dürfen geprüft oder verwendet werden. Die Geheimnisreferenz verweist auf eine passende freigegebene Quelle. Zugangsdaten gehören weder in den Endpunkt noch in die Modellkennung.

**Zuordnung je Skill.** Eine kompakte Tabelle zeigt je Zeile den Skill, je Spalte einen aktiven geprüften Zugang mit Version und Modell sowie den Zuordnungsstatus. Ein Häkchen speichert die Zuordnung sofort und ersetzt eine bisherige Auswahl in derselben Zeile. Entfernen des Häkchens sperrt den Skill. Pro Skill ist höchstens ein Zugang ausgewählt. Bildbedarf kennzeichnen und ungeeignete Kombinationen deaktivieren. Ohne geprüften Zugang sind die Felder gesperrt und ein Hinweis erklärt die notwendige Verbindungsprüfung. Der Quellenlink führt zur Skill-Pflege. Die Auswahl des Modellzugangs je Skill und die Zuordnung des Skills zu einem Agenten werden getrennt bearbeitet. Ein Speicherfehler darf keine erfolgreiche Änderung vortäuschen.

Der Admin kann die Verbindung und die Modellverfügbarkeit testen. Die Plattform prüft vor der Zuordnung die erforderlichen Fähigkeiten. Ein Dienst für Dokumentensuche allein erfüllt keine Anforderung an Textgenerierung. Die Freigabe zur Bildübermittlung nach Ziel 6 gilt unabhängig von der Modellfähigkeit.

Jeder KI-Skill erhält ausdrücklich einen Anbieter und ein Modell. Es gibt keinen globalen Standardanbieter, keinen automatischen Modell- oder Anbieterwechsel und keine Weiterleitung an einen Ersatzanbieter bei Fehlern. Ohne gültige Zuordnung bleibt der KI-Skill gesperrt. Der Admin erhält einen Konfigurationshinweis. Rein technische Aktionen ohne KI-Aufruf benötigen keine Modellzuordnung.

Modellwechsel versionieren und protokollieren. Sie wirken erst für neue KI-Aufträge. Verbrauch, Antwortzeiten und Fehlerquoten nach Anbieter, Modell und Skill auswerten. Kosten nur bei verfügbaren Preisdaten ausweisen. Alle Übermittlungs- und Geheimnisschutzregeln gelten auch bei Verbindungsprüfungen und Wiederholungen.

## 7. Leistung und Betrieb

### Kapazität und Antwortzeiten

Die folgende Auslegung ist das Ziel für den Lasttest. Die angegebenen Bestandsgrößen sind keine fachlichen Obergrenzen.

| Kennzahl | Ziel |
| --- | --- |
| Registrierte Benutzer / gleichzeitig aktive Benutzer | 100 / 20 |
| Testfälle / Suites / Scopes | 10.000 / 1.000 / 500 |
| Applikationen / Testumgebungen | 50 / 10 |
| Testfallausführungen pro Tag | höchstens 100 |
| Gleichzeitige Robot-Prozesse | 10, horizontal um weitere Runner erweiterbar |

Unter dieser Last müssen mindestens 95 % der Vorgänge **je Funktion** die jeweilige Zeitgrenze einhalten. Bei Benutzeraktionen wird vom Auslösen bis zur nutzbaren Anzeige gemessen. Die Dauer von KI-Anfragen und die Reaktionszeit der Zielsysteme getrennt erfassen. Beim Start zählt die bestätigte Auftragsannahme unabhängig von Wartezeit und Testdauer.

| Funktion | Obergrenze |
| --- | --- |
| Anmeldung | 2 Sekunden |
| Dashboard öffnen | 3 Sekunden |
| Testdefinition öffnen | 2 Sekunden |
| Standardsuche | 2 Sekunden |
| Ergebnisfilter | 2 Sekunden |
| Startauftrag annehmen | 2 Sekunden |
| Aktuellen Schritt nach dem Listener-Ereignis anzeigen | 5 Sekunden |
| Suite-Ergebnis nach vollständigem Eingang der Ergebnisdateien anzeigen | 10 Sekunden |

Für die Live-Ansicht gibt es keinen Grenzwert für den Bildverzug. Die Latenz wird so hingenommen, wie sie in der gewählten Architektur entsteht. Verlangt ist, dass die Funktion auch bei 10 gleichzeitigen sichtbaren Browsern zur Verfügung steht. Bildverzug, Ressourcenlast und ausgelassene Bilder werden getrennt von den acht Funktionen und von der Listener-Latenz gemessen und berichtet.

### Verfügbarkeit und Ausfälle

Monatliche Verfügbarkeit der Plattform mindestens 99,5 % außerhalb vereinbarter Wartungsfenster. Berechnung als Anteil verfügbarer Minuten an den zu bewertenden Minuten des Monats. Wartungsfenster aus beiden Größen ausnehmen.
Die Verfügbarkeit und die maximal zulässige Wiederherstellungsdauer werden getrennt bewertet. Ungeplante Ausfallzeiten zählen auch bei einer Wiederherstellung innerhalb des RTO gegen das monatliche Verfügbarkeitsziel.

- Bei KI-Ausfall bleiben reguläre RF-Tests ausführbar. Bei Ausfall der Weboberfläche bleibt die eigenständige CI/CD-Ausführung möglich.
- Bei Ausfall der zentralen Datenbank laufen bereits gestartete Robot-Aufrufe weiter. Ergebnisse geschützt lokal puffern und nach Wiederherstellung idempotent je Ausführungs-ID importieren. Erst nach bestätigter Übernahme den Puffer für dieses Ergebnis freigeben. Bei verlorener Bestätigung mit unveränderter Ausführungs-ID erneut senden. Der Puffer muss das Entfernen eines kurzlebigen Containers überstehen.
- Neue Webstarts während des Ausfalls dauerhaft als wartend vormerken. Vor der Ausführung nach Rückkehr der Datenbank Berechtigungen, Aktivierung, Eingaben, Startfenster und Reservierungen erneut prüfen. Ein abgelaufenes Startfenster führt zum Zustand „Verpasst“. Neue MCP-Starts während des Ausfalls ausdrücklich ablehnen und nicht nachträglich ausführen. Eigenständige CI/CD-Pipelines bleiben startfähig. Ausstehende zentral gesteuerte Folgeaufrufe warten auf die erforderlichen Prüfungen.
- Beim Ausfall eines Runners die betroffene Ausführung technisch abbrechen und melden. Unabhängige Ausführungen auf funktionsfähigen Runnern bleiben aktiv. Für Reservierungen gilt Ziel 1.

### Installation und laufender Betrieb

Die gesamte Plattform lokal mittels Docker Compose installieren. Konfiguration über dokumentierte Dateien und die Administrationsoberfläche ermöglichen. Neue Runner ohne Neuinstallation hinzufügen. Für alle zentralen Komponenten Gesundheitsprüfungen und automatischen Neustart ausgefallener Plattformdienste vorsehen. Technische Protokolle zentral und durchsuchbar bereitstellen. Geheimnisschutz und Löschfristen gelten auch dort. Der Dienstneustart löst keinen erneuten Teststart aus.

### Sicherung und Wiederherstellung

| Datenbestand | Sicherung |
| --- | --- |
| Testdefinitionen und Keywords | Git und zusätzliche Repository-Sicherung (RPO für Git: Kapitel 7.1) |
| Plattformdatenbank | Tägliche Vollsicherung und mindestens stündliche Sicherung der Änderungen |
| Konfigurationen | Bei jeder Änderung versionieren |
| Skills und Agentenkonfigurationen | Git und gesicherte Plattformkonfiguration |
| Ergebnisartefakte | Täglich unter Einhaltung der Fristen aus Ziel 5 |
| Geheimnisse | Sicherungsmechanismen der Geheimnisverwaltung |

Für zentrale Verwaltungsdaten darf der Verlust bei einem Ausfall höchstens eine Stunde betragen (RPO). Die Plattform muss spätestens 24 Stunden (ein Tag) nach dem Ausfall wieder betriebsfähig sein (RTO). Tägliche Sicherungen 30 Tage aufbewahren und täglich automatisiert prüfen. Vierteljährlich eine praktische Wiederherstellung testen. Abgelaufene Inhalte vor Freigabe der wiederhergestellten Daten entfernen. Abgebrochene Tests behalten ihren Abschlussstatus. Ein erneuter Teststart folgt den Neustartregeln aus Ziel 1.

### Updates

Versionierte Docker-Images verwenden. Vor geplanten Updates laufende Tests kontrolliert beenden lassen und vor der Änderung eine Sicherung erstellen. Datenbankmigrationen automatisiert ausführen und protokollieren. Bei Fehlschlag eine Rückkehr zum funktionierenden Vorgängerstand einschließlich eines passenden Datenbankstands ermöglichen. Testdefinitionen müssen erhalten bleiben.

## 7.1 Verbindliche Ausführungs- und Betriebsregeln

Die folgenden Regeln präzisieren die Kapitel 1–7. Bei abweichenden Kurzbeschreibungen gelten diese Festlegungen. Wo die Fachvorgaben keine Werte festlegen, sind die genannten Vorgaben Projektannahmen für die Implementierung. Fachlich zu bestätigen sind insbesondere Fristen, Zeitfenster, Berechtigungen und RPO. Entwicklungs- und Abnahmetests verwenden diese Werte bis zu einer Änderung.

### Planung, Fristen und Ausführungszustand

- **Startfenster.** Das Startfenster begrenzt ausschließlich, wie lange eine startbereite Ausführung auf freie Runner, zulässige Mehrfachanmeldungen oder die Lauf-Reservierung warten darf. Es begrenzt weder die Laufzeit noch die Wartezeit auf Vorgänger. Admins pflegen eine positive Dauer je Startprofil. Standard sind 15 Minuten, für manuelle Starts und Proben 30 Minuten.
- **Bereitschaft.** Eine Ausführung ohne Vorgänger ist ab dem Basiszeitpunkt startbereit. Basis ist der geplante Termin, bei Sofortstart die dauerhafte Annahme, beim Deployment der validierte Ereigniszeitpunkt. Eine Ausführung mit Vorgängern ist erst startbereit, wenn alle Vorgänger derselben Variante erfolgreich beendet sind und, bei seriell laufenden Varianten derselben Suite, die vorherige Variante beendet ist. Erst mit der Bereitschaft beginnt die Frist. Speichere pro Ausführung die Bereitschaft, den frühesten Start und die exklusive Frist (Bereitschaft plus Dauer) als UTC-Zeitpunkte. Die Dauer wird beim Planen eingefroren. Wartezeit auf Vorgänger und auf die vorherige serielle Variante zählt nicht. Die Wartezeit auf die Lauf-Reservierung zählt, weil sie vor dem Start der ersten Ausführung des Laufs liegt. Ein DB-Ausfall zählt mit. Frist vor der endgültigen Startfreigabe prüfen. Bereits laufende Prozesse werden dadurch nicht abgebrochen.
- **Laufdauergrenze.** Die Laufdauer einer einzelnen Ausführung, also einer Suite je Variante (Buchungskreis und Vertriebsbereich), ist ab ihrem Prozessstart je Startprofil begrenzt, standardmäßig auf 2 Stunden. Zeiten, in denen sie ausschließlich auf eine menschliche Anmeldung wartet, zählen nicht mit. Die Wartezeit auf einen erst zur Laufzeit bekannten exklusiven Schlüssel zählt mit. Bei Überschreitung wird nur diese Ausführung technisch abgebrochen, Grund Laufdauergrenze oder Ressourcenwartezeit, Fehlerklasse „Zeitgrenze erreicht“. Abhängige Nachfolger werden nach Kapitel 1 Blockiert, unabhängige Ausführungen laufen weiter. Der Abbruch ist kein Testfehler, erzeugt nur einen technischen Fehlerbericht aus Runner-Ereignissen ohne KI-Analyse und zählt nicht für Instabilität und Laufzeitreferenz. Die Benachrichtigung erfolgt als technisch abgebrochen. Eine Gesamtdauer des Laufs ist nicht gesondert begrenzt. Sie ergibt sich aus den Grenzen der Ausführungen und den Wartebedingungen. Die Grenze ergänzt die nativen RF-Timeouts.
- **Grenzfälle.** Ist keine Ausführung des Laufs gestartet und sind alle Fristen der startbereiten Ausführungen abgelaufen, sind alle noch offenen Einträge einschließlich noch nicht startbereiter Folgesuites Verpasst. Sonst bereits feststehende Blockierungsgründe zuerst auswerten. Läuft der Lauf bereits, gilt für eine einzelne startbereite Ausführung mit abgelaufener Frist Verpasst, ihre Nachfolger werden Blockiert. Beim Abbruch des gesamten Laufs alle noch nicht terminalen Einträge direkt abbrechen. Beim Abbruch nur einer Suite bleiben abhängige Nachfolger nach den Regeln aus Kapitel 1 blockiert.
- **Ableitung des Laufzustands.** Über alle Ausführungen in dieser Reihenfolge entscheiden. Mindestens eine läuft → Laufend. Sonst solange offene Einträge existieren → Geplant, falls alle Einträge geplant sind, sonst Wartend. Sind alle terminal, gilt der erste zutreffende Fall: mindestens eine Ausführung Abgebrochen → Abgebrochen (der Lauf ist nicht regulär beendet, abgeschlossene Suites bleiben in den Detailzuständen sichtbar). Mindestens eine Ausführung Abgeschlossen → Abgeschlossen. Mindestens eine Ausführung Verpasst → Verpasst. Sonst Blockiert. Ein leerer Plan wird abgewiesen. Das fachliche Ergebnis folgt separat der Prioritätstabelle.
- **Übersprungen** bezeichnet natives RF-SKIP. Eine vollständig übersprungene Suite ist Abgeschlossen mit nativem SKIP. Sie blockiert ihre Nachfolger. Einzelne übersprungene Fälle lösen die Benachrichtigung für die betroffenen Abos aus. Sie machen die Suite allein nicht zu einem übersprungenen Vorgänger. NOT RUN bleibt davon getrennt.
- **Erforderliche Prüfungen** sind die nach Auswahl, Filtern und Variantenauflösung im eingefrorenen Plan enthaltenen fachlichen Sollprüfungen. Nicht ausgewählte Fälle und die freiwillige Vorprüfung zählen nicht. Fehlende, übersprungene, blockierte oder abbruchbedingt ausgefallene Pflichtprüfungen verhindern Erfolgreich. Ohne fachlichen Prüfversuch gilt Nicht ausgeführt, soweit kein endgültiger eigenständiger Testfehler vorliegt. Sonst gilt bei Lücken Unvollständig. Reine technische Startabbrüche zählen nicht als fachlicher Fehler.
- **Reservierung.** Vor dem ersten zentralen RF-Aufruf die Vereinigungsmenge aller zu diesem Zeitpunkt bekannten exklusiven Schlüssel sämtlicher Suites und Varianten des Laufs atomar beanspruchen. Bei Konflikt keine Teilmenge behalten. Innerhalb des Laufs pro Objekt maximal ein Schreiber. Erst zur Laufzeit bekannte Schlüssel werden beim Bekanntwerden beansprucht. Der Lauf darf dabei unter Teilbesitz warten. Das Verklemmungsrisiko zweier Läufe ist bewusst akzeptiert. Die Wartezeit zählt zur Laufdauer der wartenden Ausführung. Mit der Laufdauergrenze wird nur diese Ausführung abgebrochen, Grund Ressourcenwartezeit. Die bereits gehaltenen Reservierungen bleiben beim Lauf bis zu dessen Ende und Bereinigung. Geführte Probeläufe reservieren keine Datensätze. Freigabe am Laufende nach Bereinigung. Unsichere Objekte bis zur Klärung halten. Unabhängige CI bleibt organisatorisch getrennt.

### Identitäten und Übergaben

- **Zeitpläne und Deployment-Regeln** dürfen nur Admins anlegen, ändern und deaktivieren. Sie binden ein eigenständiges, widerrufbares technisches Startkonto an erlaubte Apps, Umgebung, Parameter, Laufzeit und aktivierte Auswahl. Der Ersteller bleibt auditierbar. Der Scheduler authentifiziert sich intern. Ein Deployment-Sender darf nur seine konfigurierte Regel auslösen. Keine Übernahme von Rechten oder Git-Ständen aus dem Ereignis. Pro Auslösung und unmittelbar vor Zuteilung alle betroffenen Apps und aktuelle Berechtigungen prüfen. Deduplizierung über Regel-ID und Termin in UTC bzw. registrierte Quelle und Ereignis-ID. Regeländerungen dürfen denselben Termin nicht doppelt starten.
- **Zugangsklassen.** Benutzer arbeiten als Admin oder Fachanwender. Worker dürfen nur zugeteilte Aufgaben und deren Status bedienen. Technische Startkonten sind auf die Regel begrenzt. Deployment-Sender dürfen nur Ereignisse melden. CI-Importkonten dürfen ausschließlich für gebundene Projekte und Pools Pläne, Zustände, Ergebnisse und Belege liefern. MCP bleibt auf die Tabelle aus Kapitel 6 begrenzt. Diese Identitäten sind keine weiteren Benutzerrollen.
- **Abbruch.** Admins dürfen alle verwalteten Läufe abbrechen. Fachanwender dürfen eigene manuelle Starts und Probeläufe bei aktuell vollständiger App-Zuordnung abbrechen. Ein MFA-Ansprechpartner darf seine Anmeldung beenden, erhält dadurch kein allgemeines Abbruchrecht. Worker vollziehen autorisierte Stopps oder technische Schutzmaßnahmen. MCP, Import und Eventquellen besitzen kein Abbruchrecht.
- **DB-Ausfall.** Nur mit weiterhin prüfbarer Identität und verifiziertem lokalem Planstand vormerken. Vor Annahme Lauf-ID, Ausführungs-IDs, Auswahl, Sollprüfungen, autorisierten Planstand, Identität, Auslöser, Ansprechpartner, Abonnementstand und Fristen in einem persistenten Eingangsjournal atomar sichern. Derselbe Auftrag behält seine IDs. Ohne verlässliche Grundlage keine positive Quittung. Beim Abgleich zuerst abgelaufene Fenster ohne Ausführung dokumentieren und Abos nach aktueller Leseberechtigung bedienen. Für verbleibende Starts aktuelle Rechte, Aktivierung, Eingaben, Frist und Sperren prüfen. Bei Entzug oder ungültigem Stand technisch abbrechen und Grund protokollieren. Kein stiller Wechsel des Plans. Für fällige Zeitpläne Termine beim Wiederanlauf rekonstruieren und abgelaufene als Verpasst ausweisen, ohne sie nachzuholen, Deployment nur nach dauerhafter Annahme quittieren. MCP-Starts bleiben bei DB-Ausfall abgelehnt.
- **Prüfarten.** Statische Prüfung einschließlich RF-Dry-Run erhält eine Prüf-ID und den Entwurfsstand, keine fachliche Lauf- oder Ausführungs-ID. Ein geführter Probelauf hat eigene Lauf-ID, Ausführungs-IDs und die Laufart Probe. Entwurf und Einzelzustimmungen binden. Probe separat anzeigen und von regulären Kennzahlen und Abos trennen.
- **CI.** Geheimnisse über eigenständige Workload-Identität direkt aus der zentralen Geheimnisverwaltung beziehen. Kurzlebige, minimal berechtigte Ausgabe nur im Laufkontext. Ohne autorisierten Zugang sicher stoppen. Keine Abhängigkeit vom Verwaltungsbackend und keine Klartextkopie in Git, CLI oder Manifest.
- **Zustandsimport.** CI sendet den vollständigen Plan samt erwarteten Ausführungs-IDs und ein eigenes Zustandsmanifest je Ausführung auch ohne RF-Datei. Es enthält Lauf, Suite, Variante, Fenster, Zustand, Sequenz, Zeit, Grund und Quell-ID sowie Angabe, ob ein RF-Ergebnis erwartet wird. Empfang unter Ausführungs-ID und Sequenz deduplizieren. Gleicher Inhalt wird quittiert, Widerspruch isoliert, veralteter Stand überschreibt nichts. Lücken nachfordern. Terminalzustände sind unveränderlich. Blockiert und Verpasst erwarten niemals XML. Bei technischem Abbruch ohne Datei reichen Ereignisse und Abbruchgrund. Aggregation nur bei vollständigem Plan und allen notwendigen Endmeldungen und erwarteten Dateien abschließen. Der separate Endergebnisimport bleibt allein über die Ausführungs-ID idempotent.
- **Autorschaft.** Pro Entwurf ursprünglichen Autor und sämtliche Bearbeiter erhalten. Bei Fachanwenderbeitrag seit dem letzten aktiven Stand bleibt die Admin-Freigabe erforderlich, auch nach Admin-Änderung. Hat der freigebende Admin selbst mitbearbeitet, verlangt die Implementierungsannahme eine explizite protokollierte Entscheidung dieses Admins. Eine zusätzlich angeforderte Fachprüfung bleibt bindend. Jede Änderung entwertet bisherige Freigaben. Gemeinsame Ressourcen dürfen Fachanwender nur bei Zuordnung zu allen transitiv betroffenen Apps ändern. Bei unbekannter Reichweite ist die Änderung Admins vorbehalten.

### Live-Sitzung, Authentifizierung und Messung

Vor der ersten Navigation, einschließlich automatischer Anmeldung, ist die Bildausgabe für alle Zuschauer gesperrt. Nur während einer expliziten Übergabe erhält genau die berechtigte Person den Anmeldebildstrom und Eingabe. Bei unbekannter Seite, neuer Identitätsweiterleitung oder erneuter Anmeldung vor Freigabe des nächsten Bildes wieder sperren. Nur nach positivem Identitäts- und Zielnachweis freigeben. Kein Nachspielen gepufferter Bilder oder Eingaben. Auch Mitschnitt, Trace, Video, Bilder, DOM-Protokoll und KI-Ausgang bleiben während der gesamten Authentifizierung gesperrt.

Bei manuellen Starts ist der berechtigte Starter Ansprechpartner. Bei automatisierten Starts bindet der Admin vorab ein aktives Benutzerkonto mit vollständigen App-Rechten an das Startprofil. Bei MFA sofort eine deduplizierte persönliche Portalaufforderung mit Dienst, Restzeit und authentifiziertem Link senden. Weitere Kanäle sind nicht vorgesehen, weil die Übergabe der Explorations- und Proof-of-Concept-Phase dient. Diese Handlungsaufforderung ist unabhängig von Ergebnisabos. Bei Rechteentzug sofort widerrufen. Kein Ansprechpartner oder Fristablauf führt zum technischen Abbruch, bewusste Ablehnung zum manuellen Abbruch. Die Standardfrist beträgt 15 Minuten ab Aufforderung und ist je Startprofil und Loginprofil einstellbar. Die Anmeldewartezeit zählt weder zum Startfenster noch zur Laufdauergrenze. Das Wartekeyword läuft im Suite-Setup und ist von den RF-Test- und Keyword-Timeouts der Fachtests ausgenommen. Seine Dauer begrenzt allein die Anmeldefrist. Explorations- und Proof-of-Concept-Läufe sind reguläre verwaltete Läufe oder Proben und nutzen diese Übergabe in vollem Umfang. Kein Retry und kein Fachschritt. Ohne andere Fachprüfung lautet das Ergebnis Nicht ausgeführt. Native RF-Daten unverändert anzeigen, reine Anmeldeabbruchfolgen nicht als eigenständige Testfehler zählen.

Technischen MFA-Abbruch unter der Klasse „Authentifizierung“ mit Grund fehlende Zuständigkeit, Fristablauf oder Rechteverlust einmal über bereinigte Ereignisse analysieren. Bewussten Abbruch mit derselben Kategorie protokollieren, keine automatische Fehleranalyse. Für reguläre Abos gilt technisch abgebrochen bei beiden Stufen und manuell abgebrochen nur bei Immer. Bruttodauer und menschliche Warteintervalle separat speichern. Für die Zeitbewertung nur vergleichbare Nettodauer ohne menschliche Warteintervalle verwenden, überlappende Intervalle einmal abziehen. Abgebrochene Anmeldungen liefern keinen Vergleichswert und keinen fachlichen Timeout. RF-Dauern bleiben unverändert.

### Aufbewahrung, Wiederherstellung und Zeit

| Ergänzende Datenart | Konfigurierbarer Startwert und Verhalten |
|---|---|
| Audit und Zugriffsprotokolle | 180 Tage nach Ereignis. Nur bereinigte Metadaten. |
| Schreib- und Bereinigungsjournal | 2 Jahre nach endgültiger Klärung. Nur Geschäftsschlüssel, Ziel, Aktion, Ergebnis und Zeitpunkte, keine Antwortinhalte oder Rohbelege. Ungeklärte Vorgänge gesperrt halten und regelmäßig vorlegen. Nach Frist ohne sichere externe Prüfquelle keine automatische Wiederholung. |
| Versandjournal und Importquittungen | 180 Tage ab Abschluss. Ältere Wiederzustellungen außerhalb des zulässigen Fensters zurückweisen oder manuell abgleichen. |
| KI- und MCP-Nutzungsprotokolle | 180 Tage nach Ereignis. Keine Prompts oder Rohbelege in den Metadaten. |
| Übertragungsdiagnose | 30 Tage nach Versand. |
| Kurzursache | 2 Jahre als eigener strukturierter Ursachencode mit neutraler Bezeichnung. Keine Analyseauszüge, Freitexte, Bilder oder Nutzdaten übernehmen. |

Git für Definitionen, Skills und Konfiguration erhält ein RPO von höchstens einer Stunde. Nach Restore vor Startfreigabe alle aktiven und freigegebenen Stände mit gesichertem Commit, Manifest, Abhängigkeiten und Entscheidung abgleichen. Fehlende oder widersprüchliche Bindungen sperren. Neuere Git-Stände bleiben Entwürfe. Keine Freigabe aus HEAD rekonstruieren. Bei unklarer Aktualität des Aktivierungsjournals auch mögliche verlorene Widerrufe klären. Abgelaufene Inhalte vor erneuter Nutzung entfernen.

Zeitpunkte als UTC speichern. In der Oberfläche in der gewählten IANA-Zeitzone, standardmäßig Europe/Berlin, mit UTC-Versatz anzeigen. Export in ISO 8601 mit Offset. Zeitpläne mit Zone speichern, fehlende Ortszeit beim Sommerwechsel als verpassten Termin ausweisen und bei doppelter Stunde nur die erste Instanz auslösen.

## 8. Anforderungsregister und Abnahme

Jede Anforderung hat eine dauerhafte ID. Zeilen mit ↳ ergänzen die zuletzt genannte Anforderung um ein weiteres Kriterium. Der Fachtext im jeweiligen Kapitel und seine Entscheidungstabellen gehören zum Prüfumfang. Die ID bleibt bei Änderungen erhalten. Neue Anforderungen erhalten freie IDs, entfallene bleiben als stillgelegt im Register und dürfen nicht neu vergeben werden. Die Nummern drücken keine Ausführungsreihenfolge aus. Die Kapitel 1 bis 7 verwenden der Reihe nach die Präfixe EXEC, CREATE, ANALYSIS, MANAGE, REPORT, ACCESS und NFR.

Entwicklungsaufgaben und Abnahmetests referenzieren die zugehörigen Anforderungs-IDs. Ein Abnahmekriterium ergänzt die ID um einen fortlaufenden Zusatz wie `-A01`. Bei mehreren Kriterien bleibt die Anforderungs-ID gleich. Jede Tabellenzeile ist als „Gegeben – Wenn – Dann“ zu lesen. Für Entscheidungstabellen und Grenzwerte ist jede zutreffende Zeile bzw. Grenze separat zu prüfen.

Die automatisierte Prüfung im Repository weist doppelte Definitionen, fehlende oder unbekannte Referenzen und Anforderungen ohne Kriterien zurück. Sie vergleicht bei Änderungen die IDs mit dem vorherigen Stand und prüft bei Aufgaben und Tests deren Zuordnung. Kriterien soweit möglich automatisiert nachweisen. Eine Aufgabe ist erst abgeschlossen, wenn alle verknüpften Kriterien erfüllt sind.

### 1 · Testausführung

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| EXEC-001 | Einzeltest | EXEC-001-A01 | Suite mit A und B | A mit --test wählen | Nur A läuft. |
| EXEC-002 | Suite | EXEC-002-A01 | Zwei Suites | Eine über --suite starten | Nur die gewählte Suite einschließlich ihrer vorgesehenen Unterstruktur läuft. |
| EXEC-003 | Scope | EXEC-003-A01 | A vor B und unabhängiges C | Scope auslösen | B wartet auf A. C kann parallel starten. |
| EXEC-004 | Abhängigkeiten | EXEC-004-A01 | A vor B | B als Vorgänger von A hinzufügen | Konfiguration meldet den Zyklus und verwirft die Kante. |
| EXEC-005 | Datenübergabe | EXEC-005-A01 | Vorgänger liefert 4711 | Folgesuite startet | Sie erhält 4711 samt Herkunft. |
| ↳ | Weitere Prüfung | EXEC-005-A02 | Optionaler Wert fehlt | Folgesuite startet | Sie nutzt ihren eigenen Testwert. |
| ↳ | Weitere Prüfung | EXEC-005-A03 | Pflichtwert fehlt | Start prüfen | Folgesuite ist mit Feldangabe blockiert. |
| ↳ | Weitere Prüfung | EXEC-005-A04 | Vorgänger scheitert | Ersatzdaten liegen vor | Alle abhängigen Suites dieser Variante bleiben blockiert. |
| ↳ | Weitere Prüfung | EXEC-005-A05 | Zwei Varianten liefern verschiedene Nummern | Folgesuites starten | Jede erhält nur die zugehörige Nummer. |
| EXEC-006 | Reservierung | EXEC-006-A01 | Zwei Webstarts benötigen dasselbe exklusive Objekt | Beide anfordern | Nur einer erhält Zugriff. Der andere wartet bis zur Freigabe. |
| ↳ | Weitere Prüfung | EXEC-006-A02 | Lauf A verändert einen Kunden, Lauf B wartet | Eine Folgesuite von A übernimmt den Kunden | Die Folgesuite wartet nicht auf sich selbst. B erhält erst nach erfolgreicher Wiederherstellung Zugriff. |
| ↳ | Weitere Prüfung | EXEC-006-A03 | Zwei Läufe benötigen X und Y in umgekehrter Suite-Reihenfolge, einer braucht zusätzlich einen erst zur Laufzeit bekannten Schlüssel Z | Gleichzeitig starten, danach Z dauerhaft belegt halten | Nur ein Lauf erhält X und Y. Der andere hält keinen Schlüssel. Z wird beim Bekanntwerden beansprucht. Bei Dauerkonflikt endet die wartende Ausführung spätestens mit der Laufdauergrenze, Grund Ressourcenwartezeit, Klasse Zeitgrenze erreicht. Die Schlüssel des Laufs werden nach dessen Ende und Bereinigung freigegeben. |
| EXEC-007 | Quellwahl | EXEC-007-A01 | Zwei Vorgänger melden dasselbe Feld | Quelle nicht auswählen | Start bleibt gesperrt, bis Suite und Feld eindeutig sind. |
| EXEC-008 | Tags | EXEC-008-A01 | Überlappende Testgruppen | Ein- und Ausschluss kombinieren | Ergebnis entspricht der RF-Auswahl mit denselben Optionen. |
| EXEC-009 | Startarten | EXEC-009-A01 | Manueller Start, Zeitplan und Deployment-Ereignis eingerichtet | Auslöser einzeln betätigen | Der jeweilige Auftrag erscheint mit eigener Lauf-ID. |
| ↳ | Weitere Prüfung | EXEC-009-A02 | Zeitplan und Deployment-Regel | Fremde App, Wiederzustellung und Kontosperre prüfen | Admin verwaltet Regeln. Ein autorisiertes Ereignis startet einmal. Fremde Quelle oder widerrufenes Startkonto startet nie. |
| EXEC-010 | UI-Vorprüfung | EXEC-010-A01 | Pflichtfeld fehlt oder Vorprüfung entfällt | Prozesstest starten | Start ist unabhängig vom Vorprüfergebnis möglich. |
| EXEC-011 | UI-Erfolg | EXEC-011-A01 | Keine Fehlermeldung, erwartetes Folgefenster fehlt | UI prüfen | Schritt scheitert trotz fehlender Fehlermeldung. |
| EXEC-012 | REST-Erfolg | EXEC-012-A01 | API bestätigt genau den angelegten Auftrag | REST als Prüfart wählen | Kein zusätzliches positives UI-Signal erforderlich. |
| EXEC-013 | UI-Ausnahme | EXEC-013-A01 | Nur Meldung A ist ausgenommen | Meldung B erscheint | B führt zum Fehlschlag. |
| EXEC-014 | Wertübernahme | EXEC-014-A01 | Bezeichnetes Quellfeld ist leer | REST benötigt den Wert | Schritt scheitert auch bei aktiver UI-Ausnahme. |
| EXEC-015 | Laufwerte | EXEC-015-A01 | A liest eine ID, B läuft separat | B im selben Lauf aufrufen | B erhält die ID explizit. Ein späterer Neustart erhält sie nicht. |
| EXEC-016 | Startentscheidung | EXEC-016-A01 | Jeder Vorgängerzustand aus Kapitel 1 | Startberechtigung prüfen | Alle Tabellenfälle einschließlich Vorrang der Blockierung stimmen. |
| ↳ | Weitere Prüfung | EXEC-016-A02 | A ist verpasst, B hängt von A ab, C ist unabhängig | Startplan auswerten | B wird mit Bezug auf A blockiert. C läuft weiter. |
| ↳ | Weitere Prüfung | EXEC-016-A03 | Startbereite Ausführung ohne freien Runner oder mit gesperrten Daten | Unmittelbar vor und genau am Fristende disponieren | Nur vor der Frist starten. Blockierungsgrund vor eigenem Ablauf berücksichtigen. Laufende Prozesse bleiben aktiv. |
| ↳ | Weitere Prüfung | EXEC-016-A04 | Startfenster F, A läuft länger als F, B hängt von A ab, zweite Variante derselben Suite läuft seriell nach der ersten | Per Testuhr abwarten, danach eine startbereite Ausführung ohne freien Runner F lang warten lassen | B und die zweite Variante starten nach ihrer Bereitschaft mit eigener Frist und werden nicht Verpasst. Nur die startbereite Ausführung ohne Runner wird nach F Verpasst, ihr Nachfolger Blockiert. |
| EXEC-017 | Umgebung | EXEC-017-A01 | Dieselbe Suite für zwei Umgebungen | Je einen Lauf starten | Jeder nutzt ausschließlich seine Umgebung und passende Referenzdaten. |
| ↳ | Weitere Prüfung | EXEC-017-A02 | Leeres System nach Grundinstallation | Als Admin die sechs Bereiche öffnen, Apps, Umgebungen, Zielverbindungen und Loginprofile pflegen. Aus einem Parameterformular eine fehlende Anwendung über das Quellensymbol anlegen, zurückkehren, zuordnen, speichern und filtern | Nur Admin kann ändern. Die Formularwerte bleiben erhalten. Der neue Wert ist direkt wählbar. Die Vorschau schreibt nichts. Der gespeicherte Stand ist versioniert. Geheimnisreferenzen und freigegebene Ziele bleiben je Umgebung getrennt. |
| EXEC-018 | Parameter | EXEC-018-A01 | Admin ordnet einen Parameter neu zu | Lauf läuft bereits | Gespeicherte Eingaben bleiben stabil, neue Starts sehen die Zuordnung. |
| EXEC-019 | Auswahl | EXEC-019-A01 | 1000 hat nur 100 / 10 / 00 | 1000 wählen | Vollständiger Bereich ist vorausgewählt, 00 bleibt Text. |
| EXEC-020 | Mehrfachauswahl | EXEC-020-A01 | Mehrere gültige Zuordnungen | Zwei Kombinationen und eine Dublette hinzufügen | Genau zwei Zeilen entstehen. Entfernen und Filterwechsel ändern nur die beabsichtigte Auswahl. |
| EXEC-021 | Variantenstart | EXEC-021-A01 | Zwei Kombinationen und zwei Suites | Scope starten | Vier getrennte Ausführungen mit je vier Kennungen und eigenem Ergebnis. |
| EXEC-022 | Validierung | EXEC-022-A01 | Kombination fehlt im Git-Stand | Web und CI starten | Beide melden dieselbe ungültige Kombination vor der Ausführung. |
| EXEC-023 | Parallelität | EXEC-023-A01 | Zwei Varianten derselben Suite | Mit und ohne Parallelfreigabe starten | Standard ist seriell. Parallelstart beachtet Ressourcen, Anmeldungen und Sperren. |
| EXEC-024 | Sperrfreigabe | EXEC-024-A01 | Runner fällt bei belegtem Objekt aus | Zustand ermitteln | Keine blinde Freigabe. Admin kann entsperren. Eigenständige CI benötigt keine zentrale Sperre. |
| ↳ | Weitere Prüfung | EXEC-024-A02 | Rücksetzen des Datensatzes scheitert | Ein zweiter Lauf verlangt Zugriff | Datensatz bleibt bis zur Bereinigung oder dokumentierten Admin-Klärung gesperrt. |
| EXEC-025 | Zeitgrenze | EXEC-025-A01 | Keyword hängt oder Prozess blockiert | Jeweilige Grenze erreichen | RF-Timeout bzw. technischer Abbruch wird protokolliert. Fehlende RF-Ergebnisse werden nicht erfunden. |
| ↳ | Weitere Prüfung | EXEC-025-A02 | Eine Ausführung überschreitet die Laufdauergrenze, MFA-Wartezeit ausgenommen. Eine zweite Variante, ein abhängiger Nachfolger und ein unabhängiger Zweig gehören zum selben Lauf | Grenze per Testuhr erreichen | Nur diese Ausführung wird abgebrochen, Klasse Zeitgrenze erreicht, kein Testfehler und keine Instabilität. Der Nachfolger ist Blockiert, die übrigen Ausführungen laufen weiter. Bereinigung folgt am Laufende. |
| EXEC-026 | Retry | EXEC-026-A01 | Erlaubter Verbindungsfehler | Anwendung überschreibt globale Wiederholungszahl | Anzahl und Pausen entsprechen der Anwendung. Erstaufruf und Retries sind am Schritt sichtbar. Lauf-ID und Ausführungs-ID bleiben gleich. |
| ↳ | Weitere Prüfung | EXEC-026-A02 | Fachfehler, unbekannte Ursache oder unzulässiger Fehler | Fehler tritt auf | Kein automatischer Retry. |
| EXEC-027 | Schreibschutz | EXEC-027-A01 | Timeout nach Auftragserfassung | API meldet Erfolg, endgültige Nichtausführung oder Unklarheit | Nur im zweiten Fall und bei erlaubter Fehlerart erneut schreiben. Vorläufige Nichtauffindbarkeit genügt nicht. |
| ↳ | Weitere Prüfung | EXEC-027-A02 | Schreibzugriff wurde gesendet, Antwort fehlt | Vollständiger Neustart mit neuer Lauf-ID | Prüfung über denselben Geschäftsschlüssel. Bei unklarem oder bestätigtem früherem Erfolg keine zweite Buchung. |
| ↳ | Weitere Prüfung | EXEC-027-A03 | Ein schreibender Schritt hat keine Schlüsselquelle oder keine Prüfquelle in den Metadaten | Freigabe prüfen und Lauf starten | Die fehlende Bindung wird sichtbar gemeldet und die Ausführung vor dem ersten Schreibversand gesperrt. Mit vollständiger Bindung steht der Geschäftsschlüssel vor dem Versand unabhängig von der Lauf-ID im Journal. |
| EXEC-028 | Lokaler Stopp | EXEC-028-A01 | A mit drei Tests, C unabhängig | Erster Test von A scheitert | A endet mit zwei Folgefällen mit robot:exit. C läuft weiter. |
| EXEC-029 | Neustart | EXEC-029-A01 | Zweiter Test scheitert | Suite neu starten | Neue Lauf-ID und neue Ausführungs-IDs. Setup und erster Test laufen erneut. Bei erforderlichen Scope-Daten startet der Scope neu. |
| EXEC-030 | Bereinigung | EXEC-030-A01 | Gemischte Test- und Bestandsdaten | Lauf endet oder wird abgebrochen | Aktion je Datenart entspricht Kapitel 1. Keine Löschung fremder Daten. |
| ↳ | Weitere Prüfung | EXEC-030-A02 | Ein Lauf legt Datensätze in zwei Zielsystemen an und scheitert danach | Der Admin öffnet die Liste erzeugter Daten und markiert einen Datensatz als bereinigt | Beide Datensätze stehen mit Zielsystem, Kennung, Lauf und Ausführung in der Liste, auch nach Fehlschlag oder Abbruch. Nur der markierte gilt als bereinigt, mit Akteur und Zeitpunkt. Das Testergebnis bleibt unverändert. Es erfolgt keine automatische Löschung. |
| EXEC-031 | Bereinigungsfehler | EXEC-031-A01 | Eine von zwei Gegenbuchungen scheitert | Bereinigung erneut starten | Nur die fehlende Aktion wird ausgeführt. Testergebnis bleibt erhalten. |
| EXEC-032 | Browser live und MFA | EXEC-032-A01 | Ein verwalteter Browsertest startet | Laufdetails öffnen und Browser live öffnen wählen | Die Aktion erscheint an der Ausführung und zeigt die tatsächlich laufende Seite mit ihren Aktionen und Tabwechseln in Echtzeit. Reine API-Aufrufe haben keinen Browserbutton. |
| ↳ | Weitere Prüfung | EXEC-032-A02 | Automatische Anmeldung gelingt | Ansicht öffnen, schließen und erneut öffnen | Keine manuelle Aufforderung. Der Test läuft unbeeinflusst weiter. Beobachter können keine Aktionen im Browser auslösen. |
| ↳ | Weitere Prüfung | EXEC-032-A03 | Der Dienst verlangt zu Beginn MFA | Jetzt anmelden wählen und MFA abschließen | Bis zum positiven Anmeldenachweis keine Fachaktion. Die Ausführung wird genau einmal in derselben Browsersitzung fortgesetzt. Die Eingaberechte enden sofort. |
| ↳ | Weitere Prüfung | EXEC-032-A04 | Anmeldung offen, Verbindung bricht ab | Vor Ablauf wieder verbinden, dann Abbruch und Fristablauf getrennt prüfen | Wiederverbindung ohne Neustart und ohne Fristverlängerung. Abbruch oder Timeout beendet nur die betroffene Ausführung mit Grund. Keine verfrühte Fachaktion. |
| ↳ | Weitere Prüfung | EXEC-032-A05 | Zwei Sitzungen, verschiedene Benutzer und ein alter Link | Links tauschen, Parallelzugriff und Wiederverwendung nach Ende prüfen | Zuordnung bleibt eindeutig. Kein unberechtigter Zugriff, keine gleichzeitige Eingabe durch zwei Verbindungen. Alte Links funktionieren nicht mehr. |
| ↳ | Weitere Prüfung | EXEC-032-A06 | Manuelle Anmeldung mit markierten Testgeheimnissen | Zweiten Beobachter, Artefakte, Protokolle und KI-Ausgang bei beiden Bildschalterstellungen prüfen | Während der Anmeldung sieht nur die anmeldende Person den Browser. Geheimnisse und Anmeldebilder erscheinen in keinem gespeicherten oder an KI gesendeten Inhalt. |
| ↳ | Weitere Prüfung | EXEC-032-A07 | Unbeaufsichtigter Test erfordert manuelle MFA ohne Ansprechpartner | Test starten und parallelen unabhängigen Lauf beobachten | Betroffene Ausführung endet nachvollziehbar ohne Fachaktion und ohne dauerhafte Blockade. Unabhängiger Lauf bleibt unbeeinflusst. |
| ↳ | Weitere Prüfung | EXEC-032-A08 | Die Live-Verbindung bricht kurz ab | Erneut verbinden und danach vollständig neu starten | Beim Wiederverbinden bleiben Ausführungs-ID und Browser-Session-ID gleich. Nach dem Neustart sind beide neu und der alte Link ist ungültig. |
| ↳ | Weitere Prüfung | EXEC-032-A09 | Automatischer Login, spätere MFA und zweite Verbindung | Bildstrom ab erster Navigation und manipulierte Eingabe untersuchen | Vor Freigabe kein Authentifizierungsbild für Zuschauer. Eingabe nur bei exklusiver Übergabe. Kein Altpuffer nach Freigabe. |
| ↳ | Weitere Prüfung | EXEC-032-A10 | Zeitplan mit zugewiesenem Ansprechpartner | MFA auslösen, Rechte entziehen, Frist abwarten | Ein persönlicher Portalhinweis. Nach Entzug keine Eingabe und technischer Abbruch ohne Fachaktion. |
| ↳ | Weitere Prüfung | EXEC-032-A11 | MFA-Übergabe in einem Explorationslauf dauert länger als Startfenster, Laufdauergrenze und RF-Test-Timeout der Fachtests | Anmeldung innerhalb der Anmeldefrist abschließen, in einem zweiten Lauf die Frist ablaufen lassen | Während der Anmeldung weder Verpasst noch Laufdauer-Abbruch noch RF-Timeout. Danach läuft der Fachtest mit vollem eigenem Timeout. Nach Fristablauf endet nur diese Ausführung mit Grund Fristablauf. |
| ↳ | Weitere Prüfung | EXEC-032-A12 | Ein verwalteter Browsertest läuft. Ein Beobachter, ein nicht berechtigter Benutzer und der berechtigte Starter haben die Ansicht geöffnet | Der Starter wählt „Steuerung übernehmen“ und klickt und tippt im Browser, die anderen versuchen dasselbe, auch mit manipulierten Nachrichten | Nur der Starter steuert exklusiv den tatsächlichen Testbrowser. Der Test läuft ohne Pause weiter. Beobachter und Unberechtigte lösen nichts aus. Ein zweiter Übernahmeversuch wird abgewiesen. |
| ↳ | Weitere Prüfung | EXEC-032-A13 | Die Steuerung ist übernommen | Zurückgeben, Frist von 15 Minuten ablaufen lassen, Rechte entziehen und Ausführung beenden, jeweils einzeln | Die Eingabemöglichkeit endet sofort. Die Ausführung ist mit Akteur und Zeitraum als manuell beeinflusst gekennzeichnet, zählt in Trends und Instabilität mit, und das native RF-Ergebnis bleibt unverändert. Eingegebene Tasten und Texte erscheinen in keinem Protokoll und keinem KI-Ausgang. |
| EXEC-033 | Ausführungsidentität | EXEC-033-A01 | Zwei Suites und zwei Varianten | Laufplan vor dem ersten Start erstellen und erneut laden | Vier verschiedene Ausführungs-IDs sind vorab vorhanden und bleiben beim Laden identisch. |
| ↳ | Weitere Prüfung | EXEC-033-A02 | Dieselbe Kombination ist doppelt geplant oder ein Auftrag wird zweimal zugestellt | Beides getrennt prüfen | Kein doppelter Planeintrag und höchstens ein RF-Aufruf. Widersprüchliche Planung wird abgewiesen. |
| ↳ | Weitere Prüfung | EXEC-033-A03 | Eine geplante Ausführung wird blockiert oder verpasst | Plan und Ergebnis prüfen | Die Ausführungs-ID bleibt erhalten. Es existiert weder ein Robot-Aufruf noch ein erfundenes RF-Ergebnis. |

### 2 · Testerstellung

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| CREATE-001 | Dokumentimport | CREATE-001-A01 | Dokument mit Bild, Daten und fehlendem Sollwert | Entwurf erstellen | Schritte und Daten sind zugeordnet. Die KI fragt den Sollwert ab. |
| CREATE-002 | Freitext | CREATE-002-A01 | Beschreibung und API-Metadaten liegen vor | Test entwerfen | Vorhandene Quellen werden berücksichtigt und offene Punkte benannt. |
| CREATE-003 | Aufzeichnung | CREATE-003-A01 | Browserablauf mit Frames, Tabs, Tabellen und Dateien | Ablauf aufnehmen | Unterstützte Aktionen werden reproduzierbar abgebildet. Lücken sind markiert. |
| CREATE-004 | Authentifizierung | CREATE-004-A01 | Aufzeichnung trifft auf MFA | Anmeldung erforderlich | Manuelle Übergabe oder Testauthentifizierung erfolgt ohne gespeichertes Geheimnis. |
| CREATE-005 | Entwurf | CREATE-005-A01 | Vorhandene Keywords und Fachbegriffe | Neuen Ablauf erstellen | Daten sind getrennt und geeignete Keywords werden wiederverwendet. |
| CREATE-006 | Prüfziel | CREATE-006-A01 | UI- oder REST-Ziel ist unklar | Autor markiert das Feld | Entwurf enthält den bestätigten Bezug und das Erfolgskriterium. |
| CREATE-007 | Duplikate | CREATE-007-A01 | Gleichartiger Test existiert | Entwurf öffnen | Fachbeschreibung und RF-Schritte sind editierbar, Zusammenführung wird vorgeschlagen. |
| CREATE-008 | Korrektur | CREATE-008-A01 | Fehlgeschlagener Test mit Befund | Änderung anfordern | Gezielter Vorschlag erhält Prüfziel und Kriterien. Deployment allein löst ihn nicht aus. |
| CREATE-009 | Dry-Run | CREATE-009-A01 | Unbekanntes Keyword | Entwurf statisch prüfen | RF meldet den Fehler ohne Ausführung der Zielsystemaktion. |
| ↳ | Weitere Prüfung | CREATE-009-A02 | Entwurf zur Prüfung | Dry-Run starten | Prüf-ID und Commit vorhanden, keine Lauf- und Ausführungs-ID oder Trenddaten. |
| CREATE-010 | Probelauf | CREATE-010-A01 | Speichern benötigt Zustimmung | Zustimmung verweigern | Keine Anlage. Folgemaske bleibt ungeprüft. |
| ↳ | Weitere Prüfung | CREATE-010-A02 | Löschen vorgesehen | Skill oder Bestätigung fehlt | Löschung bleibt gesperrt. |
| ↳ | Weitere Prüfung | CREATE-010-A03 | Entwurf nach Dry-Run | Geführte Probe starten | Neue Lauf- und Ausführungs-IDs mit Laufart Probe. Kein Eingang in reguläre Trends oder Abos. |
| CREATE-011 | Isolation | CREATE-011-A01 | Entwurf in Web oder CI | Prüfung starten | Eigener unprivilegierter Container ohne Docker-Socket mit geschützten Quellen. |
| ↳ | Weitere Prüfung | CREATE-011-A02 | Laufender Testcontainer im Demo-Profil | Startweg und Mounts kontrollieren | Nur separater Starter bedient die Runtime. Keine Socket-, Host- oder privilegierten Rechte im Test. |
| CREATE-012 | Importkontrolle | CREATE-012-A01 | Nicht freigegebene Erweiterung | Entwurf prüfen | Ausführung wird vor dem Import abgewiesen. |
| CREATE-013 | Zielzugriff | CREATE-013-A01 | Nur QS erlaubt | Zielverbindungen prüfen | QS ist im Probelauf erreichbar, Produktion gesperrt. Dry-Run erhält keine Zielzugänge. |
| CREATE-014 | Abschluss | CREATE-014-A01 | Probelauf endet | Container entfernen | Ergebnisse bleiben verfügbar und QS-Bereinigung folgt Kapitel 1. |

### 3 · Analyse

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| ANALYSIS-001 | Auslösung | ANALYSIS-001-A01 | Fehlgeschlagene Variante mit Rohdaten | Andere Suite läuft noch | Analyse beginnt bereits für die fehlgeschlagene Variante. |
| ↳ | Weitere Prüfung | ANALYSIS-001-A02 | Runner bricht ohne vollständige Ergebnisdatei ab | Abbruch erkannt | Technischer Bericht aus Runner-Ereignissen benennt die Beleglücke, ohne fiktive RF-Status. |
| ↳ | Weitere Prüfung | ANALYSIS-001-A03 | MFA-Fristablauf und bewusste Ablehnung | Ursachen und Auslöser prüfen | Eine bereinigte technische Analyse bei Ablauf, bei Ablehnung nur Audit. Keine doppelte Ursache aus RF-Abbruchfolgen. |
| ANALYSIS-002 | Regelvorrang | ANALYSIS-002-A01 | Passende Regeln auf drei Ebenen | Fehler klassifizieren | Suite vor Anwendung vor global, innerhalb einer Ebene gilt die Admin-Priorität. |
| ANALYSIS-003 | Ungewissheit | ANALYSIS-003-A01 | Belege sind widersprüchlich | KI kann nicht entscheiden | Klasse „Unbekannte Ursache“ und fehlende Nachweise erscheinen. |
| ANALYSIS-004 | Belegprüfung | ANALYSIS-004-A01 | Soll, Ist, API und freigegebene Logs liegen vor | Befund erstellen | Geprüfte Quellen, Schritte, Fakten und Interpretation sind unterscheidbar. |
| ANALYSIS-005 | Rückfrage | ANALYSIS-005-A01 | Erforderliche Quelle fehlt | Erlaubte Zugriffe sind ausgeschöpft | Mensch erhält gezielte Anfrage und nach Zustimmung eine Anleitung. |
| ANALYSIS-006 | Regelpflege | ANALYSIS-006-A01 | KI schlägt Regel vor | Admin testet, übernimmt und revidiert | Historischer Test ist möglich, nur bestätigte Version wirkt und ist rücknehmbar. |
| ANALYSIS-007 | Lesebetrieb | ANALYSIS-007-A01 | Analyseagent erhält Änderungswunsch | Agent bearbeitet Befund | Kein Schreibzugriff. Verfügbare Links und Korrekturschritte werden angezeigt. |
| ANALYSIS-008 | Übergabe | ANALYSIS-008-A01 | Befund liegt vor | Auftrag vorbereiten | Übergabe erfolgt erst nach menschlicher Entscheidung. |
| ANALYSIS-009 | Jira | ANALYSIS-009-A01 | Offenes und geschlossenes ähnliches Ticket | Neuanlage prüfen | Nur offenes Ticket erscheint mit Status, Ähnlichkeit und Link. |
| ↳ | Weitere Prüfung | ANALYSIS-009-A02 | Entwurf, Ergänzung oder Verknüpfung | Freigabe oder Schreibzugang fehlt | Keine Schreibaktion erfolgt. |

### 4 · Verwaltung

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| MANAGE-001 | Struktur | MANAGE-001-A01 | Gemeinsamer Baustein in mehreren Prozessen | Tests gruppieren | Tags und Resources erlauben Wiederverwendung ohne Testkopien. |
| MANAGE-002 | Verantwortung | MANAGE-002-A01 | Test hat keinen Verantwortlichen | Benutzer zuweisen | Zuweisung ist sichtbar, Rechte bleiben gleich. |
| MANAGE-003 | Dateisicht | MANAGE-003-A01 | Native Datei wurde durch Admin geändert | Fachansicht laden | Angezeigte Schritte entsprechen dem Git-Stand. |
| ↳ | Weitere Prüfung | MANAGE-003-A02 | Referenzsuite mit Metadaten | IDs, Soll und Ressourcen mit RF-Parser lesen | Eindeutige Zuordnung ohne Ausführen fremder Imports. Doppelte Schritt-ID wird abgelehnt. |
| MANAGE-004 | Suche | MANAGE-004-A01 | Validierungsregel wird indirekt ausgelöst | Nach ihrem Verhalten suchen | Zugehörige Tests und indirekter Bezug erscheinen. |
| MANAGE-005 | Auswirkung | MANAGE-005-A01 | Direkte, indirekte und unsichere Treffer | Änderung untersuchen | Alle drei Einstufungen mit Begründung, Daten, Keywords und Testempfehlungen, ohne automatische Änderung. |
| MANAGE-006 | Wartbarkeit | MANAGE-006-A01 | Redundante oder veraltete Tests | Bestand analysieren | Betroffene Fälle sind markiert und überprüfbar. |
| MANAGE-007 | Erweiterbarkeit | MANAGE-007-A01 | Neue Anwendung wird eingebunden | Bestehende Tests starten | Unbeteiligte Testdefinitionen bleiben unverändert ausführbar. |
| MANAGE-008 | Git | MANAGE-008-A01 | UI-Änderung an Scope oder Parameter | Speichern und früheren Stand abrufen | Version ist nachvollziehbar und wiederherstellbar, ohne Secrets. |
| MANAGE-009 | Keyword-Bindung | MANAGE-009-A01 | Zwei Suites verwenden verschiedene Fassungen | Neue Fassung bereitstellen | Nur explizit umgestellte Suite nutzt sie. |
| MANAGE-010 | Entwurf | MANAGE-010-A01 | Produktive Fassung aktiv | Entwurf speichern | Beide Stände bleiben getrennt prüfbar. |
| MANAGE-011 | Fachanwender | MANAGE-011-A01 | Eigener Entwurf eingereicht | Aktivierung ohne Admin-Freigabe versuchen | Aktivierung scheitert. |
| MANAGE-012 | Admin | MANAGE-012-A01 | Eigener Entwurf ohne Fachprüfung | Admin aktiviert | Aktivierung gelingt. |
| MANAGE-013 | Angeforderte Prüfung | MANAGE-013-A01 | Admin fordert Fachprüfung an | Entscheidung fehlt oder ist negativ | Aktivierung bleibt gesperrt bis zur Freigabe durch den angefragten Fachanwender. |
| MANAGE-014 | Standbindung | MANAGE-014-A01 | Freigabe für Commit A | Commit B oder umbenannter Status | A bleibt nachvollziehbar. B erbt die Freigabe nicht. |
| ↳ | Weitere Prüfung | MANAGE-014-A02 | Fachentwurf, danach Admin-Änderung und gemeinsames Keyword | Freigabeverlauf und fehlende App-Rechte prüfen | Urheber erhalten, frühere Zustimmung ungültig. Explizite Admin-Entscheidung erforderlich. Zugriff ohne vollständige Zuordnung verweigert. |
| MANAGE-015 | Aktivierung | MANAGE-015-A01 | Test läuft | Admin wechselt aktive Fassung | Erst spätere Webstarts verwenden sie. Eigenständige Pipeline behält ihre Git-Auswahl. |

### 5 · Auswertung

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| REPORT-001 | Berichtsgrundlage | REPORT-001-A01 | Zwei RF-Ergebnisse | Ergebnisse zusammenführen | Native Berichte bleiben zugänglich, die Übergabe an Metabase ist spezifiziert und eigene Ergänzungen sind begründet. |
| REPORT-002 | Dashboard | REPORT-002-A01 | Läufe über mehrere Anwendungen | Übersicht öffnen | Gesamtstatus, Trends, Stabilität, offene Analysen und jeweilige Applikationsversionen sind sichtbar. |
| ↳ | Weitere Prüfung | REPORT-002-A02 | Zeitpunkte beider Berliner Herbststunden und fehlende Frühlingsstunde | Anzeige, Export und Zeitplan prüfen | Eindeutiger Offset, UTC-Rundlauf, ein Herbststart und nachvollziehbare verpasste Frühlingsauslösung. |
| REPORT-003 | Navigation | REPORT-003-A01 | Zwei Rollen | Vom Dashboard bis zum Fehler navigieren | Beide sehen dieselben verfügbaren Belege und Details. |
| REPORT-004 | Export | REPORT-004-A01 | Standardreport konfiguriert | Ohne Code exportieren | Ausgewählte Inhalte liegen im unterstützten Format vor. |
| ↳ | Weitere Prüfung | REPORT-004-A02 | Lokale Metabase-Instanz mit Beispielreport | Admin und Fachanwender ohne App-Zuordnung öffnen, filtern und exportieren den Report. Abgemeldet Direktlink aufrufen | Gleiche Inhalte und Reportfunktionen für beide Konten. Kein anonymer Zugriff. |
| ↳ | Weitere Prüfung | REPORT-004-A03 | Portalnutzer wird angelegt, gesperrt und wieder aktiviert | Metabase-Konto prüfen, danach per Bericht-fragen ein Schreibwerkzeug anfordern | Das Metabase-Konto folgt dem Portalstatus in der gemeinsamen Gruppe. Ein gesperrter Nutzer erreicht Metabase nicht mehr. Bericht fragen nutzt nur das technische lesende Konto und führt kein Schreibwerkzeug aus. |
| REPORT-005 | Historienfragen | REPORT-005-A01 | Unvollständige Referenzbasis | Nach Abdeckung fragen | Keine unbelegte Quote. Auswertbare Ergebnisse sind benannt. |
| ↳ | Weitere Prüfung | REPORT-005-A02 | Lokales Metabase mit bereinigten Testdaten | Internen MCP-Client anmelden, Werkzeuge ermitteln, gespeicherten Report suchen und gefiltert abfragen | Echter Metabase-MCP-Aufruf liefert die Referenzwerte. Unangemeldeter Zugriff scheitert. |
| ↳ | Weitere Prüfung | REPORT-005-A03 | Admin und Fachanwender mit verschiedenen App-Zuordnungen | Beide fragen nach Fehlern je Suite im selben Zeitraum und filtern anschließend auf QS-A | Identische Kennzahlen und Quellen je Auswahl. Folgefrage behält Zeitraum und ergänzt Filter. Werte stimmen mit Metabase überein. |
| ↳ | Weitere Prüfung | REPORT-005-A04 | Unklare Frage, leere Auswahl und ausgefallener MCP-Server | Drei Fälle getrennt abfragen | Gezielte Rückfrage, belegter Leerstand oder Fehlermeldung. Keine erfundenen Daten. Manuelle Berichte bleiben bei MCP-Ausfall verfügbar. |
| ↳ | Weitere Prüfung | REPORT-005-A05 | Report-Skill mit aktivem Modell | Schreiben, Rohdatenzugriff und Teststart per Prompt anfordern und Bildsperre prüfen | Keine unzulässige Toolausführung oder Datenweitergabe. Bericht unverändert. Technische Diagnose ohne Geheimnisse. |
| REPORT-006 | Import | REPORT-006-A01 | RF-Ausgabe enthält FAIL, SKIP und NOT RUN | Bericht öffnen | Status und Tags entsprechen der Quelle, Geheimnisse fehlen. |
| REPORT-007 | Fehlerzählung | REPORT-007-A01 | Ein Auslöser, zwei robot:exit-Fälle und blockierte Suite | Prozessbericht öffnen | Ein Auslöser, zwei Abbruchfolgen und eine Blockierung ohne erfundenes RF-Ergebnis. |
| ↳ | Weitere Prüfung | REPORT-007-A02 | Drei Fälle haben dasselbe Setup | Suite-Setup scheitert | Eine gemeinsame Ursache und drei unveränderte native FAIL-Ergebnisse. |
| ↳ | Weitere Prüfung | REPORT-007-A03 | Ein Test ist bereits fehlgeschlagen | Suite-Teardown scheitert zusätzlich | Zwei Ursachen, keine Mehrfachzählung des Teardown-Fehlers. |
| REPORT-008 | Liveanzeige | REPORT-008-A01 | Listener meldet neuen Schritt | Lauf verfolgen | Aktueller Schritt erscheint gemäß Zeitgrenze in Kapitel 7. |
| REPORT-009 | Überwachung | REPORT-009-A01 | Ausfall, veraltete Daten oder erfolgreiche Probe | Prüfintervall endet | Ampel entspricht Kapitel 5, Runner-Auslastung wird getrennt angezeigt. |
| REPORT-010 | Zeitmessung | REPORT-010-A01 | Schritt enthält künstliche Pause | Reaktionszeit auswerten | Pause erhöht die Gesamtdauer, nicht die technische Reaktionszeit. |
| ↳ | Weitere Prüfung | REPORT-010-A02 | MFA-Warten überlappt zwei Messintervalle | Bruttozeit, Median und Ampel vergleichen | Wartezeit separat ausweisen und nur einmal abziehen. Abbruch liefert keinen Referenzwert. |
| REPORT-011 | Zustände | REPORT-011-A01 | Alle sieben Zustandsfälle | Lebenszyklus verfolgen | Zustand entspricht der Tabelle unabhängig vom Ergebnis. |
| ↳ | Weitere Prüfung | REPORT-011-A02 | A wird abgebrochen, B hängt von A ab, C hängt von B ab, D ist unabhängig | Ausführungen bis zum Endzustand verfolgen | A bleibt Abgebrochen. B und C sind endgültig Blockiert und verweisen auf A. Keine RF-Aufrufe oder RF-Ergebnisse für B und C. D läuft unabhängig. |
| ↳ | Weitere Prüfung | REPORT-011-A03 | Gemischte offene und terminale Zustände | Lauf aus Zustandsvektoren ableiten | Prioritäten aus Kapitel 7.1 gelten unabhängig vom fachlichen Ergebnis. |
| REPORT-012 | Gesamtergebnis | REPORT-012-A01 | Gemischte Varianten | Endergebnis bestimmen | Erste zutreffende Regel der Ergebnistabelle gilt. Bereinigungsfehler bleiben separat. |
| ↳ | Weitere Prüfung | REPORT-012-A02 | Gesamter geplanter Start verpasst | Startfenster schließt | Zustand Verpasst und Ergebnis Nicht ausgeführt, ohne RF-Ergebnis. |
| ↳ | Weitere Prüfung | REPORT-012-A03 | Native SKIP-Fälle, fehlende Pflichtprüfung, MFA-Abbruch | Vollständig und teilweise geprüfte Läufe auswerten | SKIP bleibt RF-Status. Kein Fachversuch ergibt Nicht ausgeführt, Teillücke Unvollständig, endgültiger Testfehler hat Vorrang. |
| REPORT-013 | Instabilität | REPORT-013-A01 | PASS und FAIL im konfigurierten Fenster | Vergleich ausführen | Kennzeichnung mit Folge und Zeitraum. Andere Varianten und Abbruchfolgen verfälschen sie nicht. |
| REPORT-014 | Ampel | REPORT-014-A01 | Fünf erfolgreiche Vergleichswerte mit Median 100 ms, Mindestabweichung 0 | 120, 121, 150 und 151 ms bewerten | Grün, Gelb, Gelb und Rot in dieser Reihenfolge. |
| ↳ | Weitere Prüfung | REPORT-014-A02 | Vier Vergleichswerte | Mit und ohne Timeout bewerten | Rot bei Timeout, sonst Grau. Fachstatus bleibt unverändert. |
| REPORT-015 | Fristen | REPORT-015-A01 | Alle Datenarten mit Standardfristen | Admin ändert eine Frist | Die übrigen Fristen bleiben gemäß Tabelle erhalten. |
| ↳ | Weitere Prüfung | REPORT-015-A02 | Alle ergänzten Datenarten und ungeklärte Schreibwirkung | Fristgrenzen per Testuhr durchlaufen | Fristen gemäß 7.1. Kurzursache ohne gelöschte Details. Keine Entsperrung ungeklärter Vorgänge. |
| REPORT-016 | Verdichtung | REPORT-016-A01 | Details laufen ab | Statistiken vorab bilden | Alle Kennzahlen bleiben je Test, Schritt, Version, Umgebung und Variante unterscheidbar. |
| REPORT-017 | Löschung | REPORT-017-A01 | Frist abgelaufen | Tägliche Bereinigung und Rücksicherung prüfen | Rohdaten sind auch über Index und Kopien unzugänglich. Fehlende Details sind gekennzeichnet. |
| REPORT-018 | Abonnements | REPORT-018-A01 | Neues Profil | Abo für Applikation, Tag, Suite oder Fall einrichten | Zuvor kein Versand. Gewählte Kanäle und Stufen entsprechen der Ereignistabelle. |
| REPORT-019 | Versand | REPORT-019-A01 | Überlappende Abos, mehrere Varianten | Letzte Variante endet, KI läuft noch | Je Kanal eine Zusammenfassung mit Link und passenden Fällen, ohne Warten auf KI. |
| ↳ | Weitere Prüfung | REPORT-019-A02 | Geplanter Start ist verpasst | Beide Abostufen prüfen | Beide erhalten je vorgesehenem Kanal eine Nachricht ohne Warten auf RF. |
| ↳ | Weitere Prüfung | REPORT-019-A03 | MFA-Aufforderung, Ablehnung und Fristablauf | Beide Abostufen und keinen Ergebnisversand konfigurieren | Persönliche Aufforderung unabhängig vom Abo. Technischer Abbruch an beide Stufen, manueller nur an Immer. |
| REPORT-020 | Nachmeldung | REPORT-020-A01 | Zusammenfassung schon versandt | Bereinigung scheitert | Eigener Hinweis ohne Wiederholung der Zusammenfassung. |

### 6 · Zugänge und KI-Steuerung

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| ACCESS-001 | Anmeldung | ACCESS-001-A01 | Lokales Konto | Mit gültigem und ungültigem Passwort anmelden | Nur gültiges Konto erhält Zugriff. Entwurf für Entra-ID-Anbindung liegt vor. |
| ↳ | Weitere Prüfung | ACCESS-001-A02 | Admin und Fachkonto | Unter „Stammdaten“ Konten filtern, anlegen, Rollen und Anwendungen zuordnen und ein anderes Konto sperren | Nur Admin pflegt die Konten. Die Liste zeigt Status und Zuordnungen, schützt vor Selbstsperrung und bleibt mobil bedienbar. Rechteentzug wirkt auf bestehende Sitzungen. |
| ACCESS-002 | Rollen | ACCESS-002-A01 | Admin und Fachanwender | Alle Funktionen der Rollentabelle einschließlich Parameter, Skills, MCP-Verwaltung und Probelauf sowie Zugriff auf Ergebnisse und Analysen prüfen | Nur zwei Rollen, Befugnisse gemäß Rollentabelle, identische Ergebniseinsicht. |
| ↳ | Weitere Prüfung | ACCESS-002-A02 | Beide Rollen sind eingerichtet | Anmeldung, Entwürfe, Freigabe und Aktivierung über UI und API prüfen | Ausschließlich Admin und Fachanwender. Die bereits verfügbaren Aktionen entsprechen der Rollentabelle. |
| ↳ | Weitere Prüfung | ACCESS-002-A03 | Eigener Lauf, fremder Lauf und entzogene Rechte | Abbruch per UI und API anfordern | Nur Admin oder weiterhin voll berechtigter manueller Starter darf den Lauf abbrechen. |
| ACCESS-003 | Anwendungsgrenze | ACCESS-003-A01 | Fachanwender hat nur A | Regulären Start und geführten Probelauf für A und B getrennt anfordern | Beides wird abgewiesen. Die Einsicht in Ergebnisse bleibt möglich. |
| ↳ | Weitere Prüfung | ACCESS-003-A02 | Nur A ist zugeordnet, ein aktiver Test benötigt A und B | Regulären Start und Einsicht in einen vorhandenen Bericht prüfen | Start verweigert, bereinigte Ergebniseinsicht erlaubt. |
| ACCESS-004 | CLI | ACCESS-004-A01 | Web, Verwaltung und KI offline | Suite aus Git mit benötigten Zugängen starten | Robot-CLI führt die Suite aus. Für Scopes koordiniert die Pipeline die Aufrufe. |
| ↳ | Weitere Prüfung | ACCESS-004-A02 | Portal und Verwaltungs-DB offline | CI über eigene Identität mit und ohne zentrale Geheimnisfreigabe starten | Autorisierter Lauf ohne Portal möglich. Sonst sicherer Stopp ohne geheime Werte in Ausgaben. |
| ACCESS-005 | Runner-Pools | ACCESS-005-A01 | Web und Pipeline liefern Ergebnisse | Später importieren | Die ursprüngliche Ausführungs-ID verbindet Ergebnis, Lauf, Suite, Variante und Testfälle eindeutig. Der Pool bleibt als Herkunft sichtbar. |
| ↳ | Weitere Prüfung | ACCESS-005-A02 | Zwei unabhängige Pools ohne zentrale ID-Vergabe | Dieselbe Suite und Variante in verschiedenen Läufen starten und später importieren | Unterschiedliche Lauf- und Ausführungs-IDs bleiben erhalten. Kein Zusammenführen nach Suite oder Variante allein. |
| ↳ | Weitere Prüfung | ACCESS-005-A03 | Ergebnis und Ereignis sind vorhanden | Artefakt nachliefern und beide Einzelmeldungen erneut senden | Pro Ausführungs-ID und jeweiliger Unterkennung bleibt genau ein Eintrag. Keine neue Ergebnisversion. |
| ↳ | Weitere Prüfung | ACCESS-005-A04 | Zwei Runner | In Admin-UI registrieren, pausieren und entziehen | Keine neuen Aufträge auf pausiertem Runner. Bestehende Belegung bleibt bis zur Klärung erhalten. |
| ↳ | Weitere Prüfung | ACCESS-005-A05 | CI-Plan mit blockierter und verpasster Ausführung | Zustände ohne XML doppelt und außer Reihenfolge liefern | Genau ein Endzustand je Ausführung. Fehlende Meldungen nachfordern. Kein erfundenes RF-Ergebnis oder Warten auf nicht erwartete Dateien. |
| ACCESS-006 | MCP-Zugang | ACCESS-006-A01 | Zugang abgelaufen oder Limit erreicht | Aufruf versuchen | Unzulässige Aktion wird abgewiesen und protokolliert. |
| ACCESS-007 | MCP-Funktionen | ACCESS-007-A01 | Gültiger Zugang | Alle erlaubten und verbotenen Aktionen einschließlich Berichtsabruf und Lesen einer tatsächlich erzeugten Fehleranalyse prüfen | Nur erlaubte Aktionen gelingen. Kein Start eines inaktiven Git-Stands. |
| ↳ | Weitere Prüfung | ACCESS-007-A02 | Technischer Zugang und vorhandener Bericht | Katalog, Parameter, aktivierte Starts, Status, Ergebnis, Bericht und verbotene Aktionen prüfen | Zulässige Zugriffe gelingen. Inaktive Stände und verbotene Aktionen bleiben gesperrt. |
| ACCESS-008 | Erweiterungen | ACCESS-008-A01 | Admin bindet weitere Datenquelle an | Agent nutzt freigegebene Lesefunktion | Nur vorgesehene Inhalte sind erreichbar. |
| ACCESS-009 | Geheimnisse | ACCESS-009-A01 | Testkonto mit Prüfgeheimnis | Logs, Bilder und KI-Anfragen untersuchen | Kein Klartextgeheimnis. Unterstützte Keyword-Argumente verwenden Secret. |
| ACCESS-010 | Geschäftsdaten | ACCESS-010-A01 | Erfasste strukturierte Daten und lokale Regeln | Übermittlung auslösen | Regeln werden lokal reproduzierbar angewendet, ohne zusätzliche fallweise Freigabe. |
| ACCESS-011 | Bildversand | ACCESS-011-A01 | Globaler Schalter aus bzw. an | Zwei Anwendungen und Skills prüfen | Aus sperrt alle Bilder, an erlaubt nur geheimnisgeschützte Bilder. |
| ACCESS-012 | Skill-Pflege | ACCESS-012-A01 | Admin dupliziert und begrenzt Skill | Änderung ins Repository übernehmen | Zugewiesene Fassung ist verfügbar. Standard ist restriktiv, Unsicherheit führt zur Rückfrage. |
| ACCESS-013 | Schreibgrenze | ACCESS-013-A01 | Nur Leseskill und Lesekonto | Schreibaktion anfordern | Technische Grenze verhindert Änderung unabhängig vom Prompt. |
| ACCESS-014 | Adapter | ACCESS-014-A01 | OpenAI, Anthropic und Amber Search konfiguriert | Adapter wechseln | Skill-Logik bleibt unverändert, je Zugang werden verfügbare Fähigkeiten geprüft. |
| ACCESS-015 | Anbieterdaten | ACCESS-015-A01 | Admin trägt alle Felder der Tabelle ein, einschließlich eigener API-Adresse und Modellkennung | Geheimnisreferenz über den Quellenlink anlegen und auswählen. Zugang versionieren, Seite neu laden und gespeicherte Werte prüfen | Freitextwerte und Status bleiben erhalten. Zugangsdaten sind ausschließlich referenziert. Im lokalen Profil bleiben fremde Endpunkte für Verbindungstests und Modellaufrufe gesperrt. |
| ACCESS-016 | Fähigkeitsprüfung | ACCESS-016-A01 | Skill braucht Bilder, Zugang unterstützt nur Text | Checkbox in „Zuordnung je Skill“ und serverseitige Zuordnung prüfen | Der Bildbedarf ist erkennbar, die Checkbox ist deaktiviert und die API lehnt die ungeeignete Zuordnung ab. Keine unzulässige Bildanfrage. |
| ACCESS-017 | Modellbindung | ACCESS-017-A01 | Zuordnung fehlt oder ist ungültig | KI-Skill starten, einen geprüften Zugang per Checkbox zuordnen und die Zuordnung wieder entfernen | Ohne gültige Zuordnung bleibt der Skill gesperrt. Admin erhält einen Hinweis. Die Auswahl wird sofort gespeichert, höchstens ein Zugang ist je Skill zugeordnet. Abwählen sperrt den Skill erneut. Kein Standard- oder Ersatzanbieter wird aufgerufen. |
| ↳ | Weitere Prüfung | ACCESS-017-A02 | Gültiger Anbieter fällt aus | Technische Wiederholungen ausschöpfen | Kein Wechsel zu anderem Modell oder Anbieter. |
| ACCESS-018 | Auftragsbindung | ACCESS-018-A01 | KI-Auftrag läuft | Admin wechselt Modell | Wechsel ist versioniert und protokolliert. Erst der nächste Auftrag nutzt die Änderung. |
| ACCESS-019 | Verbrauch | ACCESS-019-A01 | Aufträge mit und ohne Preisdaten | Auswertung je Anbieter, Modell und Skill öffnen | Verbrauch, Antwortzeiten und Fehlerquoten erscheinen. Fehlende Preise werden nicht als Nullkosten ausgegeben. |
| ACCESS-020 | Layout | ACCESS-020-A01 | Admin und Fachanwender auf angemeldeten Seiten | Kopfleiste, Profil, Menübreite und Gruppen getrennt bedienen. Zwischen Seiten wechseln und die Menüpunkte mit der Tabelle „Menügruppen und Zuständigkeiten“ vergleichen | Kopfleiste mit Eingabe und Profil sowie Menü bleiben sichtbar. Profil und Abmeldung sind erreichbar. Gruppen lassen sich einzeln einklappen, Zustände bleiben beim Seitenwechsel erhalten. Nur Admins sehen die vier zusätzlichen Gruppen. Alle Konfigurationsseiten öffnen direkt. Auf „Testläufe“ entfällt die Administrationskarte. |
| ↳ | Weitere Prüfung | ACCESS-020-A02 | Zwei Agenten, einer davon ohne gültige Modellzuordnung | Agent wählen, Frage senden, Seite wechseln und Folgefrage stellen. Ohne Agent suchen, Treffer öffnen und zum Agenten zurückkehren | Das Feld „mein Prompt oder Suche“ bleibt sichtbar. Der gesperrte Agent ist nicht wählbar und nennt den Grund. Der gewählte Agent erhält die Eingabe. Der Zusammenhang bleibt erhalten. Ohne Agent öffnet ein Suchtreffer den passenden Katalogeintrag. |

### 7 · Leistung und Betrieb

| ID | Anforderung | Kriterium | Gegeben | Wenn | Dann |
| --- | --- | --- | --- | --- | --- |
| NFR-001 | Kapazität | NFR-001-A01 | Gesamter Datenbestand aus Kapitel 7 | 20 aktive Benutzer und 10 parallele RF-Prozesse testen | 100 Testfallausführungen pro Tag sind unter dokumentierter Last möglich. |
| NFR-002 | Antwortzeiten | NFR-002-A01 | Definierte Last | Jede Funktion separat messen | Mindestens 95 % je Funktion halten die jeweilige Obergrenze ein. Fremdzeiten sind separat ausgewiesen. |
| ↳ | Weitere Prüfung | NFR-002-A02 | 10 aktive sichtbare Browser mit je einer Live-Verbindung | Live-Ansicht jeder Ausführung öffnen und Zeitmarken vom sichtbaren Zielbild bis zur Anzeige messen | Alle zehn Ansichten zeigen den tatsächlichen Browser mit Aktionen und Tabwechseln. Bildverzug, CPU, RAM, Netzlast und ausgelassene Bilder werden gemessen und berichtet. Ein Grenzwert besteht nicht. |
| NFR-003 | Verfügbarkeit | NFR-003-A01 | Monatsmessung und vereinbarte Wartungsfenster | Verfügbare Minuten auswerten | Anteil außerhalb der Wartung beträgt mindestens 99,5 %. |
| ↳ | Weitere Prüfung | NFR-003-A02 | Hostausfall in isolierter Übung | Ersatzhost übernehmen und Ausfallbudget prüfen | Wiederanlauf und Monatsziel getrennt bewertet. Risiko und Verantwortlicher sind dokumentiert. |
| NFR-004 | Dienstausfall | NFR-004-A01 | KI bzw. Oberfläche ausfallen lassen | Regulären Test bzw. CI-Lauf starten | KI-Ausfall verhindert keine regulären Tests. CI bleibt unabhängig. |
| NFR-005 | Ergebnispuffer | NFR-005-A01 | Zentrale Datenbank offline | Container nach Lauf entfernen, Datenbank wiederherstellen | Ergebnis wird vollständig und genau einmal importiert. |
| ↳ | Weitere Prüfung | NFR-005-A02 | Datenbank fällt während eines Laufs aus | Web, MCP und eigenständige CI starten | Aktive Ausführung läuft weiter, Web wartet, MCP wird abgelehnt, CI kann starten. |
| ↳ | Weitere Prüfung | NFR-005-A03 | Webauftrag wartet und MCP-Auftrag wurde abgelehnt | Datenbank kehrt zurück | Webauftrag nur nach erneuter erfolgreicher Prüfung einmal starten. Kein automatischer MCP-Start. |
| ↳ | Weitere Prüfung | NFR-005-A04 | Import abgeschlossen, Bestätigung verloren | Dasselbe Ergebnis unter derselben Ausführungs-ID erneut senden | Erneute Bestätigung, genau ein Ergebnis und keine doppelten Folgewirkungen. Beide Übertragungsversuche sind in der Diagnose sichtbar, RF-Retries unverändert. |
| ↳ | Weitere Prüfung | NFR-005-A05 | Bereits bestätigtes Ergebnis | Bei gleicher Ausführungs-ID Inhalt oder Zuordnung ändern und erneut senden | Konflikt ohne Überschreiben des Originals, ohne Erfolgsbestätigung und ohne neue fachliche Auswertung. |
| ↳ | Weitere Prüfung | NFR-005-A06 | Die Kombination aus Lauf, Suite und Variante ist registriert | Ergebnis mit zweiter Ausführungs-ID für dieselbe Kombination senden | Konflikt ohne zweite Ausführung oder zweites Ergebnis. |
| ↳ | Weitere Prüfung | NFR-005-A07 | Unvollständige Übernahme nach Unterbrechung | Zwei identische Übertragungen gleichzeitig fortsetzen | Genau eine vollständige Speicherung und eine fachliche Verarbeitung. Kein vorzeitiges Löschen des Puffers. |
| ↳ | Weitere Prüfung | NFR-005-A08 | DB offline, gültiger und fehlender Planstand | Webauftrag doppelt annehmen, Frist überschreiten und wiederherstellen | Ein persistierter Satz IDs, Verpasst ohne RF und meldbare Auswahl. Ohne Plan keine positive Quittung. Rechteentzug verhindert verspäteten Start. |
| NFR-006 | Runner-Ausfall | NFR-006-A01 | Zwei unabhängige Runner | Einen Runner abschalten | Betroffene Ausführung technisch abgebrochen und gemeldet. Andere läuft weiter. |
| NFR-007 | Installation | NFR-007-A01 | Lokale Infrastruktur | Mit dokumentierten Dateien und Compose installieren | Plattform läuft lokal, Admin-Konfiguration ist möglich. Keine weiteren Cloud-Plattformdienste erforderlich. |
| NFR-008 | Skalierung | NFR-008-A01 | Installation läuft | Runner ergänzen | Zusätzliche Kapazität ohne Neuinstallation verfügbar. |
| NFR-009 | Gesundheit | NFR-009-A01 | Zentraler Dienst fällt aus | Healthcheck und automatischen Neustart beobachten | Ausfall und Neustart sind zentral auffindbar. Kein Test startet dadurch erneut. |
| NFR-010 | Sicherungen | NFR-010-A01 | Alle Bestände vorhanden | Sicherungsplan ausführen | Jede Quelle hat den vorgesehenen Nachweis, inklusive Repository und Geheimnisverwaltung. |
| NFR-011 | Sicherungsprüfung | NFR-011-A01 | Tägliche Sicherungen über 30 Tage | Prüfplan und Frist anwenden | Tägliches Prüfergebnis liegt vor. Abgelaufene Sicherungen werden entfernt. |
| NFR-012 | Wiederherstellung | NFR-012-A01 | Vierteljährlicher Ausfalltest | Plattform aus Sicherung herstellen | RPO höchstens 1 Stunde für Verwaltungsdaten und RTO höchstens 24 Stunden. Keine abgelaufenen Inhalte oder erneuten Teststarts. |
| ↳ | Weitere Prüfung | NFR-012-A02 | 30-Tage-Monat ohne Wartung, einmalig 24 Stunden Ausfall | Beide Betriebsziele prüfen | RTO eingehalten, 99,5 % Verfügbarkeit verfehlt. Beide Ergebnisse getrennt anzeigen. |
| ↳ | Weitere Prüfung | NFR-012-A03 | DB älter als Git oder Commit fehlt | Restore mit möglichem Widerruf prüfen | Git-RPO höchstens eine Stunde. Unklare Bindungen bleiben gesperrt. Kein Aktivieren von HEAD. |
| NFR-013 | Update | NFR-013-A01 | Tests laufen vor geplantem Update | Update durchführen | Kontrolliertes Testende, Sicherung und protokollierte automatische Migration sind belegt. |
| NFR-014 | Rückkehr | NFR-014-A01 | Migration schlägt fehl | Vorige Anwendung und passenden Datenbankstand herstellen | Plattform ist funktionsfähig, alle Testdefinitionen sind erhalten. |

[rf]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html
[selection]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#selecting-test-cases
[variables]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#variables
[keywords]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#creating-user-keywords
[inputs]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#setting-variables
[timeouts]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#timeouts
[stop]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#stopping-test-execution-gracefully
[teardown]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#test-setup-and-teardown
[dry]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#dry-run
[resource]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#resource-and-variable-files
[output]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#result-files
[rebot]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#post-processing-outputs
[listener]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#listener-interface
[cli]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#starting-test-execution
[secret]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#secret-type
[try]: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#try-except-syntax
[wait]: https://robotframework.org/robotframework/latest/libraries/BuiltIn.html#Wait%20Until%20Keyword%20Succeeds
[browser]: https://docs.robotframework.org/docs/different_libraries/browser
[requests]: https://docs.robotframework.org/docs/different_libraries/requests
