*** Settings ***
Library    Browser    timeout=2s    run_on_failure=NONE
Library    handoff.py
Suite Setup    Sitzung verbinden
Test Timeout    12 seconds

*** Test Cases ***
Auftragsnummer lesen
    [Documentation]    Auftragsnummer im aktiven Auftragsfenster lesen und für den Scope bereitstellen.
    [Tags]    id:order-read    app:SAP
    Nummer prüfen    S01

Kundenbezug prüfen
    [Documentation]    Die sichtbare Kundennummer entspricht der gewählten Variante.
    [Tags]    id:read-customer    app:SAP
    Kunde im Auftrag prüfen    S02

Buchungskreis abgleichen
    [Documentation]    Den Buchungskreis der geöffneten Auftragsansicht abgleichen.
    [Tags]    id:read-company    app:SAP
    Kreis im Auftrag prüfen    S03

*** Keywords ***
Sitzung verbinden
    Warte Auf Anmeldung
    Connect To Browser    http://127.0.0.1:9222    use_cdp=True
    Switch Page    CURRENT

Nummer prüfen
    [Arguments]    ${step}
    [Timeout]    8 seconds
    Click    id=open
    ${value}=    Get Text    id=number
    Should Be Equal    ${value}    ${NUMBER}
    Auftragsnummer Melden    ${value}

Kunde im Auftrag prüfen
    [Arguments]    ${step}
    [Timeout]    4 seconds
    ${value}=    Get Text    id=customer
    Should Be Equal    ${value}    ${CUSTOMER}

Kreis im Auftrag prüfen
    [Arguments]    ${step}
    [Timeout]    4 seconds
    ${value}=    Get Text    id=company
    Should Be Equal    ${value}    ${COMPANY}
