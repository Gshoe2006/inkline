# Felsökning

## Motivets kant är avskuren

Din skrivare når inte ända ut till papperets kant. Välj den under **Redigera → Inställningar… → Utskrift → Skrivare**: förhandsvisningen streckar kanten den inte når, och **Skriv ut → Papper** säger vilken **Marginal** som är tillräckligt bred. Välj den marginalen.

## Sidan blir för liten eller för stor

Skriv ut **Visa → Skrivarens testsida** i 100 % och mät rutorna med en linjal. Om de har fel storlek, välj ”Faktisk storlek” eller 100 % i utskriftsdialogen och stäng av ”Anpassa till sidan” eller ”Skala för att passa”. Kontrollera att **Skriv ut → Papper → Storlek** stämmer med papperet i skrivaren: Letter eller A4.

## En vik-och-häfta-bok kommer i fel ordning

Skriv ut dubbelsidigt, vänd längs kortsidan, och behåll arken i den ordning de kom ut. Memorykortens baksidor vänds längs långsidan.

## Bokstäverna ser annorlunda ut på en annan dator

Namnlabyrinter och namnsidor använder typsnitten som finns installerade på datorn, så deras bokstäver kan se lite olika ut från en dator till en annan. Typsnitten för skrivträning och Lättare att läsa följer med Inkline, och PDF-filer bär med sig sina typsnitt, så en PDF ser likadan ut överallt.

Japansk, kinesisk eller koreansk text visas som tomma rutor (□) när inget typsnitt för den hittas. Inkline har med Noto Sans JP, SC och KR, men vissa paket utelämnar dem: installera Noto Sans CJK (på Linux paketet fonts-noto-cjk) och starta om Inkline.

## Uppdateringar

Första gången Inkline startar frågar det om det ska söka efter uppdateringar. **Hjälp → Sök efter uppdateringar…** söker nu, och **Hjälp → Sök efter uppdateringar automatiskt** väljer när: **Aldrig**, **När Inkline startar**, eller även medan Inkline är stängt. När det finns en ny version väljer du **Uppdatera nu**, **Nyheter**, **Senare** eller **Hoppa över den här versionen**.

- ”Det gick inte att söka efter uppdateringar”: kontrollera internetanslutningen och försök igen.
- En Flatpak, en Snap eller en kopia som körs från källkoden uppdateras av dessa, inte av Inkline: versionssidan öppnas i stället.
- **Hjälp → Nyheter** visar vad som ändrats i den här versionen.

## Inkline är långsamt

Stora häften, affischer och klassuppsättningar tar en stund att rita: ett meddelande visar förloppet, och **Avbryt** (eller Esc) stoppar det. **150 dpi** under **Skriv ut → Papper → Upplösning** ritar fortare.

## Inställningarna ser fel ut

**Förinställningar → Börja från början (standardvärden)** ställer tillbaka alla alternativ. **Redigera → Inställningar…** visar vad nya projekt börjar med.

## Pussel från äldre projekt

Projekt, mallar och inställningar som sparats med Inkline 6.6 eller äldre visar exakt samma pussel som de alltid har gjort. Inkline 7.0 gör kakuro på ett lite annat sätt, så efter **Nytt motiv** görs ett äldre projekts kakuro på det nya sättet, med andra startsiffror. Alla andra pussel görs som förut.

## Fortfarande problem?

**Hjälp → Om Inkline** visar din version. **Hjälp → Rapportera ett problem…** öppnar en felrapport på Inklines GitHub-sida med din version och ditt system redan ifyllda, och **Hjälp → Föreslå en funktion…** öppnar ett förslag för en idé. Du behöver ett GitHub-konto; **Kopiera uppgifterna** ger dig texten att skicka vidare på annat sätt.

## Avinstallera Inkline

Om Inkline söker efter uppdateringar även medan det är stängt, stäng av det först: **Hjälp → Sök efter uppdateringar automatiskt → Aldrig**. Ta sedan bort Inkline på samma sätt som du installerade det:

- Windows: Inställningar → Appar → Inkline → Avinstallera, eller `winget uninstall Gshoe2006.Inkline`. En portabel kopia: radera mappen.
- Mac: dra Inkline från Program till papperskorgen, eller `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` eller `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; för `.run`: `sh ~/.local/share/inkline/uninstall.sh`. En AppImage: radera filen.
- Android: håll ned Inklines ikon och välj Avinstallera.

Dina projekt och sparade sidor ligger kvar där du sparade dem. Inklines inställningar, förinställningar och klasslistor ligger också kvar, så en ny installation börjar där du slutade. Ta bort dem genom att radera mappen `%APPDATA%\Inkline` i Windows, eller `~/.config/inkline` på Mac och Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). En Snap och Android tar bort dem tillsammans med appen.

Se också: [Utskrift](printing.md), [Projekt och förinställningar](projects-and-presets.md).
