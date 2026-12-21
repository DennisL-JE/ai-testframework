*** Settings ***
Resource    ../resources/auftrag.resource

*** Test Cases ***
Zuordnung prüfen
    [Documentation]    Die Bestandsauskunft liefert den erwarteten Buchungskreis.
    [Tags]    id:stock-01    app:SAP    bestand
    Bestand prüfen    S01
