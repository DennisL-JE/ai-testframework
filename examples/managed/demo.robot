*** Settings ***
Library    Browser    timeout=2s    run_on_failure=NONE
Library    RequestsLibrary
Library    handoff.py
Suite Setup    Sitzung verbinden
Test Timeout    12 seconds

*** Variables ***
${NUMBER}    4711
${CUSTOMER}    K-4711

*** Test Cases ***
Auftrag prüfen
    [Documentation]    Nummer im Browser und in der Auftragsauskunft vergleichen.
    [Tags]    id:order-web    app:SAP    app:Salesforce    owner:team
    Nummer prüfen    S01
    Auskunft prüfen    S02

*** Keywords ***
Sitzung verbinden
    Warte Auf Anmeldung
    Connect To Browser    http://127.0.0.1:9222    use_cdp=True
    Switch Page    CURRENT

Nummer prüfen
    [Arguments]    ${step}
    Sleep    3s
    Click    id=open
    Sleep    3s
    ${value}=    Get Text    id=number
    Should Be Equal    ${value}    ${NUMBER}
    Auftragsnummer Melden    ${value}
    Set Test Variable    ${ACTUAL}    ${value}

Auskunft prüfen
    [Arguments]    ${step}
    ${response}=    GET    http://127.0.0.1:8090/orders/${ACTUAL}    expected_status=200
    Should Be Equal    ${response.json()}[number]    ${ACTUAL}
    ${customer}=    GET    http://127.0.0.1:8090/salesforce/customers/${CUSTOMER}    expected_status=200
    Should Be Equal    ${customer.json()}[id]    ${response.json()}[customer]
    Kundenreferenz Melden    ${customer.json()}[id]
