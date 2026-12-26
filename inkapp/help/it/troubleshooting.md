# Risoluzione dei problemi

## Il bordo del disegno è tagliato

La tua stampante non arriva al bordo del foglio. Sceglila in **Modifica → Impostazioni… → Stampa → Stampante**: l'anteprima tratteggia il bordo che non raggiunge, e **Stampa → Carta** dice quale **Margine** basta. Scegli quel margine.

## La pagina esce troppo piccola o troppo grande

Stampa **Visualizza → Pagina di test della stampante** al 100% e misura i suoi quadrati con un righello. Se non sono della misura giusta, scegli "Dimensioni effettive" o 100% nella finestra di stampa, e disattiva "Adatta alla pagina" o "Scala". Controlla che **Stampa → Carta → Dimensione** corrisponda alla carta nella stampante: Letter o A4.

## Un libretto da piegare e spillare esce in disordine

Stampa fronte e retro, girando sul lato corto, e tieni i fogli nell'ordine in cui escono. I retro delle carte del memory si girano sul lato lungo.

## Le lettere sembrano diverse su un altro computer

I labirinti di parole e le pagine del nome usano i caratteri installati sul tuo computer, quindi le loro lettere possono cambiare un po' da un computer all'altro. I caratteri della scrittura e di Più facile da leggere arrivano con Inkline, e i PDF contengono i caratteri che usano, quindi un PDF è uguale ovunque.

Il testo giapponese, cinese o coreano appare come quadratini vuoti (□) se non viene trovato un carattere adatto. Inkline include Noto Sans JP, SC e KR, ma alcuni pacchetti li tolgono: installa Noto Sans CJK (su Linux, il pacchetto fonts-noto-cjk) e riavvia Inkline.

## Aggiornamenti

Al primo avvio, Inkline chiede se deve cercare aggiornamenti. **Aiuto → Cerca aggiornamenti…** cerca subito, e **Aiuto → Cerca aggiornamenti automaticamente** sceglie quando: **Mai**, **All'avvio di Inkline**, o anche a Inkline chiuso. Quando c'è una nuova versione, scegli **Aggiorna ora**, **Novità**, **Più tardi** o **Salta questa versione**.

- "Impossibile cercare aggiornamenti": controlla la connessione a internet e riprova.
- Un Flatpak, uno Snap o una copia avviata dal codice sorgente si aggiorna tramite quelli, non da Inkline, che apre invece la pagina della versione.
- **Aiuto → Novità** mostra cosa è cambiato in questa versione.

## Inkline è lento

Libretti, poster e serie per la classe grandi richiedono tempo per essere disegnati: un messaggio mostra l'avanzamento, e **Annulla** (o Esc) lo ferma. **150 dpi** in **Stampa → Carta → Risoluzione** disegna più in fretta.

## Le impostazioni sembrano strane

**Preimpostazioni → Ricomincia da zero (predefinite)** riporta tutte le opzioni ai valori predefiniti. **Modifica → Impostazioni…** mostra con cosa iniziano i nuovi progetti.

## Giochi dei progetti più vecchi

I progetti, gli schemi e le impostazioni salvati con Inkline 6.6 o precedenti mostrano esattamente gli stessi giochi di sempre. Inkline 7.0 crea i kakuro in modo un po' diverso: dopo **Nuovo disegno**, i kakuro di un progetto più vecchio vengono creati nel nuovo modo, con altre cifre di partenza. Tutti gli altri giochi vengono creati come prima.

## Ancora bloccato?

**Aiuto → Informazioni su Inkline** mostra la tua versione. **Aiuto → Segnala un problema…** apre una segnalazione di errore sulla pagina GitHub di Inkline con la tua versione e il tuo sistema già compilati, e **Aiuto → Suggerisci una funzione…** ne apre una per un'idea. Serve un account GitHub; **Copia i dettagli** ti dà il testo da inoltrare in un altro modo.

## Disinstallare Inkline

Se Inkline cerca aggiornamenti anche quando è chiuso, disattivalo prima: **Aiuto → Cerca aggiornamenti automaticamente → Mai**. Poi rimuovi Inkline nel modo in cui l'hai installato:

- Windows: Impostazioni → App → Inkline → Disinstalla, oppure `winget uninstall Gshoe2006.Inkline`. Una copia portatile: elimina la sua cartella.
- Mac: trascina Inkline da Applicazioni al Cestino, oppure `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` o `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; per il `.run`, `sh ~/.local/share/inkline/uninstall.sh`. Una AppImage: elimina il file.
- Android: tieni premuta l'icona di Inkline e scegli Disinstalla.

I tuoi progetti e le pagine salvate restano dove li hai salvati. Anche le impostazioni, le preimpostazioni e gli elenchi della classe di Inkline restano, così una nuova installazione riparte da dove eri rimasto: per toglierli, elimina la cartella `%APPDATA%\Inkline` su Windows, oppure `~/.config/inkline` su Mac o Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). Snap e Android li tolgono insieme all'app.

Vedi anche: [Stampa](printing.md), [Progetti e preimpostazioni](projects-and-presets.md).
