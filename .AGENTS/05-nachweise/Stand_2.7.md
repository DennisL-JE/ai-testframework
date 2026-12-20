# Planrevision 2.7 · Kapazität, Wartezeiten, MFA-Übergang, Metabase-Konten

Die 124 Anforderungs-IDs bleiben erhalten. Drei Kriterien kommen hinzu (199 insgesamt), drei weitere Pflichtwiederholungen in T32 (297).

| Thema | Änderung | Nachweis |
|---|---|---|
| Kapazität | Höchstens 100 Testfallausführungen pro Tag. Die parallelen Prozesse sinken von 20 auf 10 (Spitzenlast, auch 10 sichtbare Live-Browser im Lasttest). Bestandsgrößen unverändert. | NFR-001-A01 in T31 |
| Wartezeiten | Das Startfenster beginnt mit der Bereitschaft einer Ausführung. Wartezeit auf Vorgänger und serielle Vorgängervariante zählt nicht, die Wartezeit auf die Lauf-Reservierung zählt. Startfenster 15 Minuten, manuell 30 Minuten. Neue Laufdauergrenze von 2 Stunden. Reservierung: dynamische Schlüssel dürfen unter Teilbesitz warten, Probeläufe reservieren nicht. Neue Ableitung des Laufzustands. | EXEC-016-A04 in T11 |
| MFA | Übergabe vorrangig für Exploration und Proof of Concept. Frist 15 Minuten, einstellbar, nur Portalhinweis als Kanal. Anmeldewartezeit zählt weder zu Startfenster, Laufdauer noch RF-Timeouts. | EXEC-032-A11 in T11, RF-Nachweis in T04 |
| Metabase | Ein technisches lesendes Konto mit einmaliger Autorisierung für Bericht fragen. Persönliche Metabase-Konten folgen dem Portalstatus. Kontoverwaltung in T08. | REPORT-004-A03 in T08, Stabilität des Flusses in T18 |

Zusätzlich: Schreibjournal ohne Antwortinhalte, Bildverzug P95 ≤ 1 s in Kapitel 7, Verweise auf Kapitel 7.1 in den Kapiteln 1, 2, 4, 5, 6 und 7, zweite Anmeldung in Metabase akzeptiert (Erstzugang über Admin-Einmalpasswort, kein Mailversand) (Bericht fragen entfällt ohne stabilen Dienstkontofluss), Verfügbarkeitsrisiko liegt beim IT-Betrieb. Die Werte wurden vom Auftraggeber am 20.12.2026 bestätigt.
