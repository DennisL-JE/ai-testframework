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

*** Keywords ***
Sitzung verbinden
    Warte Auf Anmeldung
    Connect To Browser    http://127.0.0.1:9222    use_cdp=True
    Switch Page    CURRENT

Nummer prüfen
    [Arguments]    ${step}
    Click    id=open
    ${value}=    Get Text    id=number
    Should Be Equal    ${value}    ${NUMBER}
    Auftragsnummer Melden    ${value}
