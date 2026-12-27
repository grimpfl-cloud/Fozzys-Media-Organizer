# Handbuch · 3.2 Beta 4

[Windows und CachyOS installieren](INSTALL.md)

## Installation und Wechsel von Version 3.0

Das Windows-Paket auf dem PC vollständig entpacken, etwa unter `C:\Programme-Portable\Fozzys-3.1`. Für das Programm und seine lokalen Daten einen beschreibbaren Ordner wählen. Die Fotos können auf dem NAS bleiben. Die [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) muss vorhanden sein. Das Programm benötigt keine separate Python-Installation.

Version 3.0 schließen. Für einen unabhängigen Probelauf das neue Programm ohne alte Daten starten. Für die spätere Übernahme zuerst alle Versionen schließen, den bisherigen Ordner `Daten` sichern und als Ganzes in einen frisch entpackten Programmordner kopieren. Der Quarantäneverlauf verweist auf reale Dateien. Die alte und neue Datenbank anschließend nicht abwechselnd für dieselbe Quarantäne verwenden. Im Testbetrieb einen eigenen Quarantäneordner wählen.

![Startseite](home.png)

## 1. Einen überschaubaren Test anlegen

Lege zwei Ordner mit Testkopien an. Kopiere eine Aufnahme unter anderem Namen aus dem Quellordner in den Zielordner. Lege ein weiteres Foto nur im Quellordner ab. Speichere in beiden Ordnern außerdem je eine unterschiedliche Aufnahme unter demselben Namen. Beende für den Test parallele Schreibvorgänge am Testordner.

Unter **Ordner wählen** kannst du lokale Ordner, verbundene Laufwerke oder einen UNC-Pfad wie `\\DiskStation\photo\Test` verwenden. Unterordner werden einbezogen. Der Zugriff läuft über dein Windows-Konto. Falls die Freigabe nicht erreichbar ist, öffne sie zuerst im Explorer.

## 2. Duplikate vergleichen

**Scan starten** durchsucht den Ordner. **Ohne Cache prüfen** erzwingt eine erneute Berechnung statt der bisherigen Ergebnisse für Pfad, Größe und Änderungszeit. Die Statuszeile zeigt die aktuelle Phase. Die Statistik lässt sich später wieder öffnen.

![Vergleich](compare.png)

- **Identisch** gruppiert Dateien nach Größe und Inhaltsprüfsumme. Beim Löschen vergleicht die App die Daten erneut. Vor- und Zurückblättern wechselt die Gruppe.
- **Ähnlich** zeigt optische Vorschläge. Eine ähnliche Aufnahme kann ein Einzelstück sein. Nutze bei Unsicherheit die Quarantäne.
- Der Papierkorb über Bild oder Videovorschau verschiebt die Datei in Quarantäne. Der runde Pfeil stellt sie wieder her. Bei Videos lässt sich das Vorschaubild wechseln.
- **Speicher** zeigt Ordner, Dateien und Duplikatgruppen. Klicke auf einen Spaltenkopf für die Sortierung. Ein grüner Dateiname öffnet den Vergleich. Die Größenangabe ist eine Schätzung, RAID und Snapshots können den real frei werdenden Platz ändern.
- **Sammelaktion öffnen** bestimmt, welche Kopie erhalten bleibt. Prüfe Beispiele und CSV. Die Auswahl gilt für sämtliche Gruppen des Scans. Direktes Löschen erfolgt ohne weiteren Dialog.

## 3. Quarantäne verwalten

Über **Quarantäneordner** einen zentralen Zielordner außerhalb der Quelle wählen oder die Ablage je Quellordner beibehalten. Die zentrale Ablage übernimmt Laufwerk bzw. Server, Freigabe und Unterordner. Bei einem Konflikt entstehen nummerierte Ausweichordner. Die Originaldatei behält Namen und Endung.

Unter **Quarantäne** die Vorschau öffnen und einzelne Dateien oder eine Sammelaktion zurückholen. Ein belegter Ursprungspfad wird nicht überschrieben. **Quarantäne löschen** betrifft nach Bestätigung alle im Verlauf erfassten gesicherten Dateien, auch aus früheren Quarantäneordnern. Eine manuell aussortierte Aufnahme kann die einzige Kopie sein. Der Ordner wird nicht pauschal geleert.

## 4. Quelle und Archiv abgleichen

In der Schnellauswahl und unter „Eigene Auswahl“ kannst du vor der Vorschau „Nur Fotos“, „Nur Videos“ oder „Fotos & Videos“ wählen. Nach einem Wechsel musst du die Vorschau neu erstellen.

**Nach Jahr sortieren → Eigene Auswahl** öffnen. Quellordner und Zielordner angeben. Unter **Jahr** ist **Dateidatum** vorausgewählt. Für die Priorisierung der Aufnahme wähle **Automatisch · Aufnahme bevorzugen**. Für unabhängige Videos **Nur Videos** wählen. **Ein Exemplar pro Inhalt · Ziel abgleichen** findet umbenannte Kopien auch in anderen Unterordnern des Zielordners. Der Abgleich kann auf dem NAS länger dauern.

![Englische Vorschau mit den beiden verlinkten Dateien](preview.png)

| Auswahl | Wirkung |
|---|---|
| Verschieben | Verschiebt geplante Dateien. Mit Zielabgleich bleiben vorhandene Kopien im Quellordner. |
| Fehlende verschieben & Duplikate im Quellordner löschen | Verschiebt fehlende Dateien und entfernt überzählige Kopien erst nach erfolgreichem Vergleich mit dem Zielordner. |
| Nur bereits im Zielordner vorhandene Kopien aus dem Quellordner löschen | Behält im Quellordner alles, wofür im Zielordner kein identisches Gegenstück vorhanden ist. |

Unterstrichene Pfade öffnen Quelle und vorhandenes Ziel im Windows-Standardprogramm. Ein geplanter Pfad ohne Datei ist reiner Text. **Quelle löschen** führt die Einzelaktion sofort aus, unabhängig vom Auswahlhäkchen. Bei einem Namenskonflikt mit anderem Inhalt bleibt die Quelle erhalten. Ein erfolgreich verschobenes Exemplar muss im Ziel liegen, bevor davon abhängige zusätzliche Kopien entfernt werden können.

**Jahresordner vor die Originalstruktur setzen** macht aus `Quellordner\Urlaub\Bild.jpg` beispielsweise `Zielordner\2022\Urlaub\Bild.jpg`. Die Vorschau nennt die Datumsquelle. Im Automatikmodus haben Aufnahmeinformationen Vorrang. Je nach Format folgen Dateiname, weitere Zeitangaben und Dateidatum. Bei unklarer Zuordnung die Vorschau prüfen. Bei **Dateidatum** können frühere Kopieraktionen das Jahr beeinflussen.

Beim Verschieben werden keine Medien neu kodiert. Bei Laufwerkswechsel werden die Bytes geprüft und Erstellungs- und Änderungszeit unter Windows übernommen. Rechte, alternative Datenströme und externe Albumzuordnungen sind nicht Teil dieser Zusage. Bei einem Abbruch können beide Kopien vorhanden sein. Prüfe Hinweise und Protokoll vor einem erneuten Lauf.

## 5. Live Photos

Erkannte Paare und verdächtige Bewegungsteile bleiben ausgeblendet. Die App prüft unter anderem Apple-Metadaten, doppelte Endungen und gleichnamige Begleitbilder. Ein gleichnamiges unabhängiges Video kann dadurch ausgelassen werden. Wenn ein Export alle Kennzeichen entfernt und kein zugehöriges Foto erkennbar ist, kann der Clip als normales Video erscheinen. Kurze Dauer allein ist kein Ausschlussgrund.

## 6. Sprache und Aktualisierung

Oben rechts zwischen DE und EN wechseln. Technische Meldungen, einige Statusangaben und CSV-Berichte können auf Deutsch bleiben.



Wähle unter **Updates** den Kanal **Stabil** oder **Stabil + Beta** und dann **Jetzt prüfen**. Die optionale Startprüfung installiert nichts. Ab Windows 3.2 Beta 3 installiert **Jetzt aktualisieren** ein ausgewähltes Update und startet die App neu. Beende vorher alle Aufträge. Unter `Daten/Updates/Backup-…/previous` liegen die gesicherten Programmdateien sowie Kopien der Datenbank und Einstellungen. Die App behält die Quarantäne am bisherigen Ort. Nach einem Startfehler versucht sie die vorherigen Programmdateien wiederherzustellen. Bei geänderten Laufzeitabhängigkeiten ist eine separate Einrichtung erforderlich. **Herunterladen** speichert nur das ZIP. Unter Linux installierst du das Flatpak weiterhin manuell.
