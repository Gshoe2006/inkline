# Rozwiązywanie problemów

## Brzeg projektu jest obcięty

Twoja drukarka nie sięga do samego brzegu papieru. Wybierz ją w **Edycja → Ustawienia… → Drukowanie → Drukarka**: podgląd zakreskowuje brzeg, do którego nie sięga, a **Drukuj → Papier** podaje, który **Margines** jest dość szeroki. Wybierz ten margines.

## Strona drukuje się za mała albo za duża

Wydrukuj **Widok → Strona testowa drukarki** w skali 100% i zmierz jej kwadraty linijką. Jeśli mają zły rozmiar, wybierz w oknie drukowania „Rzeczywisty rozmiar” albo 100% i wyłącz „Dopasuj do strony” albo „Skaluj, aby dopasować”. Sprawdź, czy **Drukuj → Papier → Rozmiar** zgadza się z papierem w drukarce: Letter albo A4.

## Książeczka do złożenia i zszycia wychodzi w złej kolejności

Drukuj dwustronnie, z obracaniem wzdłuż krótszej krawędzi, i zachowaj kolejność arkuszy, w jakiej wyszły. Rewersy kart memory obraca się wzdłuż dłuższej krawędzi.

## Litery wyglądają inaczej na innym komputerze

Labirynty w kształcie słowa i strony z imieniem używają czcionek zainstalowanych na komputerze, więc ich litery mogą się trochę różnić między komputerami. Czcionki do pisania i do Łatwiejszego czytania są dołączone do Inkline, a pliki PDF zawierają używane czcionki, więc PDF wygląda wszędzie tak samo.

Tekst japoński, chiński lub koreański wyświetla się jako puste kwadraty (□), gdy nie znaleziono dla niego czcionki. Inkline zawiera czcionki Noto Sans JP, SC i KR, ale niektóre pakiety je pomijają: zainstaluj Noto Sans CJK (w Linuksie pakiet fonts-noto-cjk) i uruchom Inkline ponownie.

## Aktualizacje

Przy pierwszym uruchomieniu Inkline pyta, czy sprawdzać aktualizacje. **Pomoc → Sprawdź aktualizacje…** sprawdza teraz, a **Pomoc → Sprawdzaj aktualizacje automatycznie** wybiera kiedy: **Nigdy**, **Gdy Inkline się uruchamia** albo także wtedy, gdy Inkline jest zamknięty. Gdy jest nowa wersja, wybierz **Aktualizuj teraz**, **Co nowego**, **Później** albo **Pomiń tę wersję**.

- „Nie udało się sprawdzić aktualizacji”: sprawdź połączenie z internetem i spróbuj ponownie.
- Flatpak, Snap i kopia uruchamiana z kodu źródłowego są aktualizowane przez te narzędzia, a nie przez Inkline: Inkline otwiera wtedy stronę wydania.
- **Pomoc → Co nowego** pokazuje, co zmieniło się w tej wersji.

## Inkline działa wolno

Duże książeczki, plakaty i komplety dla klasy rysują się chwilę: komunikat pokazuje postęp, a **Anuluj** (albo Esc) to zatrzymuje. **150 dpi** w **Drukuj → Papier → Rozdzielczość** rysuje szybciej.

## Ustawienia wyglądają dziwnie

**Zestawy → Zacznij od nowa (domyślne)** przywraca każdą opcję. **Edycja → Ustawienia…** pokazuje, od czego zaczynają się nowe projekty.

## Łamigłówki ze starszych projektów

Projekty, szablony i ustawienia zapisane w Inkline 6.6 lub starszym pokazują dokładnie te same łamigłówki co zawsze. Inkline 7.0 tworzy kakuro trochę inaczej: po kliknięciu **Nowy projekt** kakuro ze starszego projektu powstaje w nowy sposób, z innymi cyframi na start. Wszystkie inne łamigłówki powstają tak jak dotąd.

## Nadal nie działa?

**Pomoc → O programie Inkline** pokazuje twoją wersję. **Pomoc → Zgłoś problem…** otwiera zgłoszenie błędu na stronie Inkline na GitHubie z wpisaną już wersją i systemem, a **Pomoc → Zaproponuj funkcję…** otwiera zgłoszenie z pomysłem. Potrzebne jest konto GitHub; **Kopiuj szczegóły** daje tekst do przekazania w inny sposób.

## Odinstalowanie Inkline

Jeśli Inkline sprawdza aktualizacje także wtedy, gdy jest zamknięty, najpierw to wyłącz: **Pomoc → Sprawdzaj aktualizacje automatycznie → Nigdy**. Potem usuń Inkline tak, jak go zainstalowano:

- Windows: Ustawienia → Aplikacje → Inkline → Odinstaluj albo `winget uninstall Gshoe2006.Inkline`. Kopia przenośna: usuń jej folder.
- Mac: przeciągnij Inkline z folderu Aplikacje do Kosza albo `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` albo `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; dla `.run`: `sh ~/.local/share/inkline/uninstall.sh`. AppImage: usuń plik.
- Android: przytrzymaj ikonę Inkline i wybierz Odinstaluj.

Twoje projekty i zapisane strony zostają tam, gdzie je zapisano. Ustawienia, zestawy i listy klas Inkline też zostają, więc nowa instalacja zaczyna tam, gdzie skończono: aby je usunąć, usuń folder `%APPDATA%\Inkline` w Windows albo `~/.config/inkline` na Macu i w Linuksie (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). Snap i Android usuwają je razem z aplikacją.

Zobacz też: [Drukowanie](printing.md), [Projekty i zestawy](projects-and-presets.md).
