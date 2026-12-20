# Jak dodać grę • API 1

**Moduł Python ma prawa użytkownika. Dodawaj wyłącznie własne lub zaufane gry.** Walidacja plików nie izoluje kodu. Nie pobieraj ani nie uruchamiaj dodatków z internetu. Gry mają działać bez sieci, telemetrii, mikrofonu, kamery i dostępu do dokumentów dziecka.

## Pierwszy folder

W rozpakowanej Wyspie uruchom poniższe polecenia. Generator kopiuje ukryty przed katalogiem przykład z template. Nie zastępuje istniejącego folderu.

```bash
python3 nowa_gra.py biurko-kreta "Biurko kreta"
python3 -m unittest discover -s biurko-kreta
```

Powstanie **biurko-kreta** z prostym przykładem szukania gwiazdki. Zastąp go swoją grą i zmień opis, testy, levels.json oraz assets/cover.png. Skopiuj tylko ten jeden folder do lokalizacji z panelu rodzica. Można też wygenerować przykład bezpośrednio w katalogu gier.

```bash
python3 nowa_gra.py biurko-kreta "Biurko kreta" --do "${XDG_DATA_HOME:-$HOME/.local/share}/wyspa-odkrywcow/games"
```

Uruchom aplikację lub kliknij **Odśwież katalog**. Otwórz **Wszystkie gry** albo **Mój port → Nowe przygody**. Nie edytuj listy w programie. Przy aktualizacji zamknij aplikację, zachowaj kopię starej gry poza games, wstaw nowy folder z tym samym ID. Nie umieszczaj dwóch kopii naraz. Katalog pomija duplikaty, gry wbudowane mają pierwszeństwo.

## Manifest game.json

```json
{
  "id": "biurko-kreta",
  "title": "Biurko kreta",
  "version": "1.0.0",
  "api_version": 1,
  "entry": "game.py",
  "cover": "assets/cover.png",
  "age_min": 6,
  "category": "Komputer",
  "skills": ["foldery", "klawiatura", "sortowanie"],
  "controls": ["touch", "mouse", "keyboard"],
  "duration_minutes": 5
}
```

Zapisuj w UTF-8. ID to małe litery a–z, cyfry i łączniki, od litery, do 63 znaków. Zachowuj je przez wszystkie wersje. Tytuł może się zmieniać. Używaj krótkich tytułów, okładek PNG i ścieżek względnych wewnątrz folderu. Bez dowiązań i przechodzenia do katalogu nadrzędnego. Katalog odczytuje manifest i obrazek, sprawdza obecność pliku wejściowego. Kod wczytuje dopiero po wybraniu gry. Własne zasoby odczytuj względem `ctx.folder`, np. przez `pygame.image.load(str(ctx.folder / "assets" / "lis.png")).convert_alpha()`. Importy wewnętrzne zapisuj jako `from .helper import ...` dla helper.py w głównym folderze gry. Każde uruchomienie otrzymuje osobną nazwę pakietu. Nie zmieniaj sys.path ani katalogu roboczego.

## Kontrakt klasy Game w game.py

| Metoda | Co robi |
|---|---|
| `__init__(self, ctx, state)` | Zachowuje ctx, ładuje własne zasoby, zakłada nowy stan dla None lub odtwarza słownik. Sprawdzaj wartości i obsługuj starsze wersje. Dla uszkodzonych danych zgłoś ValueError. |
| `prompt(self)` | Zwraca trójkę np. `("Wybierz gwiazdę", "kret-start", 1)`. Tekst, nazwa WAV bez rozszerzenia i etap od 1 do 3. Bez zmiany stanu. |
| `draw(self, u)` | Rysuje całą scenę i rejestruje cele w każdej klatce. Wspólny pasek zajmuje górne 90 pikseli. |
| `action(self, key)` | Obsługuje aktywację celu. Napis bez prefiksu @. Używaj tego samego działania dla myszy, palca i klawiatury. |
| `update(self, dt)` | Aktualizuje animację na podstawie sekund od poprzedniej klatki. Pauza zatrzymuje wywołania. |
| `save(self)` | Zwraca słownik serializowalny do JSON z własnym numerem wersji. Bez obrazów, obiektów pygame i danych osobowych. |

Opcjonalne metody to `tip()` zwracające nazwę nagrania, `drag(source, dest)` po upuszczeniu, `track(source, dest)` podczas prowadzenia (True gdy obsłużone) i `direction(dx, dy)` dla sterowania kierunkiem bez aktywnego wyboru (True gdy obsłużone). Zawsze zapewnij alternatywę dla przeciągania.

Od wersji 1.1 opcjonalne `prompt_delay(previous)` otrzymuje poprzednią trójkę z `prompt()`. Zwróć 0, by od razu odtworzyć nową kwestię, liczbę sekund, by dać czas na ruch i poczekać na koniec wypowiedzi, albo None, by pominąć automatyczne powtórzenie. Głośnik pozwala powtórzyć polecenie od razu.

W **Ctrl+P → Testuj grę** sprawdź start od początku i kopię postępów. Silnik przechowuje zapisy testowe, statystyki, nagrody i ustawienia w pamięci. Używaj wyłącznie powyższego kontraktu i metod ctx do zapisywania postępów. Katalog dodatków, nagrania rodzica i dziennik są wspólne. Tryb testowy nie izoluje kodu dodatku od systemu.

- `u.bg("sea")`, `u.pic(obraz, x, y, szerokość, wysokość)`, `u.text("Kot", x, y, 26)`, `u.panel(x, y, w, h)` używają środka. `u.screen` jest powierzchnią 1024×600, `u.t` czasem animacji zerowanym przy ograniczeniu ruchu.
- `u.button("list", 512, 310, 184, 96, "List", "letter")` tworzy przycisk. `u.hit("pole", x, y, w, h)` rejestruje własny obrazek. `u.hint("list", "pole")` wskazuje gest, jeden argument wskazuje kliknięcie. Wielkość co najmniej 64×64. Unikaj nakładania. Ikony wspólne w assets można wskazać nazwą albo przekazać własną powierzchnię.
- `ctx.option("still")` i `ctx.option("easy")` zwracają ustawienia. `ctx.say("kret-start")` szuka WAV w voice rodzica, assets/voice gry i assets/voice programu. Nadaj nagraniom unikalny prefiks. Po zmianie prompt silnik wypowiada nowe polecenie. Przycisk głośnika powtarza je.
- `ctx.miss("tip")` po dwóch próbach pokazuje gest. `ctx.guide()` pokazuje go od razu. `ctx.assist()` dodatkowo liczy podpowiedź. Najpierw pokaż ruch bez wykonywania go za dziecko. Potem pomagaj przy wspólnym ćwiczeniu i pozwól spróbować samodzielnie.
- Zaktualizuj stan **przed** `ctx.checkpoint()` albo `ctx.complete("misja-1", final=False)`. Ostatnia misja z final=True dodaje okładkę jako ozdobę. `core.scenes.reward(u, "Gotowe!", True)` rysuje przejście do portu i restart. Z False wywołuje akcję "next", którą obsługuje gra. Silnik zapisuje też przy pauzie, powrocie i zamknięciu. Osobne pliki per ID mają zewnętrzny format 1 i kopię zapasową. Pisz migracje wewnętrznego pola version w konstruktorze.
- Bez własnej pętli, sleep, tworzenia ekranu i wywoływania pygame.quit. Zgłoszenie wyjątku oddaje kontrolę aplikacji, która pokazuje komunikat i zapisuje lokalny dziennik. Zawieszenia lub celowo szkodliwego kodu nie da się tak odizolować.

## Przenoszenie pojedynczej przygody

Z katalogu nad folderem gry wykonaj `python3 -m zipfile -c biurko-kreta.zip biurko-kreta`. Sprawdź zawartość przez `python3 -m zipfile -l biurko-kreta.zip`. Po rozpakowaniu w games plik game.json ma być dokładnie o jeden folder niżej. Nie pakuj środowiska Pythona, profilu ani zapisów.

## Opcjonalne funkcje API 1 od wersji 1.3

- W `pointer_keys` możesz podać klucze pól, dla których gra samodzielnie obsługuje dotyk i mysz. Wtedy `gesture(key, pos, phase)` otrzymuje współrzędne planszy i fazę `start`, `move` lub `end`. Zwykłe kliknięcia i przeciągnięcia zaczęte poza tym polem zachowują dotychczasowe działanie. Dla klawiatury zapewnij też `action(key)`.
- Ustawienie `cursor_key` na klucz przycisku przekazuje strzałki do `direction(dx, dy)` po zaznaczeniu go klawiaturą.
- `open_at("last")` pozwala wznowić grę z mapy. Pole `prize_book` jest zarezerwowane dla gier wbudowanych i udostępnia też `open_at("prizes")`.
- `report_task()` zwraca parę krótkich etykiet (umiejętność, zadanie) podczas ćwiczeń lub `None` poza nimi. `ctx.result(True)` i `ctx.miss(detail=...)` zapisują wynik. Ogranicz etykiety do treści zadania, bez danych osobowych.

## Mapa od wersji 1.4.1

Każda wbudowana gra ma unikatowy numer `map_slot` od 1 do 8 w game.json. Numer wskazuje miejsce w core/mapa.py i ilustrację w assets/map/islands.png, licząc od lewej do prawej, rzędami od góry. Zastępuje wcześniejszą flagę `on_map`. Przy rozbudowie wyspy sprawdź układ, pola dotyku i testy mapy w tests/test_app.py. Katalog nadal ładuje kod dopiero po wyborze gry. Gry z folderu games trafiają do **Wszystkie gry** i **Mój port → Nowe przygody**. Nie wymagają pola `map_slot`.
