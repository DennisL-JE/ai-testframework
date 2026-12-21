*** Settings ***
Resource    ../basis.resource

*** Keywords ***
Bestand prüfen
    [Arguments]    ${step}    ${soll}=1000
    ${response}=    GET    ${TARGET}/orders/${NUMBER}    expected_status=200
    Should Be Equal    ${response.json()}[company]    ${soll}
    Should Be Equal    ${response.json()}[number]    ${NUMBER}
