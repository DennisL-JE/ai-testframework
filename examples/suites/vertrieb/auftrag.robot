*** Settings ***
Resource    ../../resources/auftrag.resource

*** Test Cases ***
Auftrag prüfen
    [Documentation]    Angezeigten Auftrag über REST bestätigen.
    [Tags]    id:order-01    owner:team    app:SAP    regression    ui
    Auftrag lesen    S01
    Auftrag bestätigen    S02

Buchungskreis prüfen
    [Documentation]    Der Auftrag gehört zu Buchungskreis 1000.
    [Tags]    id:company-01    owner:sap    app:SAP    regression    api
    Bestand prüfen    S03
