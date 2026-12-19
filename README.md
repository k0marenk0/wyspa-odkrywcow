# Wyspa Odkrywców • 1.0

**[Pobierz grę na Zorin OS Lite (ZIP)](https://github.com/k0marenk0/wyspa-odkrywcow/releases/download/v1.0/Wyspa-Odkrywcow-1.0.zip)**

W paczce znajdziesz trzy gry z polskim głosem, kod źródłowy i instalator. Do pobrania nie potrzebujesz konta.

## Instalacja

1. Rozpakuj ZIP na koncie gracza. Otwórz folder **Wyspa**, w którym widać plik **install.sh**.
2. Kliknij puste miejsce prawym przyciskiem myszy i wybierz **Otwórz terminal tutaj**.
3. Uruchom `bash install.sh`. Jeśli chcesz też ikonę na pulpicie, użyj `bash install.sh --pulpit`. Nie używaj sudo do instalacji ani uruchamiania gry.
4. W menu **Gry** wybierz **Wyspa Odkrywców**. Zorin może poprosić o zatwierdzenie zaufanego skrótu na pulpicie.

Instalacja albo aktualizacja może wymagać internetu do pobrania pygame-ce z PyPI i brakujących pakietów systemu. Potem gra i głos działają lokalnie, bez sieci, konta i mikrofonu. W archiwum jest kod, grafika, czcionka i dźwięk. Python i pygame-ce nie są w archiwum.

## Wymagania i problemy

Gra na Zorin OS Lite dla komputerów z dotykiem, myszą lub klawiaturą. Zalecany Zorin OS 17 lub 18, Python 3.9 lub nowszy z venv, dostępne koło pygame-ce 2.5.6 dla tego procesora i Pythona, ekran od 1024×768. Nie jest wymagana osobna karta graficzna.

- `bash diagnoza.sh` sprawdzi system, architekturę, Pythona i wymagane składniki. Działa lokalnie. Instalator też wykonuje tę kontrolę.
- Jeśli brakuje pakietów na Zorin OS 17/18, rodzic z uprawnieniami administratora może wykonać `sudo apt update && sudo apt install python3 python3-venv xdg-utils xdg-user-dirs`. Potem wróć na konto córki.
- `bash start.sh --okno` uruchamia zainstalowaną grę w oknie i pozwala zobaczyć błędy w terminalu. Bez opcji startuje na pełnym ekranie. Po instalacji można przenieść lub usunąć rozpakowane źródła.
- **Ctrl+P** lub przytrzymanie kłódki na mapie przez 3 sekundy otwiera panel rodzica. „Dziennik” otwiera lokalny plik techniczny. Nie ma śledzenia klawiszy, danych dziecka ani ocen. Przed przesłaniem komuś dziennika sprawdź ścieżki w komunikatach błędów.

## Zabawa

- Na mapie dotknij straganu, łódki albo latarni. Na targu wybieraj produkty, odważniki i monety, potem dotykaj koszyka, prawej szalki lub tacy. Można też przeciągać. Pomarańczowa strzałka cofa ostatni ruch. Kropki pokazują, ile jeszcze potrzeba. Zatwierdź zielonym przyciskiem.
- W poczcie ułóż nazwę z dwóch sylab. Odszukaj na mapie zwierzątko z obrazka. Dotknij wody na prostym odcinku, prowadź palcem albo płyń strzałkami. Przy moście wybierz odnogę. W zwykłym trybie poczekaj, aż kłoda odpłynie.
- W latarni dotykaj błękitnych pól. Plus wstawia przewód, zakręty obracają się, dźwignia zamyka przerwę. Małe znaki wskazują sprawdzoną część połączenia. To wyłącznie wirtualna łamigłówka.
- Domek zapisuje grę i wraca do mapy. Pauza zatrzymuje grę. Głośnik powtarza polecenie, pytajnik pokazuje następny krok. Po finale wybierz ponowną grę albo **Mój port**. Dotknij zdobytej ozdoby na dole, a potem wody. Możesz ją przesuwać wielokrotnie. Gdy ponownie wejdziesz do ukończonej gry, wybierz **Jeszcze raz**.
- Klawiatura obsługuje strzałki i Tab (Shift+Tab wstecz), Enter lub spację do zatwierdzenia, Esc do pauzy albo powrotu. Na rzece strzałki prowadzą łódkę, a Tab przechodzi do przycisków. W porcie po wybraniu ozdoby ustaw ją strzałkami i zatwierdź. F11 przełącza okno. Alt+Tab wraca do pulpitu, Alt+F4 zamyka grę.
- W panelu można wyciszyć osobno efekty, głos i muzykę, ograniczyć ruch, ustawić przerwę co 10, 20 lub 30 minut gry albo wyłączyć ją. Poziom łatwy upraszcza pocztę przez wzory sylab i brak ruchomej kłody. Ograniczony ruch też wyłącza kłodę. Licznik misji pokazuje liczbę różnych ukończonych zadań głównych, a nie punktację.

## Własne gry, nagrania i kopie

Poniżej podano domyślne ścieżki. Jeśli masz własne XDG_DATA_HOME lub XDG_STATE_HOME, zastępują odpowiednio ~/.local/share i ~/.local/state. W menedżerze plików Ctrl+H pokazuje ukryte katalogi.

- **Dodanie gry**. W panelu rodzica kliknij **Otwórz folder**. Wklej cały rozpakowany folder nowej gry, np. `~/.local/share/wyspa-odkrywcow/games/biurko-kreta/game.json`. Kliknij **Odśwież katalog** albo uruchom grę ponownie. Szukaj w **Wszystkie gry** oraz **Mój port → Nowe przygody**. Dodawaj tylko własny lub zaufany kod. Szczegóły w DODAWANIE_GIER.md.
- **Własny głos**. W assets/voice/teksty.json są nazwy i teksty. Umieść własny plik o tej samej nazwie, np. `pack.wav`, w `~/.local/share/wyspa-odkrywcow/voice/`. Zalecany WAV PCM 16 bitów mono, 22050 Hz. Usuń własny plik, aby przywrócić Tosię.
- **Kopia**. Zamknij grę. Skopiuj na pendrive cały `~/.local/state/wyspa-odkrywcow/saves/` oraz foldery games i voice z `~/.local/share/wyspa-odkrywcow/`. Przywróć je przy wyłączonej grze w tych samych lokalizacjach. Plik _port.json zawiera ustawienia, ozdoby i podsumowanie. Poprzedni stan ma rozszerzenie .bak. Przy uszkodzeniu gra próbuje go odczytać, a wadliwy plik zachowuje jako .damaged.
- **Aktualizacja**. Zamknij grę, rozpakuj nowy ZIP do osobnego folderu i wykonaj ponownie `bash install.sh`. Program jest wymieniany osobno. Nie umieszczaj własnych gier w program/current.
- **Usunięcie**. W rozpakowanym folderze wykonaj `bash uninstall.sh`. Gry rodzica, głos, dziennik i zapisy pozostają.

## Minuta na sprawdzenie dotyku na Samsungu

Dotknij targu i przeciągnij jedno jabłko do koszyka. Powinno pojawić się tylko jedno. Dołóż następne dwoma pojedynczymi dotknięciami. Sprawdź od razu mysz. Wróć domkiem i wybierz „Graj dalej”. Sprawdź dźwięk i przyciski przy brzegach ekranu, także po F11. W poczcie przeprowadź łódkę przez zakręt. Po przełączeniu na pulpit gra powinna być wstrzymana.

Projekt zbudowano na Debianie 13 x86-64, Pythonie 3.12 i pygame-ce 2.5.6. Testy SDL używały symulowanych zdarzeń i ekranów. Nie sprawdzono fizycznego Samsunga, sterownika dotyku, głośników ani czasu zabawy z dzieckiem.
