*** Settings ***
Library    RequestsLibrary

*** Keywords ***
Kundenreferenz prüfen
    [Arguments]    ${step}
    ${response}=    GET    http://qs-b:8000/orders/8123    expected_status=200
    Should Be Equal    ${response.json()}[customer]    K-8123
