# Arhitectura ShieldBank

Acesta e contractul dintre Claudiu și Dragoș. Numele de aici (tabele, câmpuri, endpointuri, funcții) sunt exact cele din cod. Dacă unul dintre voi vrea să schimbe ceva, întâi îl schimbă aici și îi spune celuilalt.

## Ce vorbește cu ce

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#FFFFFF", "primaryTextColor": "#1B1F23", "primaryBorderColor": "#1B1F23", "lineColor": "#5A6570", "fontFamily": "Arial"}}}%%
flowchart LR
  browser["Frontend React<br/>localhost:5500"] -- "JSON, token JWT în header" --> mw["Middleware<br/>audit + rate limit"]
  mw --> api["Django + DRF<br/>localhost:8000"]
  api --> db[("PostgreSQL")]
  api -- "100.000 simulări, în bucăți" --> pool["ProcessPoolExecutor<br/>risk"]
  api -- "trăsături din istoric" --> model["Naive Bayes + regresie logistică<br/>scoring"]
  api -. "transfer peste prag, pe un thread" .-> mail[/"Email<br/>consolă sau Mailtrap"/]
  stress["Comenzi de stres<br/>50 de thread-uri"] -- "withdraw()" --> db
```

Linia punctată și chenarul înclinat sunt servicii din afară. Emailul e simulat: în dezvoltare apare în consola serverului.

## Structura codului

Fiecare aplicație Django are un singur proprietar, ca să nu lucrați amândoi în aceleași fișiere.

```
backend/
  shieldbank/                 Claudiu
    settings.py               citește totul din .env
    urls.py                   include rutele fiecărei aplicații
  accounts/                   Claudiu
    models.py                 User (login cu email)
    managers.py               UserManager: create_user, create_superuser
    urls.py, views.py         login, refresh, logout
  banking/                    Claudiu
    models.py                 BankAccount, Transaction, Beneficiary
    services.py               transfer(), withdraw(), credit_account(), debit_account()
    exceptions.py             AccountNotFound, InsufficientFunds, SameAccount, CreditAccountError
    serializers.py            User → conturi → tranzacții, beneficiari, plăți trimise
    views.py                  me, tranzacții, transfer, plăți recente, beneficiari
    middleware.py             AuditMiddleware, RateLimitMiddleware
    alerts.py                 emailul pentru transferuri mari, pe thread
    management/commands/seed.py
  cards/                      Claudiu
    models.py                 Card (un card pe cont)
    numbers.py                numărul de card: prefixul rețelei și cifra Luhn
    crypto.py                 criptarea numărului și CVV-ul calculat din CARD_KEY
    services.py               issue_card(), pay_with_card()
    views.py                  listă, emitere, blocare, afișare cu parola, plată
  loans/                      Dragoș: creditul și cardul de credit
  risk/                       Dragoș
    portfolio.py              randamentul și volatilitatea pe tip de cont
    montecarlo.py             simulate_chunk(), run_simulation()
    views.py                  GET /api/risk/var/
    management/commands/benchmark_var.py
  scoring/                    Dragoș
    features.py               cele 5 trăsături din istoric
    training.py               date sintetice, antrenare, comparația modelelor
    views.py                  GET /api/credit-score/
    management/commands/train_scoring.py
  stress/                     Dragoș
    race_memory.py            race condition pe un cont din memorie
    load_test.py              100 de cereri din mai multe thread-uri
    management/commands/race_db.py
frontend/                     React + Vite + TypeScript, aspectul din docs/DESIGN.md
  src/api/                    Claudiu: cereri cu token, refresh, erori
  src/components/             Claudiu: meniul, panoul cu soldul, tabelul de tranzacții,
                              BankCard, DetailSheet, BeneficiaryList, RecentTransfers
  src/pages/                  Claudiu: Login, Accounts, History, Cards, Transfer
  src/pages/                  Dragoș: Risk, Credit
  style.css                   Claudiu
```

Regula: view-urile doar citesc cererea, cheamă o funcție și întorc răspunsul. Logica stă în `services.py`, `montecarlo.py` și `features.py`, unde se poate testa fără HTTP.

## Tabelele

```mermaid
erDiagram
  USER ||--o{ BANK_ACCOUNT : "are"
  BANK_ACCOUNT ||--o{ TRANSACTION : "trimite (from_account)"
  BANK_ACCOUNT ||--o{ TRANSACTION : "primește (to_account)"
  BANK_ACCOUNT ||--o| CARD : "are cel mult un"
  USER ||--o{ BENEFICIARY : "salvează"
  USER ||--o{ AUDIT_LOG : "face cereri"
  USER {
    int id PK
    varchar email "unic, folosit la login și la alerte"
    varchar first_name
    varchar last_name
  }
  BANK_ACCOUNT {
    int id PK
    int owner_id FK
    varchar iban "unic, RO + 22 caractere"
    varchar kind "current, savings, investment, credit"
    varchar currency "RON"
    decimal balance "14,2 și mereu >= 0"
    decimal credit_limit "0, sau limita cardului de credit"
    timestamptz created_at
  }
  CARD {
    int id PK
    int account_id FK "unic"
    varchar network "visa, mastercard"
    text pan_encrypted "numărul complet, criptat"
    varchar pan_last4
    smallint expiry_month
    smallint expiry_year
    varchar holder_name
    varchar status "active, frozen"
    timestamptz created_at
  }
  BENEFICIARY {
    int id PK
    int owner_id FK
    varchar name
    varchar iban "unic pentru fiecare client"
    timestamptz created_at
  }
  TRANSACTION {
    int id PK
    int from_account_id FK "gol la depunere"
    int to_account_id FK "gol la retragere"
    decimal amount "14,2 și mereu > 0"
    varchar kind "transfer, deposit, withdrawal, card_payment, loan_disbursement, loan_payment"
    varchar description
    timestamptz created_at
  }
  AUDIT_LOG {
    int id PK
    timestamptz created_at
    inet ip
    int user_id FK "gol dacă nu e logat"
    varchar method
    varchar path
    smallint status_code
    float latency_ms
    bool blocked "true dacă rate limit-ul a oprit cererea"
  }
```

| Model Django | Regula | Cum o impunem |
|---|---|---|
| `accounts.User` | Există înainte de primul `migrate` | `AUTH_USER_MODEL = "accounts.User"` în Pasul 1 |
| `banking.BankAccount` | Soldul nu e niciodată negativ | `CheckConstraint(balance >= 0)` în bază și validare în `transfer()` |
| `banking.BankAccount` | Banii nu sunt niciodată `float` | `DecimalField(max_digits=14, decimal_places=2)` |
| `banking.Transaction` | Suma e pozitivă | `CheckConstraint(amount > 0)` |
| `banking.Transaction` | Un transfer are ambele conturi. Depunerea și creditul primit au doar `to_account`, iar retragerea, plata cu cardul și rata au doar `from_account` | `CheckConstraint` pe `kind` |
| `banking.BankAccount` | Contul de credit nu trece de limită: soldul e banii disponibili, iar datoria e `credit_limit − balance` | `CheckConstraint(balance <= credit_limit)` pentru `kind = credit`, plus `check_credit_limit()` în servicii |
| `banking.BankAccount` | Din contul de credit nu pleacă transferuri, iar datoria o plătește doar titularul, cel mult cât e | `transfer()` aruncă `CreditAccountError` |
| `banking.Beneficiary` | Același IBAN nu se salvează de două ori, cel mult 50 de beneficiari, IBAN-ul există în bancă și nu e al tău | `UniqueConstraint(owner, iban)` și verificări în serializer și în view |
| `cards.Card` | Un singur card pe cont | `OneToOneField` spre cont |
| `cards.Card` | Numărul complet nu stă în clar, iar CVV-ul nu se salvează deloc | Numărul e criptat cu Fernet, iar CVV-ul se calculează când e cerut, ca HMAC peste număr și expirare. Ambele chei se trag din `CARD_KEY` |
| toate | Un client vede și mută bani doar din conturile lui | Fiecare query filtrează după `owner=request.user`, iar contul altcuiva dă 404 |

Tipul contului (`kind`) contează pentru Monte Carlo: contul curent nu are randament, cel de economii are randament mic și sigur, iar cel de investiții are randament mai mare și riscant.

## Funcțiile pe care le folosesc amândoi

Ele stau în `backend/banking/services.py`, le scrie Claudiu în Pasul 4, iar Dragoș le folosește în testul de stres.

```python
def transfer(*, user, from_account_id: int, to_iban: str, amount: Decimal, description: str = "") -> Transaction
def withdraw(*, account_id: int, amount: Decimal) -> Transaction
def credit_account(*, account_id: int, amount: Decimal, kind: str, description: str = "") -> Transaction
def debit_account(*, account_id: int, amount: Decimal, kind: str, description: str = "") -> Transaction
```

`credit_account()` și `debit_account()` mută bani într-un singur cont și scriu tranzacția cu tipul primit: plata cu cardul folosește `debit_account(kind=card_payment)`, iar creditul lui Dragoș folosește `credit_account(kind=loan_disbursement)` și `debit_account(kind=loan_payment)`. `withdraw()` e acum `debit_account(kind=withdrawal)`.

- Amândouă rulează în `transaction.atomic()` și blochează rândurile cu `select_for_update()`.
- `transfer()` blochează cele două conturi mereu în ordinea crescătoare a `id`-ului. Dacă Ana îi trimite lui Mihai și Mihai îi trimite Anei în aceeași secundă, ambele cereri cer întâi lacătul pe contul cu `id` mai mic, deci nu se pot aștepta una pe alta la nesfârșit (deadlock).
- Erorile sunt excepții din `banking/exceptions.py`, pe care view-ul le transformă în răspunsuri HTTP:

| Excepție | Când | Răspuns |
|---|---|---|
| `AccountNotFound` | Contul nu există sau nu e al utilizatorului | 404 |
| `InsufficientFunds` | Soldul e mai mic decât suma | 400 |
| `SameAccount` | Trimiți în același cont | 400 |
| `CreditAccountError` | Transfer din contul de credit, plată peste datorie sau datoria altcuiva | 400 |

## API

Toate adresele încep cu `/api/`. Swagger e la `/api/docs/`.

Reguli comune:

- Sumele de bani vin și pleacă ca **text** (`"6000.00"`), nu ca număr, ca să nu se piardă bani pe rotunjiri în JavaScript. VaR-ul și scorul sunt estimări, deci vin ca numere.
- Erorile au forma standard din DRF: `{"detail": "mesaj"}` sau, la formulare, `{"amount": ["mesaj"]}`. Mesajele sunt în română și spun ce să facă utilizatorul.
- Fără token valid, orice endpoint în afară de `login` și `refresh` răspunde cu 401. Frontendul încearcă o dată `refresh`, iar dacă nici acela nu merge, trimite utilizatorul la login.

Exemplele de mai jos au cifre inventate. Rezultatele reale le notăm după ce rulăm codul.

### Autentificare

Folosim JWT cu `djangorestframework-simplejwt`, ca în Cursul 5. La login, clientul primește două tokenuri:

- `access`, valabil 15 minute, pe care frontendul îl trimite la fiecare cerere în header-ul `Authorization: Bearer <access>`;
- `refresh`, valabil o zi, cu care cere un `access` nou când cel vechi expiră.

Tokenurile sunt semnate cu `SECRET_KEY`. Pentru că tokenul merge în header și nu într-un cookie, nu avem nevoie de CSRF între frontend și API. Frontendul ține `access` doar în memorie și `refresh` în `sessionStorage`, care se golește când se închide tab-ul. La o pagină reîncărcată, primul pas e un `refresh`.

**`POST /api/auth/login/`**

```json
{ "email": "ana.popescu@example.com", "password": "…" }
```

→ 200

```json
{
  "email": "ana.popescu@example.com",
  "full_name": "Ana Popescu",
  "access": "eyJhbGciOi…",
  "refresh": "eyJhbGciOi…"
}
```

→ 401 `{"detail": "Emailul sau parola nu sunt corecte."}`

**`POST /api/auth/refresh/`** cu `{"refresh": "…"}` → 200 `{"access": "…", "refresh": "…"}`. Refresh-ul vechi intră pe lista neagră, deci nu mai poate fi folosit.

**`POST /api/auth/logout/`** cu `{"refresh": "…"}` → 205. Refresh-ul intră pe lista neagră (`token_blacklist`), iar `access`-ul expiră singur în cel mult 15 minute.

### Clientul și conturile lui

**`GET /api/me/`** → 200. Aici se văd serializerele imbricate: user → conturi → ultimele tranzacții ale fiecărui cont.

```json
{
  "id": 1,
  "first_name": "Ana",
  "last_name": "Popescu",
  "email": "ana.popescu@example.com",
  "accounts": [
    {
      "id": 3,
      "iban": "RO49SHBK0000000000000003",
      "kind": "current",
      "currency": "RON",
      "balance": "12450.00",
      "recent_transactions": [
        {
          "id": 120,
          "kind": "transfer",
          "direction": "out",
          "amount": "250.00",
          "counterparty_iban": "RO12SHBK0000000000000007",
          "description": "Chirie decembrie",
          "created_at": "2026-12-10T09:14:00+02:00"
        }
      ]
    }
  ]
}
```

`direction` e calculat în serializer: `"out"` dacă banii au plecat din contul ăsta, `"in"` dacă au intrat. `recent_transactions` are cel mult 10 elemente.

**`GET /api/accounts/{id}/transactions/?page=2`** → 200, toată lista, câte 20 pe pagină.

```json
{
  "count": 87,
  "next": "http://localhost:8000/api/accounts/3/transactions/?page=3",
  "previous": "http://localhost:8000/api/accounts/3/transactions/?page=1",
  "results": [ { "id": 101, "kind": "deposit", "direction": "in", "amount": "4800.00", "counterparty_iban": null, "description": "Salariu", "created_at": "2026-11-25T08:00:00+02:00" } ]
}
```

→ 404 dacă contul nu e al tău.

### Transfer

**`POST /api/transfers/`**

```json
{
  "from_account": 3,
  "to_iban": "RO12SHBK0000000000000007",
  "amount": "6000.00",
  "description": "Avans mașină"
}
```

→ 201 cu tranzacția creată, în aceeași formă ca în `recent_transactions`.
→ 400 `{"amount": ["Suma trebuie să fie mai mare decât 0."]}`
→ 400 `{"detail": "Fonduri insuficiente. Sold disponibil: 450.00 RON."}`
→ 404 `{"detail": "Contul nu există."}`

Dacă suma e cel puțin `LARGE_TRANSFER_THRESHOLD`, după commit pleacă un email de alertă pe un thread separat. Răspunsul nu așteaptă emailul.

### Risc (Dragoș)

**`GET /api/risk/var/?simulations=100000&horizon_days=30`** → 200. Simulările se pot cere între 1.000 și 200.000. Valoarea implicită e 100.000.

```json
{
  "portfolio_value": 48250.0,
  "horizon_days": 30,
  "simulations": 100000,
  "var_95": 2130.4,
  "var_99": 3415.9,
  "cvar_99": 4022.1,
  "seconds": 0.84,
  "workers": 8,
  "loss_histogram": {
    "bin_edges": [-1500.0, -1000.0, -500.0, 0.0, 500.0, 1000.0],
    "counts": [120, 3400, 21000, 45000, 24000, 6480]
  },
  "benchmark": {
    "machine": "laptop Claudiu, 8 nuclee",
    "measured_at": "2026-12-13T22:10:00+02:00",
    "runs": [
      { "workers": 1, "seconds": 4.1, "speedup": 1.0, "efficiency": 1.0 },
      { "workers": 2, "seconds": 2.2, "speedup": 1.86, "efficiency": 0.93 },
      { "workers": 4, "seconds": 1.2, "speedup": 3.42, "efficiency": 0.85 },
      { "workers": 8, "seconds": 0.84, "speedup": 4.88, "efficiency": 0.61 }
    ]
  }
}
```

`var_99` înseamnă: în 99% din cele 100.000 de scenarii, clientul pierde în 30 de zile cel mult atâția lei. `cvar_99` e pierderea medie din restul de 1%, cele mai proaste scenarii. `benchmark` vine din fișierul salvat de comanda `benchmark_var`, nu se măsoară la fiecare cerere.

Ipotezele de randament pe tip de cont stau într-un singur loc, în `risk/portfolio.py`, și le spunem în prezentare ca ipoteze:

| `kind` | Randament anual | Volatilitate anuală |
|---|---|---|
| `current` | 0% | 0% |
| `savings` | 3% | 1% |
| `investment` | 7% | 18% |

### Scor de credit (Dragoș)

**`GET /api/credit-score/`** → 200

```json
{
  "score": 72,
  "eligible": true,
  "model": "logistic_regression",
  "reasons": [
    { "feature": "expense_ratio", "label": "Cheltuieli raportate la venit", "value": 0.62, "effect": "negative" },
    { "feature": "avg_monthly_income", "label": "Venit lunar mediu", "value": 4800.0, "effect": "positive" },
    { "feature": "low_balance_days", "label": "Zile cu sold sub 100 RON", "value": 2, "effect": "negative" }
  ]
}
```

Clientul e eligibil de la scorul 60 în sus. Scorul e probabilitatea dată de model, înmulțită cu 100 și rotunjită.

Trăsăturile se calculează din ultimele 90 de zile, pe toate conturile clientului:

| Trăsătură | Ce înseamnă |
|---|---|
| `avg_monthly_income` | Banii intrați (depuneri și transferuri primite), împărțiți la 3 luni |
| `expense_ratio` | Banii ieșiți împărțiți la banii intrați |
| `balance_volatility` | Abaterea standard a soldului total zilnic, împărțită la media lui |
| `low_balance_days` | Câte zile soldul total a fost sub 100 RON |
| `account_age_days` | Vechimea celui mai vechi cont |

Datele de antrenare sunt sintetice: comanda `train_scoring` generează clienți cu aceste trăsături și o etichetă „a rambursat / n-a rambursat” după o regulă cu zgomot. O spunem deschis în prezentare.

### Audit (extra, doar pentru staff)

**`GET /api/audit/?limit=50`** → 200, ultimele cereri, cele mai noi primele. Maximum 200.

```json
[
  { "created_at": "2026-12-13T22:15:03+02:00", "ip": "127.0.0.1", "email": "ana.popescu@example.com", "method": "POST", "path": "/api/transfers/", "status_code": 201, "latency_ms": 38.2, "blocked": false }
]
```

### Plăți recente și beneficiari

**`GET /api/transfers/recent/`** → 200, ultimele 10 transferuri trimise de client, din toate conturile lui. Fiecare are `from_account`, `to_iban`, `amount`, `currency` și `description`, adică tot ce trebuie ca să completezi din nou formularul. „Repetă” doar completează formularul. Banii pleacă tot prin `POST /api/transfers/`, care verifică totul din nou.

**`GET /api/beneficiaries/`** → 200, beneficiarii clientului, în ordinea numelui.

**`POST /api/beneficiaries/`** cu `{"name": "Mihai Ionescu", "iban": "RO69 SHBK 0000 0000 0000 0004"}` → 201. IBAN-ul se salvează fără spații.
→ 400 `{"iban": ["Ai salvat deja beneficiarul ăsta."]}`, sau IBAN-ul nu există, sau e contul tău
→ 400 `{"detail": "Ai deja 50 de beneficiari. Șterge unul ca să adaugi altul."}`

**`PATCH /api/beneficiaries/{id}/`** cu `{"name": "…"}` → 200. **`DELETE`** → 204. **`GET /api/beneficiaries/{id}/payments/`** → 200, ultimele 10 transferuri către el. Beneficiarul altui client dă 404 la toate trei.

### Carduri

**`GET /api/cards/`** → 200, cardurile clientului, doar cu ultimele 4 cifre:

```json
[
  { "id": 1, "account": 1, "account_kind": "current", "account_iban": "RO53SHBK0000000000000001", "network": "visa", "last4": "9446", "holder_name": "ANA POPESCU", "expiry_month": 12, "expiry_year": 2030, "status": "active", "created_at": "2026-12-14T15:50:00+02:00" }
]
```

**`POST /api/cards/`** cu `{"account": 1, "network": "visa"}` → 201. Contul altui client dă 404, al doilea card pe același cont dă 400, iar contul de credit dă 400, pentru că acel card se cere din pagina Credit.

**`PATCH /api/cards/{id}/`** cu `{"status": "frozen"}` sau `"active"` → 200.

**`POST /api/cards/{id}/reveal/`** cu `{"password": "…"}` → 200 `{"number", "cvv", "expiry_month", "expiry_year", "holder_name"}`, cu `Cache-Control: no-store`. Parola greșită dă 403 `{"password": ["Parola nu e corectă."]}`. Cererea are aceeași limită de încercări ca login-ul, deci după `LOGIN_RATE_LIMIT_REQUESTS` încercări primește 429.

**`POST /api/cards/{id}/payments/`** cu `{"merchant": "Farmacie", "amount": "120.50"}` → 201 cu tranzacția `card_payment`, cu descrierea „Card •• 9446 · Farmacie”. Cardul blocat, cardul expirat sau soldul prea mic dau 400. E o plată simulată: banii ies din cont, dar nu ajung la niciun comerciant.

### Rate limiting

`RateLimitMiddleware` numără cererile fiecărui IP către `/api/` într-o fereastră care alunecă: dacă ultimele 60 de secunde au mai mult de `RATE_LIMIT_REQUESTS` cereri, răspunde:

→ 429, cu header-ul `Retry-After: 12`

```json
{ "detail": "Prea multe cereri. Încearcă din nou peste 12 secunde." }
```

Fiecare răspuns are header-ul `X-Response-Time` cu latența în milisecunde.

## Transferul, pas cu pas

Ce se întâmplă când un client trimite bani:

```mermaid
sequenceDiagram
  actor A as Ana
  participant F as Frontend
  participant M as Middleware
  participant V as TransferView
  participant S as transfer()
  participant D as PostgreSQL
  A->>F: completează 6.000 RON și apasă „Trimite banii”
  F->>M: POST /api/transfers/ cu Authorization: Bearer
  M->>M: verifică limita pentru IP, pornește cronometrul
  M->>V: cererea trece
  V->>S: transfer(user=Ana, ...)
  S->>D: BEGIN; SELECT ... FOR UPDATE pe cele 2 conturi, în ordinea id-ului
  D-->>S: rândurile, blocate pentru alte tranzacții
  S->>D: scade din sursă, adaugă la destinație, INSERT în transaction
  S->>D: COMMIT, lacătele se eliberează
  S-->>V: tranzacția
  V-->>M: 201
  M->>D: INSERT în audit_log cu latența
  M-->>F: 201 + X-Response-Time
  F-->>A: „Transfer trimis” și tranzacția în istoric
  Note over S: după COMMIT, emailul de alertă pleacă pe un thread separat
```

## Testul de race condition

Comanda `python manage.py race_db --mode unsafe` sau `--mode safe` (Dragoș, Pasul 6):

1. Pune soldul contului de test la 5.000 RON.
2. Pornește 50 de thread-uri, care așteaptă toate la un `threading.Barrier`, ca să pornească în același moment.
3. Fiecare retrage 100 RON. Corect ar fi să rămână 0 RON.
4. `unsafe`: fiecare thread citește soldul, scade 100 în Python și salvează. Două thread-uri pot citi același sold, iar una dintre retrageri se pierde.
5. `safe`: fiecare thread apelează `withdraw()`, care blochează rândul cu `select_for_update()`. Al doilea thread așteaptă până termină primul.
6. La final afișează soldul așteptat, soldul din bază și câte retrageri s-au pierdut.

## Monte Carlo în paralel

```mermaid
flowchart LR
  req["100.000 simulări"] --> split["împărțite în bucăți<br/>câte una pe proces"]
  split --> p1["proces 1<br/>simulate_chunk"]
  split --> p2["proces 2<br/>simulate_chunk"]
  split --> pn["proces N<br/>simulate_chunk"]
  p1 --> join["toate pierderile la un loc"]
  p2 --> join
  pn --> join
  join --> var["VaR 95%, VaR 99%, CVaR"]
```

E același principiu ca la calculul lui π din curs: fiecare proces primește o parte din simulări și o sămânță proprie de numere aleatoare (din `SeedSequence.spawn`), lucrează singur, iar la final adunăm rezultatele. Cu aceeași sămânță de pornire, rezultatul e același oricâte procese am folosi.

## Frontendul și securitatea

Toate verificările se fac în backend. Frontendul nu are reguli proprii pentru sume, IBAN, sold sau eligibilitate: trimite ce a scris clientul și afișează eroarea primită de la server sub câmpul ei. Dacă cineva ocolește frontendul și cheamă API-ul direct, se lovește de aceleași verificări.

| Risc | Ce face frontendul |
|---|---|
| XSS (cod străin rulat în pagină) | React scrie orice text ca text, nu ca HTML, iar nicăieri nu folosim `dangerouslySetInnerHTML`. Build-ul adaugă un Content-Security-Policy: scripturi și stiluri doar din fișierele noastre, cereri doar către adresa API-ului din `VITE_API_URL` |
| Furtul tokenului | `access` stă doar în memorie și expiră în 15 minute. `refresh` stă în `sessionStorage`, se schimbă la fiecare folosire, iar cel vechi intră pe lista neagră. Mai multe cereri care primesc 401 în același timp împart un singur `refresh` |
| Clickjacking (pagina pusă într-un iframe) | Render trimite `X-Frame-Options: DENY` și `frame-ancestors 'none'` (în `render.yaml`) |
| Scurgeri prin `Referer` | `Referrer-Policy: no-referrer` |
| Transfer trimis de două ori | Butonul e dezactivat cât rulează cererea, iar transferul cere o confirmare înainte, inclusiv când vine din „Repetă” |
| Datele cardului rămase pe ecran | Numărul complet și CVV-ul vin doar după parolă, stau doar în memoria paginii și dispar după 30 de secunde |

`VITE_API_URL` e publică: orice variabilă cu prefixul `VITE_` ajunge în fișierele trimise browserului. În `frontend/` nu stă nicio cheie sau parolă.

## Configurare (`.env`)

| Variabilă | Exemplu local | Pentru ce |
|---|---|---|
| `SECRET_KEY` | un șir lung, generat | Semnează tokenurile JWT. Fără valoare implicită |
| `CARD_KEY` | un șir lung, generat | Criptează numerele de card și calculează CVV-ul. Fără valoare implicită. Odată ce există carduri nu se mai schimbă, altfel numerele salvate nu se mai pot citi |
| `DEBUG` | `True` | `False` pe Render |
| `DATABASE_URL` | `postgres://shieldbank:<parola>@localhost:5432/shieldbank` | Conexiunea la Postgres. Parola e cea din `POSTGRES_PASSWORD` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5500` | Singura adresă de unde browserul poate chema API-ul |
| `LARGE_TRANSFER_THRESHOLD` | `5000` | De la ce sumă (RON) pleacă alerta pe email |
| `EMAIL_URL` | `consolemail://` | `smtp+tls://…` pentru Mailtrap |
| `DEFAULT_FROM_EMAIL` | `alerte@shieldbank.local` | |
| `RATE_LIMIT_REQUESTS` | `60` | Câte cereri are voie un IP |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | În ce interval |

Parola bazei locale stă în `.env` din rădăcina proiectului, ca `POSTGRES_PASSWORD`. De acolo o citește `docker compose`, iar fișierul nu intră în git. Postgres ascultă doar pe `127.0.0.1`, deci nu poate fi atins din rețeaua Wi-Fi. În CI, baza e un container care trăiește doar cât rulează testele, fără parolă, iar `SECRET_KEY` se generează la fiecare rulare.

Frontendul are propriul `frontend/.env`, cu o singură variabilă: `VITE_API_URL` (local `http://localhost:8000`). Pentru ca browserul să poată chema API-ul, `CORS_ALLOWED_ORIGINS` din `backend/.env` trebuie să conțină `http://localhost:5500`.

Porturi locale: API pe `8000`, frontend pe `5500`, Postgres pe `5432`.
