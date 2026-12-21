*** Settings ***
Resource    ../basis.resource

*** Keywords ***
Bestand prüfen
    [Arguments]    ${step}
    ${response}=    GET    ${TARGET}/orders/${NUMBER}    expected_status=200
    Should Be Equal    ${response.json()}[company]    1000
    Should Be Equal    ${response.json()}[number]    ${NUMBER}
