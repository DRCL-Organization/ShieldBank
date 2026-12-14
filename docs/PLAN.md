# Plan: ShieldBank

ShieldBank este nucleul unei bănci digitale mici. Face transferuri corecte chiar și când 50 de cereri lovesc același cont deodată, estimează cu Monte Carlo cât poate pierde un client în 30 de zile și îi dă un scor de eligibilitate pentru credit.

## Termen și condiții

- **Deadline:** mâine, 14 decembrie 2026, ora 6.
- **Prezentare:** 10–15 minute, în română. Interfața aplicației e tot în română.
- **AI:** cursul permite folosirea AI, cu condiția să înțelegem ce facem. Fiecare trebuie să poată explica fiecare linie din zona lui.
- **Găzduire:** aplicația ajunge online, dar abia la final, după ce o securizăm. Până atunci rulează doar local.
- **Echipa:** Claudiu (Core Banking & Security) și Dragoș (Concurrency, Monte Carlo & ML).

## Cerințele cursului și unde sunt în cod

| Cerință | Unde e în cod |
|---|---|
| **Django** | `accounts.User` custom, DRF cu serializere imbricate User → BankAccount → Transaction, middleware de audit și rate limiting, CORS, alerte pe email |
| **Multithreading** | Testul de stres cu 50 de fire pe același cont (fără sincronizare vs `threading.Lock` și `select_for_update`), emailul de alertă trimis pe un fir separat, scriptul de încărcare care atacă API-ul din mai multe fire |
| **ML** | Credit scoring: Naive Bayes scris de mână, ca în laboratorul 6, comparat cu regresia logistică din scikit-learn, pe trăsături din istoricul de tranzacții |
| Multiprocessing (din curs) | Motorul Monte Carlo cu `ProcessPoolExecutor`, 100.000 de simulări, VaR 95% și 99%, speedup față de un singur nucleu |

Primele trei sunt obligatorii și au prioritate față de orice altceva.

## Ce face aplicația

1. Clientul se loghează și își vede conturile, fiecare cu tranzacțiile lui.
2. Clientul trimite bani din contul lui către orice IBAN din bancă. Peste pragul din `.env` primește o alertă pe email.
3. Transferurile simultane din același cont nu corup soldul.
4. Pagina de risc estimează, din 100.000 de simulări, cât poate pierde clientul în 30 de zile (VaR 95% și 99%), cu histograma pierderilor și tabelul de speedup.
5. Pagina de scor arată scorul de credit 0–100, decizia și cele 3 trăsături care au contat cel mai mult.
6. API-ul blochează temporar IP-urile care trimit prea multe cereri și păstrează un jurnal cu fiecare cerere și latența ei.

Ce e simulat: clienții sunt generați de comanda `seed`, datele de antrenare pentru scoring sunt sintetice, emailurile ajung în consolă sau în Mailtrap.

**Nu facem:** plăți reale, KYC, aplicație de mobil, resetare parolă.

## Stack

| Parte | Alegere |
|---|---|
| Server | Django 5 + Django REST Framework |
| Bază de date | PostgreSQL în Docker. Pe SQLite `select_for_update` e ignorat și testul de concurență n-ar dovedi nimic |
| Login | User cu login pe email și JWT (`djangorestframework-simplejwt`), ca în laboratorul 5 și Cursul 5 |
| Frontend | Separat de backend, pe alt port: React + Vite + TypeScript, cu Tailwind CSS, React Router și TanStack Query, histograma desenată în SVG. Aspectul e decis în `docs/DESIGN.md` |
| Configurare | `django-environ`, `.env` în `.gitignore`, `.env.example` în repo |
| Email | Backend de consolă, SMTP Mailtrap opțional |
| Concurență | `threading`, `concurrent.futures`, NumPy |
| ML | Naive Bayes scris de mână, scikit-learn pentru regresia logistică, joblib |
| Verificări | `ruff`, `pytest-django`, GitHub Actions |
| Documentație API | `drf-spectacular` (Swagger), ca frontendul și profesorul să vadă endpointurile |
| Găzduire (la final) | Render: serviciu web pentru Django, Postgres gestionat, site static pentru frontend |

Structura repo-ului, câte o aplicație Django pe zonă, ca să nu lucrați amândoi în aceleași fișiere:

```
backend/
  shieldbank/   setări, urls                                  (Claudiu)
  accounts/     User custom                                   (Claudiu)
  banking/      conturi, tranzacții, transferuri, middleware  (Claudiu)
  risk/         Monte Carlo, benchmark, endpoint              (Dragoș)
  scoring/      trăsături, antrenare, model, endpoint         (Dragoș)
  stress/       race condition, script de încărcare           (Dragoș)
frontend/
  src/api/          cereri cu token, refresh, erori               (Claudiu)
  src/components/   meniul, panoul cu soldul, tranzacțiile        (Claudiu)
  src/pages/        Login, Accounts, History, Transfer            (Claudiu)
  src/pages/        Risk, Score                                   (Dragoș)
docs/
```

## Date

| Tabel | Regula care nu se încalcă |
|---|---|
| `accounts.User` | Se creează înainte de prima migrare. Mutat după, costă mult. |
| `banking.BankAccount` (owner, iban, currency, balance) | `balance >= 0`, impus cu `CheckConstraint` în bază. `DecimalField`, niciodată float. |
| `banking.Transaction` (from_account, to_account, amount, kind, created_at) | `amount > 0`. Suma tuturor soldurilor rămâne aceeași după orice transfer intern. |
| `banking.AuditLog` (ip, user, method, path, status, latency_ms) | Se scrie pentru fiecare cerere către `/api/`. |

Fiecare endpoint verifică cine întreabă. Contul altcuiva răspunde cu 404.

## Workflow

Fiecare are câte un pachet complet: backend, pagina din frontend și testele pentru partea lui. Claudiu face fundația pe care stă tot restul și deploy-ul. Dragoș face cele trei module de calcul și prezentarea.

### Împreună, la început

**Pasul 0.** Stabiliți tabelele de mai sus și forma JSON pentru: login, `GET /api/me/` (user + conturi + tranzacții), `POST /api/transfers/`, `GET /api/risk/var/`, `GET /api/credit-score/`. Le scriem în `docs/ARCHITECTURE.md`. De aici fiecare poate lucra fără să-l aștepte pe celălalt.

### Claudiu: Core Banking & Security

**Pasul 1. Scheletul.** (gata) Proiect Django în `backend/`, Postgres din `docker compose`, `.env` și `.env.example`, `accounts.User` custom **înainte de primul `migrate`**, CI cu ruff și pytest. Adaugi de la început aplicațiile goale `risk`, `scoring` și `stress`, ca Dragoș să aibă unde lucra.
Gata când: dintr-o clonă curată, `docker compose up` și `migrate` merg, iar CI e verde.

➜ **Sincronizare 1:** Dragoș face pull și lucrează în aplicațiile lui.

**Pasul 2. Modelele și datele inițiale.** (gata) `BankAccount` și `Transaction` cu constrângeri, pagini în admin, comanda `seed` cu 5 clienți credibili (nume românești, IBAN `RO…`, RON, câteva luni de tranzacții).
Gata când: `python manage.py seed` golește și reumple baza.

**Pasul 3. API-ul relațional.** (gata) Serializere imbricate User → conturi → tranzacții, `GET /api/me/`, login, refresh și logout cu JWT, paginare pe tranzacții, Swagger.
Gata când: Ana își vede doar conturile ei, iar testul pentru contul altcuiva primește 404.

**Pasul 4. Transferul atomic.** (gata) `banking/services.py` cu `transfer()` și `withdraw()`: `transaction.atomic` + `select_for_update`, conturile blocate în ordinea id-ului ca să nu apară deadlock, validări. Endpoint `POST /api/transfers/`.
Gata când: testele trec pentru fonduri insuficiente (400) și sumă negativă (400), iar suma soldurilor rămâne constantă.

➜ **Sincronizare 2:** îi dai lui Dragoș `withdraw()` pentru testul de stres pe bază de date.

**Pasul 5. Alerta pe email.** (gata) Peste pragul `LARGE_TRANSFER_THRESHOLD` din `.env` se trimite un email, cu `transaction.on_commit`, pe un `threading.Thread`, ca transferul să nu aștepte după email.
Gata când: transferul de 6.000 RON afișează emailul în consolă.

**Pasul 6. Middleware.** (gata) `AuditMiddleware` (ip, user, metodă, cale, status, latență, header `X-Response-Time`) și `RateLimitMiddleware` (fereastră glisantă per IP, răspuns 429 cu `Retry-After`, limita din `.env`), cu limită separată și mai mică pentru login.
Gata când: testul arată că cererea peste limită primește 429 și că fiecare cerere apare în `AuditLog`.

**Pasul 7. CORS și frontendul de bază.** (gata: CORS din `CORS_ALLOWED_ORIGINS`, cu `Retry-After` și `X-Response-Time` citibile din browser; frontendul React are login, conturi, istoric, transfer, risc și scor, plus testele de formatare și jobul `frontend` din CI) `django-cors-headers` doar pentru originea frontendului. În `frontend/`, aplicația React cu Vite, cu culorile și fonturile din `docs/DESIGN.md` puse în tema Tailwind: clientul de API din `src/api/` (cereri cu `Authorization: Bearer`, refresh când expiră tokenul, tratarea erorilor), meniul comun, paginile de login, conturi, istoric și transfer, cu stări de încărcare, gol și eroare.
Gata când: din browser te poți loga, îți vezi conturile și faci un transfer.

➜ **Sincronizare 3:** Dragoș folosește clientul de API și componentele comune pentru paginile lui.

**Pasul 8. Securizare și deploy.** (securizarea și `render.yaml` gata, `check --deploy` curat. Rămâne: în Render, New → Blueprint; completezi `CORS_ALLOWED_ORIGINS` și `ADMIN_URL` (o cale greu de ghicit, terminată cu `/`); seed-ul de pe laptop cu adresa externă a bazei citită cu `read -s`, nu scrisă în comandă. Apoi verifici `TRUSTED_PROXY_HOPS`: trimiți o cerere cu header-ul `X-Forwarded-For: 1.2.3.4` și te uiți în audit: IP-ul tău real înseamnă corect, `1.2.3.4` înseamnă prea mare (scazi 1), un IP Render sau Cloudflare înseamnă prea mic (crești 1).) `DEBUG=False`, `SECRET_KEY` doar din mediu, fără valoare implicită, `ALLOWED_HOSTS`, HTTPS, CORS doar pentru adresa frontendului de pe Render, IP-ul real luat corect din spatele proxy-ului pentru rate limiting (se schimbă doar `client_ip()` din `audit/middleware.py`), gunicorn cu un singur proces și mai multe fire, pentru că limitatorul ține cererile în memoria procesului, parole noi pentru utilizatorii din seed și pentru admin. Apoi deploy pe Render, `migrate` și `seed` pe baza de acolo.
Gata când: `python manage.py check --deploy` nu mai dă avertismente și aplicația merge de la adresa publică.

**Pasul 9. README.** (gata, fără adresa publică) Ce face aplicația, cum rulezi local, cum faci seed, adresa publică, ce e simulat.

**Extra.** O pagină de audit în frontend: ultimele cereri, latența și IP-urile blocate.

### Dragoș: Concurrency, Monte Carlo & ML

**Pasul 1. Race condition în memorie.** `stress/race_memory.py`: un cont în memorie, 50 de fire pornite deodată cu `threading.Barrier`, retragere „citește, așteaptă puțin, scrie”. Varianta fără lock și varianta cu `threading.Lock`, rulate de câte 10 ori.
Gata când: fără lock soldul iese greșit, cu lock iese corect la toate rulările.

**Pasul 2. Motorul Monte Carlo și benchmark-ul.** `risk/montecarlo.py`: funcție pură `simulate_chunk(n, seed, portfolio)` cu randamentele pe 30 de zile ale conturilor de economii și investiții, VaR 95%/99% și CVaR. Simulările se împart în bucăți pe `ProcessPoolExecutor`, cu semințe din `numpy.random.SeedSequence.spawn`. Comanda `benchmark_var` rulează 100.000 de simulări cu 1, 2, 4 și `os.cpu_count()` procese și salvează timpul, speedup-ul și eficiența în JSON.
Gata când: același seed dă același VaR, VaR 99% ≥ VaR 95%, iar tabelul are cifre reale, măsurate pe laptop.

**Pasul 3. Endpointul și pagina de risc.** `GET /api/risk/var/?simulations=100000` pentru portofoliul clientului logat, cu plafon de simulări, distribuția pierderilor și rezultatul benchmark-ului. Pagina `/risc` din frontend: butonul „Rulează simularea”, VaR 95% și 99%, histograma și tabelul de speedup.
Gata când: pagina de risc merge din browser și arată doar conturile clientului logat.

**Pasul 4. Credit scoring.** În `scoring/`: trăsături din istoric (venit lunar mediu, raport cheltuieli/venit, volatilitatea soldului, zile cu sold sub 100 RON, vechimea contului), un generator de date sintetice etichetate, Naive Bayes gaussian scris de mână (`fit`, `predict`, probabilitatea a priori, media și varianța pe clasă), comparat cu regresia logistică din scikit-learn; acuratețe, matrice de confuzie și F1 pe setul de test, ca în laboratorul 6; modelul ales salvat cu joblib. Comanda `train_scoring`.
Gata când: comanda afișează comparația celor două modele și salvează modelul mai bun.

**Pasul 5. Endpointul și pagina de scor.** `GET /api/credit-score/` cu scor 0–100, decizie și cele 3 trăsături care au tras scorul cel mai mult în sus sau în jos. Pagina `/scor` din frontend le arată pe toate, cu motivele scrise în română.
Gata când: pagina de scor arată scorul Anei din browser.

**Pasul 6. Race condition pe bază de date.** Comanda `race_db`: resetează soldul și pornește 50 de fire. Varianta nesigură citește soldul, scade în Python și salvează, fără lock și fără `F()`. Varianta sigură folosește `withdraw()` cu `select_for_update`. Fiecare fir își închide conexiunea. Raport: sold așteptat, sold obținut, retrageri pierdute.
Gata când: pe Postgres, fără protecție soldul diferă, cu protecție e exact.

**Pasul 7. Scriptul de încărcare.** `stress/load_test.py`: trimite 100 de cereri spre API cu `ThreadPoolExecutor` și numără răspunsurile 200 și 429, cu latența medie.
Gata când: arată limita din `.env` respectată exact și se poate rula și pe adresa publică.

**Pasul 8. Prezentarea.** Slide-urile în `docs/PITCH.md`, cu cifrele reale din benchmark, din testul de stres și din scoring, plus întrebările probabile cu răspunsuri scurte.

**Extra.** Detectarea anomaliilor pe tranzacții cu `IsolationForest` (marcaj „suspect” în istoric) și o rețea neuronală mică (`MLPClassifier`) ca al treilea model în comparație.

### Împreună, la final

1. Treceți prin toată aplicația după un `seed` proaspăt, local și pe adresa publică, și reparați ce se rupe.
2. Tag `v1.0` pe `main`; după el, doar reparații.
3. Repetați prezentarea de trei ori, cu cronometru, sub 15 minute.

## Reguli de lucru

- `main` rulează mereu. Fiecare are o singură ramură, `Claudiu` și `Dragos`, din care face merge în `main` când trec testele. După merge, ramura se aduce la zi cu `git pull origin main` și se lucrează mai departe pe ea.
- Testele pentru un pas se scriu odată cu pasul. Un pas nu e gata până nu trece în CI.
- Înainte de merge, cine a scris pasul îi explică celuilalt în două minute ce face codul. Dacă nu poate explica o parte scrisă cu AI, o rescrie până o înțelege.
- Claudiu deține `settings.py` și `urls.py` din proiect. Dragoș îi cere lui Claudiu să adauge o setare sau o rută.
- Fiecare face commit cu numele lui.
- Nicio parolă, cheie sau adresă de bază de date în cod, teste, README, docs sau mesaje de commit. Valorile stau doar în `backend/.env` (care nu intră în git) și în setările Render; în fișiere se scrie doar numele variabilei.
- Dacă timpul nu ajunge, renunțăm întâi la pașii „Extra”, apoi la deploy (prezentăm local), apoi la paginile de risc și scor din frontend (le arătăm din Swagger). Django, testul de stres și scoringul nu se taie.

## Riscuri

| Risc | Plan B |
|---|---|
| Rulăm pe SQLite din greșeală și testul „sigur” trece și fără protecție | Postgres din Pasul 1. Dacă Docker nu merge, Postgres instalat local |
| Race condition-ul nu apare din cauza GIL | `Barrier` ca firele să pornească împreună, pauză scurtă între citire și scriere, mai multe rulări |
| Speedup mic | Bucăți mai mari, cel mult câte procese are laptopul; arătăm cifra reală și explicăm costul pornirii proceselor |
| Serverul de pe Render are un singur nucleu, deci speedup-ul de acolo nu spune nimic | Pagina arată benchmark-ul salvat de pe laptop și spune pe ce mașină a rulat |
| `ProcessPoolExecutor` dă erori în serverul Django | Funcții la nivel de modul; endpointul citește ultimul rezultat salvat, iar benchmark-ul rulează din comandă |
| `accounts.User` adăugat după prima migrare | Îl facem primul. Dacă tot se întâmplă, ștergem baza (nu avem date reale) |
| Planul gratuit Render pune serverul în pauză și prima cerere durează | Deschidem aplicația cu zece minute înainte; versiunea locală rămâne pornită |
| Wifi sau proiector în ziua prezentării | Totul rulează și local |
