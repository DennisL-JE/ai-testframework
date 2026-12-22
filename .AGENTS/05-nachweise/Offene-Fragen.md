# Gebündelte externe Nachweise

Stand 22.12.2026 nach M08. Die lokale Demo arbeitet ausschließlich mit synthetischen Daten. Antworten und Zugangsdaten getrennt behandeln. Keine Geheimnisse ins Repository oder in den Chat schreiben.

| Zeitpunkt | Benötigte Entscheidung oder Zugang | Auswirkung |
| --- | --- | --- |
| T04 | Welche QS-URLs, erlaubten Identitätsdienste und Testkonten mit Authenticator-App stehen für SAP Fiori und Salesforce bereit? Welche positive Anzeige bestätigt jeweils das richtige Konto? | Der reale MFA-Spike und die Entscheidung über native Dialoge bleiben offen. Die lokale Freigabe gilt allein für den Simulator. |
| T04 / Betrieb | Auf welchem Linux-Host im Firmennetz kann die Container-Isolation zusätzlich geprüft werden? | Docker Desktop arm64 belegt die Entwicklungsumgebung. |
| T08 / T18 | Wer übernimmt die getrennte Administrator- und Dienstkonto-Einrichtung für Metabase im Zielbetrieb? | Lokale Konten bleiben auf den Simulatorbetrieb beschränkt. |
| T21 bis T28 | Welche freigegebenen Vertragsstände, Lesekonten und Zugangswege gibt es für SAP-Protokolle, CPI, Salesforce-Metadaten, Confluence, Jira und OpenAI oder Amber Search? | Echte Integrationsnachweise bleiben offen. Keine kostenpflichtigen Anfragen. |

Schreibende QS- und Jira-Aktionen bedürfen jeweils einer gesonderten Freigabe. Diese Liste fordert keine pauschale Autorisierung an.

## Metabase-Befunde aus T08

- Die fixierte Ausgabe bestätigte die Änderung der Rechte für die eingebaute Administratorgruppe per HTTP 200, lieferte beim erneuten Lesen aber weiter query-builder-and-native. Alle persönlichen Nutzer einschließlich Portaladmins sowie der Berichtsdienst sind gewöhnliche Metabase-Nutzer mit Query Builder und ohne natives SQL. Der einzige Metabase-Administrator im lokalen Aufbau ist der Kontodienst. Wie soll die unveränderliche Systemgruppe für den Zielbetrieb bewertet werden? Eine Ausnahme darf nur für das isolierte Verwaltungskonto gelten. Das Datenbankkonto kann ausschließlich die freigegebene Sicht lesen.
- Nach dem Setzen des persönlichen Passworts war der Bericht ohne Passwortwechsel abrufbar. Einmalige Anzeige im Portal ist umsetzbar, erzwungener Wechsel vor der ersten Nutzung über die getestete Metabase-Schnittstelle nicht belegt. Bis zur Klärung ist das Ändern bei erster Anmeldung eine organisatorische Vorgabe. Keine Freigabe für den Produktivbetrieb.

## Zuordnung der drei Lesequellen

- Welche SAP-Logobjekte und Unterobjekte gehören zum Testprozess? Ist ein Export der BAL-Meldungen mit externer Referenz verfügbar, und wer stellt ihn auftragsbezogen bereit? Ohne diese Zuordnung kann der Dateiimport keine echten SAP-Meldungen bestätigen.
- Welcher lesende CPI-Zugang liefert die MessageGuid für eine konkrete Ausführung? Welche Tenant-Adresse und welche Zuordnung zwischen Geschäftsschlüssel und MessageGuid gelten?
- Welche Salesforce-Instanz, API-Version, Objekt- und Feldnamen sind freigegeben? Welche Leserechte und Tokenbereitstellung gelten für das technische Konto?

Das lokale Prüfprofil enthält nur synthetische Beispielnamen. Zugangsdaten gehören in den freigegebenen Geheimnisspeicher.

## Reihenfolge für die Abnahme

1. Die drei Quellen der Analyse sind Voraussetzung für die fachliche MVP-Abnahme. Die [Anleitung](../../docs/QS-Lesezugriffe.md) beschreibt eine Probe mit echten, vom Betreiber bereitgestellten Korrelationswerten. Für SAP ist der strukturierte Export vorbereitet. Ein produktiver Direktzugriff und die Zuordnung der Meldungen sind offen.
2. Für den Anmeldetest je Anwendung Startadresse, sichere Erkennung der erfolgreichen Anmeldung, Zielseiten, zugelassene Testdaten und Konten abgleichen. Die Aufnahme und die RF-Bausteine verwenden bislang die freigegebenen Elemente des lokalen Auftragsbeispiels. Welche Felder und fachlichen Sollwerte gelten im tatsächlichen Prozess?
3. Für die [separate Leseprobe](../../qs/README.md) werden die tatsächlich eingesetzten Confluence- und Jira-Ausgaben, bei Atlassian Cloud die Cloud-ID, eine konkrete lesbare Seite, das Jira-Projekt mit einem offenen Beispiel und die freigegebenen Modellkennungen benötigt. Die Modellliste allein bestätigt keine Fähigkeit zur Text- oder Bildverarbeitung. Echte Aufrufe kostenpflichtiger Modelle sind ausgenommen.
4. Vor einer Betriebsentscheidung die Rechte der Metabase-Systemgruppe und den Passwortwechsel klären. Alle acht menschlichen Sichtprüfungen, die Plattformprüfung auf dem Zielhost und die organisatorische Freigabe stehen aus. Die [lokale Bilanz](MVP-Abschluss.md) bleibt getrennt.
