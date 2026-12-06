# EduEvent – Moduł 4: Kalendarz, harmonogram i powiadomienia

**Autorzy:** Anastasiya Danilenka, Sabryna Simakovich  


Moduł 4 odpowiada za prezentację opublikowanych wydarzeń w widokach kalendarza (dzień, tydzień, miesiąc) z filtrowaniem i kontrolą widoczności, wykrywanie kolizji terminów i lokalizacji dla Modułu 2 oraz zarządzanie powiadomieniami systemowymi (*in-app*) wraz z historią i automatycznymi przypomnieniami.

---

## 1. Instalacja i uruchomienie (Windows)

### 1.1 Środowisko wirtualne i zależności

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements-dev.txt
(W razie błędu PowerShell o „execution policy”: Set-ExecutionPolicy -Scope Process Bypass.)
```

### 1.2 Testy automatyczne (nie wymagają Dockera ani PostgreSQL)
```powershell
py -m pytest -v
```
### 1.3 Uruchomienie aplikacji i Swagger UI
1. konfiguracja środowiska:
```
```powershell
copy .env.example .env
```
2.baza danych:

PostgreSQL (Docker): docker compose up -d (domyślny DATABASE_URL w .env).

SQLite: w .env  DATABASE_URL=sqlite:///./dev.db.

3.serwer FastAPI:

```powershell
py -m uvicorn app.main:app --reload
```
4.Dokumentacja interaktywna: http://127.0.0.1:8000/docs.

Przy pierwszym starcie aplikacja automatycznie tworzy tabele i zasila bazę danymi demonstracyjnymi (2 kategorie, 3 wydarzenia, 2 zapisy użytkownika o ID 1).

## 2. Struktura modułu
Kod właściwy Modułu 4 jest w pełni odizolowany w pakiecie app/calendar_notifications/ w architekturze trójwarstwowej (router → service → repository):

```
app/
├── main.py                           # Lokalny punkt startowy + dane demo (seed)
├── core/
│   └── database.py                   # Połączenie z bazą (Base, SessionLocal, get_db)
└── calendar_notifications/           # MODUŁ 4 (pakiet do integracji w main)
    ├── dependencies.py               # Tymczasowa zaślepka autoryzacji (X-User-Id / X-User-Role)
    ├── models.py                     # Tabela notifications + tymczasowe modele M2/M3/M6
    ├── schemas.py                    # DTO (Pydantic) i Enumy (CalendarViewMode, NotificationType)
    ├── repositories.py               # CalendarRepository (odczyt) i NotificationRepository (zapis/odczyt)
    ├── services.py                   # Logika kalendarza, konfliktów i powiadomień
    ├── routers.py                    # Endpointy REST API (calendar_router, notification_router)
    └── scheduler.py                  # ReminderScheduler (APScheduler – cykliczne przypomnienia)
tests/
└── test_module4.py                   # Testy automatyczne (pytest + SQLite in-memory)
```

## 3. Endpointy API

| Metoda | Ścieżka | Dostęp | Opis |
| :--- | :--- | :--- | :--- |
| `GET` | `/calendar` | Gość / Zalogowany | Zwraca opublikowane wydarzenia w zadanym zakresie dat (`date_from`, `date_to`) z filtrami (`category_id`, `location`, `organizer_id`, `only_registered`). Gość widzi tylko `public`, zalogowany `public` i `logged_in`. |
| `GET` | `/calendar/my` | Zalogowany | Widok „Mój kalendarz” – wyłącznie wydarzenia, na które użytkownik jest zapisany. |
| `POST` | `/calendar/check-conflicts` | Organizator / Admin (Moduł 2) | Sprawdza nakładanie się terminów w tej samej znormalizowanej lokalizacji (z obsługą `exclude_event_id` przy edycji). |
| `GET` | `/notifications` | Zalogowany | Historia własnych powiadomień (od najnowszych). |
| `GET` | `/notifications/unread-count` | Zalogowany | Liczba nieprzeczytanych powiadomień właściciela. |
| `PATCH` | `/notifications/{id}/read` | Zalogowany (właściciel) | Oznacza powiadomienie jako przeczytane (`is_read = true`); próba dostępu do cudzego zwraca `403`. |
| `POST` | `/notifications` | Zalogowany (Moduły 2 i 3) | Tworzy powiadomienie zdarzeniowe (`signup`, `waitlist_promoted`, `event_updated`, `cancelled`, `reminder`). |
| `POST` | `/notifications/trigger-reminders` | Organizator / Admin | Ręczne wywołanie generatora przypomnień (do demonstracji braku duplikatów). |

*W trybie autonomicznym kontekst użytkownika przekazywany jest tymczasowo przez nagłówki `X-User-Id` oraz `X-User-Role`.*

---
## 4. Zakres modułu i integracja z systemem

### Kod Modułu 4
Całość logiki modułu jest odizolowana w następujących elementach:
- `app/calendar_notifications/` – modele (`Notification`), schematy DTO, repozytoria, serwisy, routery (`calendar_router`, `notification_router`) oraz harmonogram przypomnień (`ReminderScheduler`).
- `tests/test_module4.py` – zestaw testów automatycznych.
- Dodatkowa zależność: `apscheduler>=3.10`.

W głównym punkcie wejścia aplikacji (`app/main.py`) moduł wymaga jedynie zaimportowania modelu `Notification`, podpięcia obu routerów (`app.include_router(...)`) oraz uruchomienia `ReminderScheduler` w `lifespan`.

### Powiązania z pozostałymi modułami
Na potrzeby pracy autonomicznej zależności zewnętrzne są tymczasowo zamockowane lokalnie. kontrakt integracyjny:

| Moduł | Kierunek | Zakres integracji |
| :--- | :--- | :--- |
| **Moduł 1** (`app.users`) | Moduł 4 → Moduł 1 | Zależności autoryzacji (`User`, `get_current_user`, `get_optional_user`, `require_organizer`) zamiast tymczasowego `dependencies.py` oraz klucz obcy `users.id` w `Notification.user_id`. |
| **Moduł 2** (Wydarzenia) | dwukierunkowo | Odczyt modelu `Event` (zastępuje tymczasową klasę w `models.py`); Moduł 4 udostępnia endpointy `POST /calendar/check-conflicts` oraz `POST /notifications`. |
| **Moduł 3** (Zapisy) | dwukierunkowo | Odczyt modelu `Registration` (zastępuje tymczasową klasę w `models.py`); Moduł 4 udostępnia endpoint `POST /notifications`. |
| **Moduł 6** (Kategorie) | Moduł 4 → Moduł 6 | Odczyt modelu `Category` (zastępuje tymczasową klasę w `models.py`). |