# Hilfe bei Problemen

## Der Rand des Designs ist abgeschnitten

Dein Drucker erreicht den Papierrand nicht. Wähle ihn unter **Bearbeiten → Einstellungen… → Drucken → Drucker**: Die Vorschau schraffiert den Rand, den er nicht erreicht, und **Drucken → Papier** nennt den **Rand**, der breit genug ist. Wähle diesen Rand.

## Die Seite kommt zu klein oder zu groß heraus

Drucke **Ansicht → Drucker-Testseite** mit 100 % und miss ihre Quadrate mit einem Lineal nach. Stimmt die Größe nicht, wähle „Originalgröße“ oder 100 % im Druckdialog und schalte „Anpassen“ oder „Skalieren“ aus. Prüfe, ob **Drucken → Papier → Format** zum Papier im Drucker passt: US-Letter oder A4.

## Ein Falzheft kommt in falscher Reihenfolge heraus

Drucke beidseitig, an der kurzen Kante gewendet, und lass die Blätter in der Reihenfolge, in der sie herauskommen. Rückseiten von Memo-Karten werden an der langen Kante gewendet.

## Die Buchstaben sehen auf einem anderen Computer anders aus

Wortlabyrinthe und Namensseiten nehmen die Schriften, die auf deinem Computer installiert sind, deshalb können ihre Buchstaben von Computer zu Computer etwas anders aussehen. Die Schreibschriften und die Schrift für Leichter lesbar kommen mit Inkline, und PDFs enthalten die Schriften, die sie nutzen, deshalb sieht ein PDF überall gleich aus.

Japanischer, chinesischer oder koreanischer Text erscheint als leere Kästchen (□), wenn keine passende Schrift gefunden wird. Inkline bringt Noto Sans JP, SC und KR mit, aber manche Pakete lassen sie weg: Installiere Noto Sans CJK (unter Linux das Paket fonts-noto-cjk) und starte Inkline neu.

## Updates

Beim ersten Start fragt Inkline, ob es nach Updates suchen soll. **Hilfe → Nach Updates suchen…** sucht sofort, und **Hilfe → Automatisch nach Updates suchen** wählt, wann: **Nie**, **Beim Start von Inkline** oder auch, wenn Inkline geschlossen ist. Gibt es eine neue Version, wähle **Jetzt aktualisieren**, **Was ist neu**, **Später** oder **Diese Version überspringen**.

- „Die Suche nach Updates ist fehlgeschlagen“: Prüfe die Internetverbindung und versuche es noch einmal.
- Ein Flatpak, ein Snap oder eine Kopie aus dem Quellcode wird über diese aktualisiert, nicht von Inkline: Es öffnet stattdessen die Release-Seite.
- **Hilfe → Was ist neu** zeigt, was sich in dieser Version geändert hat.

## Inkline ist langsam

Große Hefte, Poster und Klassensätze brauchen Zeit zum Zeichnen: Eine Meldung zeigt den Fortschritt, und **Abbrechen** (oder Esc) hält an. **150 dpi** unter **Drucken → Papier → Auflösung** zeichnet schneller.

## Die Einstellungen wirken seltsam

**Vorlagen → Neu beginnen (Standard)** stellt alle Optionen zurück. **Bearbeiten → Einstellungen…** zeigt, womit neue Projekte beginnen.

## Rätsel aus älteren Projekten

Projekte, Schablonen und Einstellungen, die mit Inkline 6.6 oder älter gespeichert wurden, zeigen genau die Rätsel, die sie immer gezeigt haben. Inkline 7.0 erstellt Kakuros etwas anders, deshalb entstehen nach **Neues Design** die Kakuros eines älteren Projekts auf die neue Art, mit anderen Startzahlen. Alle anderen Rätsel entstehen wie bisher.

## Kommst du nicht weiter?

**Hilfe → Über Inkline** zeigt deine Version. **Hilfe → Problem melden…** öffnet einen Fehlerbericht auf der GitHub-Seite von Inkline, in dem deine Version und dein System schon stehen, und **Hilfe → Funktion vorschlagen…** öffnet einen für eine Idee. Dafür brauchst du ein GitHub-Konto; **Angaben kopieren** gibt dir den Text, um ihn auf anderem Weg weiterzugeben.

## Inkline deinstallieren

Sucht Inkline auch nach Updates, wenn es geschlossen ist, schalte das zuerst aus: **Hilfe → Automatisch nach Updates suchen → Nie**. Entferne Inkline dann so, wie du es installiert hast:

- Windows: Einstellungen → Apps → Inkline → Deinstallieren oder `winget uninstall Gshoe2006.Inkline`. Eine portable Kopie: Lösche ihren Ordner.
- Mac: Ziehe Inkline aus „Programme“ in den Papierkorb oder `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` oder `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; beim `.run` `sh ~/.local/share/inkline/uninstall.sh`. Ein AppImage: Lösche die Datei.
- Android: Halte das Symbol von Inkline gedrückt und wähle Deinstallieren.

Deine Projekte und gespeicherten Seiten bleiben, wo du sie gespeichert hast. Die Einstellungen, Vorlagen und Klassenlisten von Inkline bleiben ebenfalls, damit eine neue Installation dort weitermacht, wo du aufgehört hast: Um sie zu entfernen, lösche den Ordner `%APPDATA%\Inkline` unter Windows oder `~/.config/inkline` auf dem Mac und unter Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). Ein Snap und Android entfernen sie mit der App.

Siehe auch: [Drucken](printing.md), [Projekte und Vorlagen](projects-and-presets.md).
