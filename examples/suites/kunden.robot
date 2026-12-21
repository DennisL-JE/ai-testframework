*** Settings ***
Resource    ../resources/kunden.resource

*** Test Cases ***
Kunde prüfen
    [Documentation]    Die Kundenreferenz entspricht dem hinterlegten Auftrag.
    [Tags]    id:customer-01    app:Salesforce    regression    api    kunden
    Kundenreferenz prüfen    S01
