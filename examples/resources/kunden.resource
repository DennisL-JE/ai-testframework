*** Settings ***
Library    RequestsLibrary

*** Variables ***
${TARGET}    http://qs-b:8000
${NUMBER}    8123

*** Keywords ***
Kundenreferenz prüfen
    [Arguments]    ${step}    ${soll}=K-8123
    ${response}=    GET    ${TARGET}/orders/${NUMBER}    expected_status=200
    Should Be Equal    ${response.json()}[customer]    ${soll}
