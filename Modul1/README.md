# EduEvent – Moduł 1: Zarządzanie użytkownikami i autoryzacja

Autorzy: Adrian Aleksandrowicz, Artsiom Aliaksandrau
Stos: Python 3.10+, FastAPI, SQLAlchemy 2.0, PostgreSQL, JWT (PyJWT), bcrypt.

---

## 1. Instalacja i uruchomienie (Windows)

### 1.1 Python i pip
Pip jest dołączony do Pythona. Jeśli `py --version` nie działa w terminalu:
1. Pobierz Pythona 3.10 lub nowszego z https://www.python.org/downloads/
2. W instalatorze zaznacz **„Add python.exe to PATH”**, potem *Install Now*.
3. Otwórz **nowy** terminal i sprawdź: `py --version` oraz `py -m pip --version`.

(Na Windows używamy `py -m ...`, to działa nawet gdy `python` lub `pip` nie są w PATH.)

### 1.2 Środowisko wirtualne i biblioteki
Wszystkie polecenia wykonuj w głównym folderze projektu (tam, gdzie jest `requirements.txt`):

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements-dev.txt
```

PowerShell może zablokować aktywację (błąd o „execution policy”). Wtedy najpierw:
`Set-ExecutionPolicy -Scope Process Bypass`, albo użyj zwykłego `cmd`.
Po aktywacji na początku linii widać `(.venv)`.

### 1.3 Testy (wystarczą do sprawdzenia modułu, nie wymagają PostgreSQL)
```bat
py -m pytest -v
```

### 1.4 Uruchomienie aplikacji i Swagger (opcjonalnie, do testów wystarczy pkt 1.3)

**Krok 1. Plik `.env`** (ustawienia aplikacji; nie trafia do gita):
```bat
copy .env.example .env
```
Otwórz `.env` w edytorze i ustaw:

| Zmienna | Do czego służy | Co wpisać |
|---|---|---|
| `SECRET_KEY` | klucz, którym aplikacja podpisuje tokeny logowania (JWT). Kto go zna, mógłby wystawić fałszywy token | dowolny długi losowy tekst, np. wynik `py -c "import secrets; print(secrets.token_hex(32))"` |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | pierwsze konto administratora, tworzone przy starcie aplikacji. Rejestracja daje tylko rolę `participant`, więc bez tego nikt nie nada pierwszej roli `admin` | własny e-mail i hasło (min. 8 znaków, litera + cyfra) |
| `ADMIN_FIRST_NAME`, `ADMIN_LAST_NAME` | imię i nazwisko tego admina | dowolne |
| `DATABASE_URL` | adres bazy danych | patrz krok 2 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | ile minut ważny jest token po zalogowaniu | domyślnie 60 |
| `CORS_ORIGINS` | adresy frontendu, które mogą wołać API z przeglądarki | `*` na czas developmentu |

**Krok 2. Baza danych** (wybierz jedną opcję):
* **PostgreSQL** (docelowa baza projektu): zainstaluj Docker Desktop i uruchom `docker compose up -d`.
  To startuje bazę PostgreSQL zgodną z domyślnym `DATABASE_URL`, więc w `.env` nic nie zmieniasz.
* **SQLite** (szybki podgląd bez PostgreSQL i Dockera): w `.env` wpisz `DATABASE_URL=sqlite:///./dev.db`.
  Baza to wtedy zwykły plik `dev.db` w folderze projektu.

**Krok 3. Start serwera:**
```bat
py -m uvicorn app.main:app --reload
```
To uruchamia aplikację: `uvicorn` to serwer WWW, `app.main:app` oznacza „zmienna `app` z pliku
`app/main.py`”, a `--reload` restartuje serwer po każdej zmianie w kodzie. Serwer działa, dopóki
nie zatrzymasz go skrótem Ctrl+C.

**Krok 4. Swagger:** otwórz http://localhost:8000/docs, tam można klikać wszystkie endpointy.
Zaloguj się przez `POST /auth/login`, skopiuj `access_token`, kliknij **Authorize** i wklej token.

---

## 2. Struktura projektu i importy

### 2.1 Mapa plików

```
Modul1/                      główny folder projektu; polecenia uruchamiamy stąd
├── README.md                  ta instrukcja
├── requirements.txt           biblioteki potrzebne do działania aplikacji
├── requirements-dev.txt       to samo + biblioteki do testów (pytest, httpx)
├── .env.example               wzór pliku ustawień; kopiujemy do .env (patrz 1.4)
├── .gitignore                 pliki pomijane przez git (.env, .venv, cache)
├── docker-compose.yml         uruchamia lokalną bazę PostgreSQL w Dockerze
│
├── app/                       cały kod aplikacji
│   ├── main.py                PUNKT WEJŚCIA: tworzy aplikację FastAPI, tworzy tabele i dane startowe,
│   │                          podłącza routery wszystkich modułów
│   │
│   ├── core/                  elementy WSPÓLNE dla wszystkich modułów
│   │   ├── config.py          czyta ustawienia z .env / zmiennych środowiskowych
│   │   ├── database.py        połączenie z bazą, klasa Base dla modeli, get_db (sesja bazy na żądanie)
│   │   └── security.py        hashowanie haseł (bcrypt) oraz tworzenie i odczyt tokenów JWT
│   │
│   └── users/                 MODUŁ 1: użytkownicy i autoryzacja
│       ├── __init__.py        publiczny interfejs modułu (z tego importują inne moduły)
│       ├── models.py          tabele bazy: Role, User, RevokedToken
│       ├── schemas.py         DTO: jakie dane przyjmuje i zwraca API (UserCreate, UserResponse, Token...)
│       ├── repository.py      zapytania do bazy (UserRepository, RoleRepository, TokenRepository)
│       ├── services.py        logika biznesowa (AuthService: rejestracja/logowanie, UserService: profil/role)
│       ├── routers.py         endpointy HTTP (AuthRouter, UserRouter, RoleRouter)
│       ├── dependencies.py    ochrona endpointów: get_current_user, require_admin itd.
│       ├── exceptions.py      błędy z kodami HTTP (400, 401, 403, 404)
│       ├── public_api.py      funkcje dla innych modułów (np. e-maile użytkowników)
│       └── seed.py            dane startowe: role i pierwszy administrator
│
└── tests/                     testy automatyczne (pytest)
    ├── conftest.py            wspólne przygotowanie testów: baza w pamięci, klient HTTP, funkcje pomocnicze
    ├── test_auth.py           rejestracja, logowanie, wylogowanie, tokeny
    ├── test_users.py          profil, hasło, lista użytkowników, zmiana ról
    └── test_integration_api.py  zależności dla innych modułów (Gość/Użytkownik, role, kontakty)
```

Moduły 2–6 dodają obok `users/` własne foldery (np. `app/events/`), patrz rozdział 3.

### 2.2 Droga jednego żądania (np. `POST /auth/login`)

```
klient (przeglądarka / Swagger)
   │  JSON { email, password }
   ▼
routers.py        endpoint przyjmuje dane, sprawdzone wcześniej przez schemas.py (UserLogin)
   ▼
services.py       AuthService.login_user: sprawdza hasło (security.py), tworzy token JWT
   ▼
repository.py     UserRepository.get_by_email: zapytanie do bazy
   ▼
models.py         tabela users w bazie (PostgreSQL)
```
Warstwy wołają tylko warstwę niżej: router → service → repository → baza. Dzięki temu każdy plik ma jedną
odpowiedzialność, a logikę (service) można testować bez HTTP.

Zasady importów:
* Zawsze importy **bezwzględne od `app`**: `from app.core.database import Base`, `from app.users import ...`.
  Nie używamy `import users` ani `from ..users`.
* Z modułu 1 importujemy **tylko z `app.users`** (publiczny interfejs), nie z `app.users.services` itp.
* Polecenia (`pytest`, `uvicorn`) uruchamiamy z głównego folderu; w VS Code / PyCharm otwieramy właśnie ten folder.

---

## 3. Jak dodać własny moduł (dla modułów 2–6)

Przykład dla modułu 2 (wydarzenia), folder `app/events/`:

**1. Utwórz pliki** `app/events/__init__.py` (może być pusty), `models.py`, `schemas.py`, `routers.py`.

**2. Model – dziedziczy po wspólnym `Base`, konta wskazuje kluczem obcym `users.id`:**
```python
# app/events/models.py
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    organizer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
```

**3. Router – zabezpieczenie endpointów zależnościami modułu 1:**
```python
# app/events/routers.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.users import User, require_organizer, get_optional_user

router = APIRouter(prefix="/events", tags=["Events"])

@router.post("")
def create_event(data: EventCreate, organizer: User = Depends(require_organizer),
                 db: Session = Depends(get_db)):
    ...  # organizer.id zapisujemy jako organizer_id

@router.get("")
def list_events(user: User | None = Depends(get_optional_user)):
    ...  # user is None -> Gość (tylko przeglądanie)
```

**4. Podłącz w `app/main.py`** (dwie linijki; bez importu modelu tabela się nie utworzy):
```python
from app.events import models as _events_models  # noqa: F401
from app.events.routers import router as events_router
...
app.include_router(events_router)
```

**5. Testy** w `tests/test_events.py`. Gotowe fixture'y (`client`, `session_factory`) i pomocnicze
funkcje (`register`, `auth_header`, `make_user`) są w `tests/conftest.py`.

Dodatkowa biblioteka? Dopisz ją do `requirements.txt`.

---

## 4. Endpointy modułu 1

| Metoda | Ścieżka | Kto | Opis |
|---|---|---|---|
| POST | `/auth/register` | Gość | Rejestracja (rola `participant`), 201 |
| POST | `/auth/login` | Gość | Logowanie → `{access_token, token_type}` |
| POST | `/auth/logout` | zalogowany | Unieważnia bieżący token, 204 |
| GET | `/users/me` | zalogowany | Dane własnego konta (id, rola) |
| PATCH | `/users/me` | zalogowany | Edycja imienia i nazwiska |
| PUT | `/users/me/password` | zalogowany | Zmiana hasła |
| GET | `/users` | admin | Lista użytkowników (`skip`, `limit`) |
| GET | `/users/{id}` | admin | Jeden użytkownik |
| PATCH | `/users/{id}/role` | admin | Zmiana roli `{ "role_id": 2 }` |
| GET | `/roles` | admin | Lista ról (id, name) |

Token przekazujemy w nagłówku: `Authorization: Bearer <access_token>`.

## 5. Kontrakt dla pozostałych modułów

```python
from app.users import (
    User, RoleName,
    get_current_user,     # zalogowany (dowolna rola), inaczej 401
    get_optional_user,    # User albo None (Gość); zły token -> 401
    require_organizer,    # organizer lub admin, inaczej 403
    require_admin,        # tylko admin, inaczej 403
    require_roles,        # własna kombinacja: require_roles(RoleName.ADMIN, ...)
    get_user_contact, get_user_contacts, user_exists,   # dane o innych użytkownikach
)
```

| Moduł | Co bierze z modułu 1 | Jak |
|---|---|---|
| 2 Wydarzenia | kto jest organizatorem | `Depends(require_organizer)`; do `events.organizer_id` zapisuje `organizer.id` |
| 3 Zapisy | Gość vs Użytkownik, blokada dubla | `get_optional_user` (przeglądanie) / `get_current_user` (zapis); `UNIQUE(event_id, user_id)` |
| 4 Kalendarz / powiadomienia | e-mail i imię uczestników | `get_user_contacts(db, ids)` |
| 5 Obecność | id użytkownika, imiona na liście | `current_user.id`, `get_user_contacts` |
| 6 Panel admina | lista kont, zmiana roli | `/users`, `/roles`, `PATCH /users/{id}/role`; panel chroniony przez `require_admin` |

Tabele modułu 1: `users`, `roles`, `revoked_tokens`.

## 6. Zasady bezpieczeństwa

* Hasła tylko jako hash bcrypt; hasło 8–72 znaków, co najmniej jedna litera i cyfra.
* E-mail unikalny (indeks w bazie), porównywany bez względu na wielkość liter.
* Dokładnie jedna rola na użytkownika; rejestracja zawsze nadaje `participant`.
* Rolę zawsze sprawdzamy w bazie (nie w tokenie), więc zmiana roli działa od razu.
* Nie da się odebrać roli `admin` ostatniemu administratorowi.
* Wylogowanie zapisuje `jti` tokenu na liście unieważnionych (`revoked_tokens`).
