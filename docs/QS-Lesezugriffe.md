# Lesezugriffe der Ursachenanalyse

Im Auslieferungsprofil läuft der Analysedienst ausschließlich mit den Simulatoren. Das separate Modul apps.worker.readers enthält die Zugriffe für die Vertragserprobung. Ein Betreiber kann sie beim Aufruf von `apps.worker.analysis.process(db, readers)` anstelle des Simulators übergeben. Der Demo-Einstieg übergibt keine externen Leser. Es gibt weder einen Umschalter in einem Test noch einen automatischen Wechsel zu externen Diensten.

## Verifizierte Schnittstellen und Grenzen

- Für SAP verwendet der Import die in der [SAP-Dokumentation zum Application Log](https://help.sap.com/docs/ABAP_PLATFORM_NEW/addb96cd90c945dfb3182865363bbc47/4e2106b735d44180e10000000a15822b.html) beschriebenen Felder aus BAL_S_LOG und BAL_S_MSG. Die JSON-Datei ist ein lokales Übergabeformat. Die Bereitstellung des Exports einschließlich des Abgleichs mit den tatsächlichen Objektkennungen und des SAP-Leserechts ist offen. Ein direkter SAP-Endpunkt wurde nicht vorausgesetzt.
- Für CPI verwendet der Leser die [OData-Einzelabfrage mit MessageGuid](https://help.sap.com/docs/cloud-integration/sap-cloud-integration/query-options) und übernimmt nur den geprüften [Verarbeitungsstatus](https://help.sap.com/docs/cloud-integration/sap-cloud-integration/message-status). Eine abweichende Nachrichtenkennung, unbekannte Antwort oder fehlende Berechtigung ergibt eine Beleglücke. Der Status allein belegt keinen fachlichen Erfolg.
- Für Salesforce liest der Adapter [sObject Describe](https://developer.salesforce.com/docs/platform/api-rest/guide/resources-sobject-describe.html) für genau das konfigurierte Objekt und prüft ein einzelnes Feld. Die Auswertung von nillable betrifft die Zulässigkeit eines Nullwerts. Fachliche Validierungsregeln können weitere Bedingungen enthalten.
- Für die beiden HTTPS-Dienste sind eigene kurzlebige Bearer-Zugänge mit Leserechten erforderlich. Keine Umleitung, kein Proxy aus Umgebungsvariablen, kein freies SQL, keine Schreibmethoden. Die Zielnamen stammen ausschließlich aus dem betreiberseitigen Profil. Das QS-Netz muss auf die beiden bestätigten Ziele beschränkt sein. Eine Antwort darf höchstens 2 MB umfassen. Der Adapter übernimmt keine Antworttexte, Meldungsvariablen oder ungeprüften Links in den Befund.

## Vorbereitung einer einzelnen Leseprobe

Die Probe ist erst nach Bestätigung der Hosts, Konten und Korrelationswerte sinnvoll. Sie ist getrennt von den Demo-Projekten zu betreiben. Die nachfolgenden Daten sind synthetisch. Die Domain invalid ist absichtlich nicht erreichbar.

1. Im zugriffsgeschützten QS-Verzeichnis eine profile.json nach folgendem Muster bereitstellen. Hostnamen, Version und Felder aus der tatsächlichen Installation übernehmen. Keine Passwörter, URL-Pfade oder Zugangsdaten in der Konfiguration.
2. Für eine berechtigte Ausführung die Datei AUSFÜHRUNGS-ID.json bereitstellen. Die Kennung im Dateinamen und die execution_id müssen dieselbe UUID sein. message_guid und external_id müssen aus einer vertrauenswürdigen Zuordnung zur betreffenden Anfrage stammen.
3. Für dieselbe Ausführung die Datei AUSFÜHRUNGS-ID.bal.json mit dem zugehörigen Anwendungsprotokoll bereitstellen. Der Import akzeptiert nur passende Header und höchstens 40 strukturierte Meldungen. Fehlertexte und Variablen sind ausgeschlossen.

```json
{
  "cpi_host": "cpi.example.invalid",
  "salesforce_host": "sf.example.invalid",
  "salesforce_version": "v60.0",
  "object_name": "Account",
  "field_name": "Name",
  "log_object": "SD",
  "log_subobject": "ORDER"
}
```

```json
{
  "execution_id": "10000000-0000-4000-8000-000000000001",
  "message_guid": "TEST-01",
  "external_id": "REF-1"
}
```

```json
{
  "OBJECT": "SD",
  "SUBOBJECT": "ORDER",
  "EXTNUMBER": "REF-1",
  "messages": [{"MSGTY": "E", "MSGID": "V1", "MSGNO": "012"}]
}
```

Die Betreiberseite stellt die beiden Dateien qs_cpi und qs_salesforce über ihren Geheimnisdienst getrennt und nur lesbar bereit. UID 1000 benötigt Leserechte. Nur für den dedizierten Prüfcontainer QS_DIR, QS_SECRETS, QS_NET, QS_IMAGE und EXECUTION_ID setzen. QS_IMAGE bezeichnet die geprüfte Image-ID. Die Netze der Demo erhalten keinen QS-Zugriff.

```sh
docker run --rm --read-only --network "$QS_NET" --user 1000:1000 \
  --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,src=$QS_DIR,dst=/run/qs,readonly" \
  --mount "type=bind,src=$QS_SECRETS,dst=/run/secrets,readonly" \
  "$QS_IMAGE" python -m tools.probe_sources "$EXECUTION_ID"
```

Der Befehl gibt nur Quellennamen und Erreichbarkeit der zugeordneten Informationen aus. Exit 0 bedeutet drei lesbare Quellen, Exit 1 mindestens eine Beleglücke und Exit 2 ungültige Startwerte. Keine Modellanfrage, keine Speicherung von Rohantworten. Der Betreiber muss Korrelationsdateien und Exporte nach der Probe entsprechend der zugrunde liegenden Belegfrist entfernen. Im Analyseprozess entfällt der Zugriff bei abgelaufener Rohdatenfrist sowie bei rein technischen Abbrüchen.

Die automatisierte Gegenprobe in tests/test_T27.py verwendet ausschließlich synthetische Dateien und einen lokalen HTTP-Testtransport. Ein echter SAP-Export, die Zuordnung zu tatsächlichen CPI-Nachrichten, die Metadaten des Zielmandanten, die Bereitstellung der Lesekonten und die QS-Abnahme stehen aus.
