# Plan: ShieldBank

ShieldBank este nucleul unei bănci digitale mici. Face transferuri corecte chiar și când 50 de cereri lovesc același cont deodată, estimează cu Monte Carlo cât poate pierde un client în 30 de zile și îi dă un scor de eligibilitate pentru credit.

„VaultCore” este titlul temei din lista cursului. În cod și în prezentare folosim un singur nume: ShieldBank.

## Termen și condiții

- **Deadline:** mâine, 14 decembrie 2026, ora 6.
- **Prezentare:** 10–15 minute, în română, cu demo live. Interfața aplicației e tot în română.
- **AI:** cursul permite folosirea AI, cu condiția să înțelegem ce facem. Fiecare trebuie să poată explica fiecare linie din zona lui.
- **Găzduire:** aplicația ajunge online, dar abia la final, după ce o securizăm. Până atunci rulează doar local.
- **Echipa:** Claudiu (Core Banking & Security) și Dragoș (Concurrency, Monte Carlo & ML).

## Cerințele cursului și unde le arătăm

| Cerință | Unde e în cod | Ce se vede în demo |
|---|---|---|
| **Django** | `accounts.User` custom, DRF cu serializere imbricate User → BankAccount → Transaction, middleware de audit și rate limiting, CORS, alerte pe email | Login, conturi cu tranzacții, un transfer, un 429 când bombardăm API-ul |
| **Multithreading** | Testul de stres cu 50 de fire pe același cont, `threading.Lock` în varianta sigură, emailul de alertă trimis pe un fir separat, scriptul de încărcare care atacă API-ul din mai multe fire | Aceeași rulare de două ori: fără sincronizare soldul iese greșit, cu lock și `select_for_update` iese exact |
| **ML** | Credit scoring cu scikit-learn: Logistic Regression comparată cu Naive Bayes, pe trăsături din istoricul de tranzacții | Scorul clientului, decizia și motivele care au contat |
| Multiprocessing (din curs) | Motorul Monte Carlo cu `ProcessPoolExecutor`, 100.000 de simulări, VaR 95% și 99% | Tabelul de speedup: 1, 2, 4 și N procese față de un singur nucleu |

Primele trei sunt obligatorii și au prioritate față de orice altceva.

## Ce arătăm în demo

1. Login în frontend ca un client din seed („Ana Popescu”) și conturile ei, cu tranzacțiile imbricate.
2. Transfer de 6.000 RON. Apare în istoric și, pentru că trece pragul din `.env`, pleacă alerta pe email.
3. Testul de stres: 50 de retrageri simultane, întâi fără protecție (sold greșit), apoi cu protecție (sold exact).
4. Pagina de risc: 100.000 de simulări, VaR 95% și 99% pe 30 de zile, histograma pierderilor și tabelul de speedup.
5. Scorul de credit: 0–100, eligibil sau nu, și cele 3 trăsături care au contat cel mai mult.
6. Rate limiting: scriptul de încărcare trimite 100 de cereri din mai multe fire, ultimele primesc 429, iar logul de audit arată latența fiecăreia.

Spunem deschis ce e simulat: clienții sunt generați, datele de antrenare pentru scoring sunt sintetice, emailurile ajung în consolă sau în Mailtrap.

**Nu facem:** plăți reale, KYC, aplicație de mobil, resetare parolă.

## Stack

| Parte | Alegere |
|---|---|
| Server | Django 5 + Django REST Framework |
| Bază de date | PostgreSQL în Docker. Pe SQLite `select_for_update` e ignorat și demo-ul de concurență n-ar dovedi nimic |
| Login | Autentificarea Django, sesiune în cookie httpOnly + CSRF |
| Frontend | Separat de backend, pe alt port: HTML + JS, cu Chart.js pentru grafice. Cu deadline mâine, fără React |
| Configurare | `django-environ`, `.env` în `.gitignore`, `.env.example` în repo |
| Email | Backend de consolă, SMTP Mailtrap opțional |
| Concurență | `threading`, `concurrent.futures`, NumPy |
| ML | scikit-learn, pandas, joblib |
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
  index.html, api.js, login, conturi, transfer                (Claudiu)
  risk.html, score.html                                       (Dragoș)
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

**Pasul 1. Scheletul.** Proiect Django în `backend/`, Postgres din `docker compose`, `.env` și `.env.example`, `accounts.User` custom **înainte de primul `migrate`**, CI cu ruff și pytest. Adaugi de la început aplicațiile goale `risk`, `scoring` și `stress`, ca Dragoș să aibă unde lucra.
Gata când: dintr-o clonă curată, `docker compose up` și `migrate` merg, iar CI e verde.

➜ **Sincronizare 1:** Dragoș face pull și lucrează în aplicațiile lui.

**Pasul 2. Modelele și datele de demo.** `BankAccount` și `Transaction` cu constrângeri, pagini în admin, comanda `seed` cu 5 clienți credibili (nume românești, IBAN `RO…`, RON, câteva luni de tranzacții).
Gata când: `python manage.py seed` golește și reumple baza.

**Pasul 3. API-ul relațional.** Serializere imbricate User → conturi → tranzacții, `GET /api/me/`, login și logout cu sesiune, paginare pe tranzacții, Swagger.
Gata când: Ana își vede doar conturile ei, iar testul pentru contul altcuiva primește 404.

**Pasul 4. Transferul atomic.** `banking/services.py` cu `transfer()` și `withdraw()`: `transaction.atomic` + `select_for_update`, conturile blocate în ordinea id-ului ca să nu apară deadlock, validări. Endpoint `POST /api/transfers/`.
Gata când: testele trec pentru fonduri insuficiente (400) și sumă negativă (400), iar suma soldurilor rămâne constantă.

➜ **Sincronizare 2:** îi dai lui Dragoș `withdraw()` pentru testul de stres pe bază de date.

**Pasul 5. Alerta pe email.** Peste pragul `LARGE_TRANSFER_THRESHOLD` din `.env` se trimite un email, cu `transaction.on_commit`, pe un `threading.Thread`, ca transferul să nu aștepte după email.
Gata când: transferul de 6.000 RON afișează emailul în consolă.

**Pasul 6. Middleware.** `AuditMiddleware` (ip, user, metodă, cale, status, latență, header `X-Response-Time`) și `RateLimitMiddleware` (fereastră glisantă per IP, răspuns 429 cu `Retry-After`, limita din `.env`).
Gata când: testul arată că cererea peste limită primește 429 și că fiecare cerere apare în `AuditLog`.

**Pasul 7. CORS și frontendul de bază.** `django-cors-headers` doar pentru originea frontendului, cookie-uri cu `credentials`. În `frontend/`: `api.js` (cereri cu cookie și CSRF, tratarea erorilor), meniul comun, paginile de login, conturi și transfer, cu stări de încărcare, gol și eroare.
Gata când: pașii 1 și 2 din demo se fac din browser.

➜ **Sincronizare 3:** Dragoș folosește `api.js` și meniul pentru paginile lui.

**Pasul 8. Securizare și deploy.** `DEBUG=False`, `SECRET_KEY` doar din mediu, fără valoare implicită, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, cookie-uri `Secure`, HTTPS, CORS doar pentru adresa frontendului de pe Render, IP-ul real luat corect din spatele proxy-ului pentru rate limiting, parole noi pentru utilizatorii de demo și admin. Apoi deploy pe Render, `migrate` și `seed` pe baza de acolo.
Gata când: `python manage.py check --deploy` nu mai dă avertismente și demo-ul merge de la adresa publică.

**Pasul 9. README.** Ce face aplicația, cum rulezi local, cum faci seed, adresa publică, ce e simulat.

**Extra.** O pagină de audit în frontend: ultimele cereri, latența și IP-urile blocate.

### Dragoș: Concurrency, Monte Carlo & ML

**Pasul 1. Race condition în memorie.** `stress/race_memory.py`: un cont în memorie, 50 de fire pornite deodată cu `threading.Barrier`, retragere „citește, așteaptă puțin, scrie”. Varianta fără lock și varianta cu `threading.Lock`, rulate de câte 10 ori.
Gata când: fără lock soldul iese greșit, cu lock iese corect la toate rulările.

**Pasul 2. Motorul Monte Carlo și benchmark-ul.** `risk/montecarlo.py`: funcție pură `simulate_chunk(n, seed, portfolio)` cu randamentele pe 30 de zile ale conturilor de economii și investiții, VaR 95%/99% și CVaR. Simulările se împart în bucăți pe `ProcessPoolExecutor`, cu semințe din `numpy.random.SeedSequence.spawn`. Comanda `benchmark_var` rulează 100.000 de simulări cu 1, 2, 4 și `os.cpu_count()` procese și salvează timpul, speedup-ul și eficiența în JSON.
Gata când: același seed dă același VaR, VaR 99% ≥ VaR 95%, iar tabelul are cifre reale de pe laptopul de demo.

**Pasul 3. Endpointul și pagina de risc.** `GET /api/risk/var/?simulations=100000` pentru portofoliul clientului logat, cu plafon de simulări, distribuția pierderilor și rezultatul benchmark-ului. Pagina `risk.html`: butonul „Rulează simularea”, VaR 95% și 99%, histograma cu Chart.js și tabelul de speedup.
Gata când: pasul 4 din demo se face din browser și răspunde doar pentru conturile proprii.

**Pasul 4. Credit scoring.** În `scoring/`: trăsături din istoric (venit lunar mediu, raport cheltuieli/venit, volatilitatea soldului, zile cu sold sub 100 RON, vechimea contului), un generator de date sintetice etichetate, antrenare Logistic Regression și Gaussian Naive Bayes, acuratețe și ROC AUC pe set de test, model salvat cu joblib. Comanda `train_scoring`.
Gata când: comanda afișează comparația celor două modele și salvează modelul mai bun.

**Pasul 5. Endpointul și pagina de scor.** `GET /api/credit-score/` cu scor 0–100, decizie și top 3 motive din coeficienții modelului. Pagina `score.html` le arată pe toate, cu motivele scrise în română.
Gata când: pasul 5 din demo se face din browser pentru Ana.

**Pasul 6. Race condition pe bază de date.** Comanda `race_db`: resetează soldul și pornește 50 de fire. Varianta nesigură citește soldul, scade în Python și salvează, fără lock și fără `F()`. Varianta sigură folosește `withdraw()` cu `select_for_update`. Fiecare fir își închide conexiunea. Raport: sold așteptat, sold obținut, retrageri pierdute.
Gata când: pe Postgres, fără protecție soldul diferă, cu protecție e exact.

**Pasul 7. Scriptul de încărcare.** `stress/load_test.py`: trimite 100 de cereri spre API cu `ThreadPoolExecutor` și numără răspunsurile 200 și 429, cu latența medie.
Gata când: arată limita din `.env` respectată exact și se poate rula și pe adresa publică.

**Pasul 8. Prezentarea.** Slide-urile și scriptul demo-ului în `docs/PITCH.md`, cu cifrele reale din benchmark, din testul de stres și din scoring, plus întrebările probabile cu răspunsuri scurte.

**Extra.** Detectarea anomaliilor pe tranzacții cu `IsolationForest` (marcaj „suspect” în istoric) și o rețea neuronală mică (`MLPClassifier`) ca al treilea model în comparație.

### Împreună, la final

1. Rulați demo-ul cap-coadă după un `seed` proaspăt, local și pe adresa publică, și reparați ce se rupe.
2. Înregistrați un video de rezervă cu tot demo-ul.
3. Tag `v1.0` pe `main`; după el, doar reparații.
4. Repetați prezentarea de trei ori, cu cronometru, sub 15 minute.

## Prezentarea (10–15 minute)

| Cine | Ce spune | Ce arată |
|---|---|---|
| Claudiu | Problema, arhitectura (o diagramă), securitatea | Demo pașii 1, 2 și 6: login, transfer cu alertă, rate limiting și audit |
| Dragoș | Concurența, Monte Carlo, ML | Demo pașii 3, 4 și 5: testul de stres, VaR cu speedup, scorul de credit |
| Amândoi | Ce e simulat, ce am face mai departe | Întrebări |

Fiecare exersează și răspunsurile pentru zona celuilalt, în caz că profesorul întreabă pe cine nu trebuie.

## Reguli de lucru

- `main` rulează mereu. Lucrați pe ramuri scurte (`claudiu/transfers`, `dragos/montecarlo`) și faceți merge când trec testele.
- Testele pentru un pas se scriu odată cu pasul. Un pas nu e gata până nu trece în CI.
- Înainte de merge, cine a scris pasul îi explică celuilalt în două minute ce face codul. Dacă nu poate explica o parte scrisă cu AI, o rescrie până o înțelege.
- Claudiu deține `settings.py` și `urls.py` din proiect. Dragoș îi cere lui Claudiu să adauge o setare sau o rută.
- Fiecare face commit cu numele lui.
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
| Planul gratuit Render pune serverul în pauză și prima cerere durează | Deschidem aplicația cu zece minute înainte; demo-ul local rămâne pregătit |
| Wifi sau proiector în ziua prezentării | Totul rulează local, video de rezervă pe stick |
