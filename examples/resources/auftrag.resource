*** Settings ***
Library    Browser    timeout=2s    run_on_failure=NONE
Library    RequestsLibrary

*** Variables ***
${TARGET}    http://qs-a:8000
${SCENARIO}    normal
${NUMBER}    4711

*** Keywords ***
Auftrag lesen
    [Arguments]    ${step}
    ${chrome}=    Evaluate    next(pathlib.Path('/ms-playwright').glob('chromium-*/chrome-*/chrome')).as_posix()    modules=pathlib
    New Browser    chromium    executablePath=${chrome}
    New Context
    New Page    ${TARGET}/?scenario=${SCENARIO}
    ${value}=    Get Text    id=number
    Should Be Equal    ${value}    ${NUMBER}
    Set Test Variable    ${ACTUAL}    ${value}

Auftrag bestätigen
    [Arguments]    ${step}
    ${response}=    GET    ${TARGET}/orders/${ACTUAL}    expected_status=200
    Should Be Equal    ${response.json()}[number]    ${ACTUAL}

Bestand prüfen
    [Arguments]    ${step}
    ${response}=    GET    ${TARGET}/orders/${NUMBER}    expected_status=200
    Should Be Equal    ${response.json()}[company]    1000
