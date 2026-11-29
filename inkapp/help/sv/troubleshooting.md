# Felsökning

## Mönstrets kant är avskuren

Din skrivare når inte ända ut till papperets kant. Välj den under **Redigera → Inställningar… → Utskrift → Skrivare**: förhandsvisningen streckar kanten den inte når, och **Skriv ut → Papper** säger vilken **Marginal** som är tillräckligt bred. Välj den marginalen.

## Sidan blir för liten eller för stor

Skriv ut **Visa → Skrivarens testsida** i 100 % och mät rutorna med en linjal. Om de har fel storlek, välj ”Faktisk storlek” eller 100 % i utskriftsdialogen och stäng av ”Anpassa till sidan” eller ”Skala för att passa”. Kontrollera att **Skriv ut → Papper → Storlek** stämmer med papperet i skrivaren: Letter eller A4.

## En vik-och-häfta-bok kommer i fel ordning

Skriv ut dubbelsidigt, vänd längs kortsidan, och behåll arken i den ordning de kom ut. Memorykortens baksidor vänds längs långsidan.

## Bokstäverna ser annorlunda ut på en annan dator

Namnlabyrinter och namnsidor använder typsnitten som finns installerade på datorn, så deras bokstäver kan se lite olika ut från en dator till en annan. Typsnitten för skrivstil och Lättare att läsa följer med Inkline, och PDF-filer bär med sig sina typsnitt, så en PDF ser likadan ut överallt.

Visas japansk text som tomma rutor (□) har inget japanskt typsnitt hittats. Inkline har med Noto Sans JP, men vissa paket utelämnar det: installera ett japanskt typsnitt som Noto Sans CJK JP (på Linux paketet fonts-noto-cjk) och starta om Inkline.

## Uppdateringar

Första gången Inkline startar frågar det om det ska söka efter uppdateringar. **Hjälp → Sök efter uppdateringar…** söker nu, och **Hjälp → Sök efter uppdateringar automatiskt** väljer när: **Aldrig**, **När Inkline startar**, eller även medan Inkline är stängt. När det finns en ny version väljer du **Uppdatera nu**, **Nyheter**, **Senare** eller **Hoppa över den här versionen**.

- ”Det gick inte att söka efter uppdateringar”: kontrollera internetanslutningen och försök igen.
- En Flatpak, en Snap eller en kopia som körs från källkoden uppdateras av dessa, inte av Inkline: versionssidan öppnas i stället.
- **Hjälp → Nyheter** visar vad som ändrats i den här versionen.

## Inkline är långsamt

Stora häften, affischer och klassuppsättningar tar en stund att rita: ett meddelande visar förloppet, och **Avbryt** (eller Esc) stoppar det. **150 dpi** under **Skriv ut → Papper → Upplösning** ritar fortare.

## Inställningarna ser fel ut

**Förinställningar → Börja om (standard)** ställer tillbaka alla alternativ. **Redigera → Inställningar…** visar vad nya projekt börjar med.

## Fortfarande problem?

**Hjälp → Om Inkline** visar din version. Rapportera ett problem på Inklines GitHub-sida, och berätta vilken version och vilket system du använder.

Se också: [Utskrift](printing.md), [Projekt och förinställningar](projects-and-presets.md).
