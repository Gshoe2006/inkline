# Problemen oplossen

## De rand van het ontwerp valt weg

Je printer haalt de rand van het papier niet. Kies hem bij **Bewerken → Instellingen… → Afdrukken → Printer**: het voorbeeld arceert de rand die hij niet haalt, en **Afdrukken → Papier** zegt welke **Marge** breed genoeg is. Kies die marge.

## De pagina komt te klein of te groot uit de printer

Druk **Beeld → Printertestpagina** af op 100% en meet de vierkanten met een liniaal. Kloppen ze niet, kies dan "Ware grootte" of 100% in het afdrukvenster, en zet "Aanpassen aan pagina" of "Schalen" uit. Controleer of **Afdrukken → Papier → Formaat** past bij het papier in de printer: US Letter of A4.

## Een vouwboekje komt in de verkeerde volgorde uit

Druk dubbelzijdig af, omslaan langs de korte kant, en houd de vellen in de volgorde waarin ze uit de printer komen. Achterkanten van memorykaarten slaan om langs de lange kant.

## Letters zien er op een andere computer anders uit

Woorddoolhoven en naampagina's gebruiken de lettertypes die op je computer staan, dus hun letters kunnen er per computer iets anders uitzien. De schrijflettertypes en het lettertype van Makkelijker leesbaar komen met Inkline mee, en PDF's bevatten de lettertypes die ze gebruiken, dus een PDF ziet er overal hetzelfde uit.

Verschijnt Japanse tekst als lege vakjes (□), dan is er geen Japans lettertype gevonden. Inkline komt met Noto Sans JP, maar sommige pakketten laten het weg: installeer een Japans lettertype zoals Noto Sans CJK JP (op Linux het pakket fonts-noto-cjk) en start Inkline opnieuw.

## Updates

Bij de eerste start vraagt Inkline of het naar updates moet zoeken. **Help → Zoeken naar updates…** zoekt meteen, en **Help → Automatisch naar updates zoeken** kiest wanneer: **Nooit**, **Als Inkline start**, of ook als Inkline dicht is. Is er een nieuwe versie, kies dan **Nu bijwerken**, **Wat is er nieuw**, **Later** of **Deze versie overslaan**.

- "Kon niet naar updates zoeken": controleer de internetverbinding en probeer het opnieuw.
- Een Flatpak, een Snap of een kopie die vanuit de broncode draait, wordt langs die weg bijgewerkt, niet door Inkline: het opent dan de pagina van de versie.
- **Help → Wat is er nieuw** toont wat er in deze versie is veranderd.

## Inkline is traag

Grote boekjes, posters en klassensets hebben tijd nodig om te tekenen: een bericht toont de voortgang, en **Annuleren** (of Esc) stopt het. **150 dpi** bij **Afdrukken → Papier → Resolutie** tekent sneller.

## De instellingen lijken vreemd

**Voorinstellingen → Opnieuw beginnen (standaard)** zet alle opties terug. **Bewerken → Instellingen…** toont waarmee nieuwe projecten beginnen.

## Puzzels uit oudere projecten

Projecten, sjablonen en instellingen die met Inkline 6.6 of ouder zijn opgeslagen, tonen precies dezelfde puzzels als altijd. Inkline 7.0 maakt kakuro's iets anders: na **Nieuw ontwerp** worden de kakuro's van een ouder project op de nieuwe manier gemaakt, met andere startcijfers. Alle andere puzzels worden gemaakt zoals voorheen.

## Kom je er niet uit?

**Help → Over Inkline** toont je versie. **Help → Een probleem melden…** opent een foutmelding op de GitHub-pagina van Inkline met je versie en systeem al ingevuld, en **Help → Een functie voorstellen…** opent er een voor een idee. Je hebt een GitHub-account nodig; **Gegevens kopiëren** geeft je de tekst om op een andere manier door te geven.

## Inkline verwijderen

Zoekt Inkline ook naar updates als het dicht is, zet dat dan eerst uit: **Help → Automatisch naar updates zoeken → Nooit**. Verwijder Inkline daarna zoals je het hebt geïnstalleerd:

- Windows: Instellingen → Apps → Inkline → Verwijderen, of `winget uninstall Gshoe2006.Inkline`. Een draagbare kopie: verwijder de map.
- Mac: sleep Inkline van Apps naar de prullenmand, of `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` of `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; voor de `.run` `sh ~/.local/share/inkline/uninstall.sh`. Een AppImage: verwijder het bestand.
- Android: houd het pictogram van Inkline ingedrukt en kies Verwijderen.

Je projecten en opgeslagen pagina's blijven waar je ze hebt opgeslagen. De instellingen, voorinstellingen en klassenlijsten van Inkline blijven ook, dus een nieuwe installatie gaat verder waar je was: om ze te verwijderen, verwijder je de map `%APPDATA%\Inkline` op Windows, of `~/.config/inkline` op een Mac of Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). Een Snap en Android verwijderen ze met de app.

Zie ook: [Afdrukken](printing.md), [Projecten en voorinstellingen](projects-and-presets.md).
