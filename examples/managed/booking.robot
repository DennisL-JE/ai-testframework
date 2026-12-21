*** Settings ***
Library    RequestsLibrary
Test Timeout    12 seconds

*** Test Cases ***
Simulierten Auftrag buchen
    [Documentation]    Eine Bestellreferenz höchstens einmal in den lokalen Simulator buchen.
    [Tags]    id:demo-create    app:SAP    app:Salesforce
    Auftrag anlegen    S01
    Buchung bestätigen    S02

*** Keywords ***
Auftrag anlegen
    [Arguments]    ${step}
    [Timeout]    6 seconds
    ${before}=    GET    ${TARGET}/simulation/receipts/${REFERENCE}    expected_status=200    timeout=2
    ${state}=    Set Variable    ${before.json()}[effect]
    IF    $state == 'confirmed'
        Fail    Bereits bestätigt. Keine weitere Buchung.
    END
    IF    $RESTART == 'yes'
        Should Be Equal    ${state}    absent    Wirkung unklar oder abgelehnt. Schreiben gesperrt.
    ELSE
        Should Be Equal    ${state}    unregistered    Bestellreferenz bereits vergeben.
    END
    ${body}=    Create Dictionary    business_key=${REFERENCE}    execution=${EXECUTION_ID}    scenario=${MODE}
    ${result}=    POST    ${TARGET}/simulation/orders    json=${body}    expected_status=201    timeout=2
    Should Be Equal    ${result.json()}[reference]    ${REFERENCE}

Buchung bestätigen
    [Arguments]    ${step}
    [Timeout]    4 seconds
    ${after}=    GET    ${TARGET}/simulation/receipts/${REFERENCE}    expected_status=200    timeout=2
    Should Be Equal    ${after.json()}[effect]    confirmed
    IF    $MODE == 'fail-after'
        Fail    Simulierter Folgefehler nach erfolgreicher Buchung
    END
