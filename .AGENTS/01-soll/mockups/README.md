# Mockups der Weboberfläche

Dieser Ordner enthält die Entwürfe der Weboberfläche. Sie gehören zu den Anforderungen. Verbindlich sind Aufbau, Anordnung und Bedienelemente. Farben, Schriften, Symbole und Abstände sind nicht vorgegeben und folgen der gewählten Komponentenbibliothek.

Die Zeichnungen sind Handskizzen im Rasterblatt. Das Blatt zeigt das Raster, keine Bildschirmgröße. Zu jedem Mockup beschreibt der Text in den Anforderungen oder in dieser Übersicht, was die Zeichnung festlegt, damit die Umsetzung nicht vom Lesen der PDF-Datei abhängt.

## Übersicht

| Datei | Gegenstand | Beschreibung und Kriterien |
|---|---|---|
| [Mockup-Layout.pdf](Mockup-Layout.pdf) | Grundlayout aller Seiten | [Layout der Weboberfläche (ACCESS-020)](../Anforderungen.md#layout-der-weboberfläche-access-020) |
| [Ansichten der Verwaltung](verwaltung/README.md) | Umgesetzte Menüs, Quellen, Parameter und Modellzugänge | [Menügruppen und Zuständigkeiten](../Anforderungen.md#menügruppen-und-zuständigkeiten) und [Modellzugänge](../Anforderungen.md#anbieter-und-modelle) |

## Ordnerstruktur

| Ordner | Inhalt |
|---|---|
| `./` | Mockups für das Grundlayout und übergreifende Bedienelemente |
| [verwaltung/](verwaltung/) | Mockups der Verwaltungsoberfläche, zum Beispiel Benutzer, Applikationen, Umgebungen, Parameter, Modelle, Skills und Runner |

## Regeln für neue Mockups
1. Dateiname `Mockup-<Thema>.pdf` oder `.png`, ohne Leerzeichen. Bei mehreren Seiten ein Mockup je Datei.
2. Jede Datei erhält eine Zeile in der Übersicht mit Verweis auf die Anforderung oder das Kriterium, das sie beschreibt.
3. Jedes Mockup bekommt eine kurze Textbeschreibung der festgelegten Elemente (Bereiche, Schaltflächen, Zustände), damit die Umsetzung eindeutig bleibt. Unklare Stellen der Skizze als Annahme kennzeichnen und mit dem Auftraggeber klären.
4. Mockups für die Verwaltungsoberfläche gehören in `verwaltung/`. Sie zeigen mindestens die Liste, das Bearbeiten und die Zustände leer, Fehler, beschäftigt und fehlende Berechtigung.
5. Ein Mockup ändert keine fachliche Regel. Bei Widerspruch gelten die Anforderungen. Der Widerspruch wird gemeldet.
