*** Settings ***
Library    RequestsLibrary

*** Keywords ***
Kundenreferenz prüfen
    [Arguments]    ${step}    ${soll}=K-8123
    ${response}=    GET    http://qs-b:8000/orders/8123    expected_status=200
    Should Be Equal    ${response.json()}[customer]    ${soll}
