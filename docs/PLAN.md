# Plan: ShieldBank

ShieldBank este nucleul unei bănci digitale mici. Face transferuri corecte chiar și când 50 de cereri lovesc același cont deodată, estimează cu Monte Carlo cât poate pierde un client în 30 de zile și îi dă un scor de eligibilitate pentru credit.

Etapa 1 (prototipul) e gata, salvată cu tag-ul `v1.0-prototip` și publicată pe Render. Etapa 2, cu carduri, beneficiari și credit, e mai jos.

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

## Etapa 2: carduri, beneficiari și credit

Etapa 1 e prototipul descris mai sus. E salvată cu tag-ul `v1.0-prototip` și rulează pe Render. Etapa 2 adaugă trei lucruri pe care le are orice aplicație de bancă: cardurile, beneficiarii salvați și creditul. Claudiu face cardurile și transferurile, care țin de partea lui de core banking. Dragoș face creditul, pentru că se sprijină pe scorul lui.

### Ce vede clientul

1. Pe pagina Conturi vede cardul contului ales, deasupra soldului total. Apasă pe card și ajunge pe pagina Carduri.
2. Pe Carduri, numărul cardului e ascuns. După ce își scrie parola, vede numărul complet, expirarea și CVV-ul timp de 30 de secunde. Poate bloca și debloca cardul și poate simula o plată la un comerciant.
3. La Transfer alege un beneficiar salvat sau apasă „Repetă” la o plată recentă. Formularul se completează singur și trece tot prin pasul de confirmare.
4. Pe pagina Credit (fostul Scor de credit) își vede scorul. Dacă e eligibil, alege suma și numărul de luni și vede dobânda, rata lunară și totalul de plată.
5. Cere creditul. Banii apar în contul curent, iar pagina arată graficul de rate, cât mai are de plătit și butonul „Plătește rata”.
6. Cere un card de credit, cu limita dată de scor. Plătește cu el și îi rambursează datoria din contul curent.

Ce e simulat: plata cu cardul (comerciantul și suma le alegi în aplicație, nu există terminal), trecerea timpului la credit (rata următoare se plătește când apeși butonul) și numerele de card (le generăm noi, sunt valide după algoritmul Luhn, dar nu merg în afara aplicației). Dobânzile și limitele sunt valorile aplicației, nu oferte reale, și pagina spune asta.

**Nu facem:** PIN, 3-D Secure, card fizic, transferuri către alte bănci, schimb valutar, penalități de întârziere, dobândă care crește cu trecerea timpului, contract de credit.

Seed-ul rămâne cum e. Cardurile, beneficiarii și creditele se creează din aplicație.

### Legătura cu cursul

| Cerință | Ce adaugă etapa 2 |
|---|---|
| **Django** | Relații noi: un card pe cont (1:1), un credit cu ratele lui (1:N), beneficiarii fiecărui client. Reguli puse în bază cu constrângeri: un card pe cont, un singur credit activ pe client, contul de credit nu trece de limită. Acordarea creditului și plata ratei sunt tranzacții atomice cu `select_for_update`. |
| **Multithreading** | Teste cu fire pornite deodată: două cereri de credit simultane dau un singur credit, iar plățile simultane cu același card nu trec de sold. |
| **ML** | Scorul decide dacă primești credit, ce dobândă ai și ce limită are cardul de credit. Serverul îl recalculează la fiecare cerere, nu se bazează pe ce a văzut pagina. |

### Date noi

| Tabel | Regula care nu se încalcă |
|---|---|
| `cards.Card` (account, network, pan_encrypted, pan_last4, expiry_month, expiry_year, holder_name, status) | Un singur card pe cont. Numărul complet stă doar criptat. CVV-ul nu se salvează nicăieri. |
| `banking.Beneficiary` (owner, name, iban) | Unic pe (owner, iban). Cel mult 50 pe client. IBAN-ul trebuie să existe în bancă. |
| `banking.BankAccount`: tipul nou `credit` și câmpul `credit_limit` | La contul de credit, soldul înseamnă banii disponibili: pornește de la limită și scade când plătești. Datoria e `credit_limit − balance`. Așa `balance >= 0` rămâne adevărat, iar baza mai primește regula `balance <= credit_limit`. |
| `banking.Transaction`: tipurile noi `card_payment`, `loan_disbursement`, `loan_payment` | Constrângerea `accounts_match_kind` se extinde: plata cu cardul și rata au doar contul sursă, banii din credit au doar contul destinație. |
| `loans.Loan` (borrower, account, principal, annual_rate, term_months, monthly_payment, status) | Un singur credit activ pe client, impus cu `UniqueConstraint` cu condiție. |
| `loans.Installment` (loan, number, due_date, principal_part, interest_part, paid_at) | Unic pe (loan, number). Suma principalului din rate e egală cu suma împrumutată. |

### Securitatea cardurilor

- Numărul cardului se criptează în bază cu Fernet (pachetul `cryptography`), cu cheia `CARD_KEY` din mediu, fără valoare implicită. În clar stau doar ultimele 4 cifre.
- CVV-ul nu se salvează. Se calculează când e cerut, din număr și expirare, cu HMAC și aceeași cheie. Așa lucrează și băncile reale.
- Lista de carduri întoarce doar numărul mascat. Datele complete vin doar de la `POST /api/cards/{id}/reveal/`, care cere parola contului și are aceeași limită de încercări ca login-ul.
- Rețeaua apare pe card ca text („VISA”, „Mastercard”), nu cu siglele oficiale.

### Endpointuri noi

Fiecare cere login și răspunde cu 404 dacă înregistrarea e a altui client. Sumele, dobânzile și limitele le calculează serverul. Clientul trimite doar ce alege.

| Endpoint | Ce face | Cine |
|---|---|---|
| `GET`, `POST /api/cards/` | Cardurile clientului, cu numărul mascat. Emiterea unui card pentru un cont (cont, rețea) | Claudiu |
| `PATCH /api/cards/{id}/` | Blochează sau deblochează cardul | Claudiu |
| `POST /api/cards/{id}/reveal/` | Cu parola, întoarce numărul complet, expirarea și CVV-ul | Claudiu |
| `POST /api/cards/{id}/payments/` | Plata simulată la un comerciant. Refuzată dacă cardul e blocat, expirat sau fără bani | Claudiu |
| `GET`, `POST /api/beneficiaries/` și `PATCH`, `DELETE /api/beneficiaries/{id}/` | Beneficiarii salvați | Claudiu |
| `GET /api/beneficiaries/{id}/payments/` | Ultimele 10 plăți către beneficiar | Claudiu |
| `GET /api/transfers/recent/` | Ultimele 10 transferuri trimise, pentru „Repetă” | Claudiu |
| `GET /api/loans/offer/?amount=&months=` | Oferta: eligibil sau nu, dobânda, rata lunară, totalul, suma maximă | Dragoș |
| `GET`, `POST /api/loans/` | Creditele clientului cu ratele lor. Cererea unui credit (cont, sumă, luni) | Dragoș |
| `POST /api/loans/{id}/pay/` | Plătește următoarea rată din contul legat de credit | Dragoș |
| `POST /api/credit-card/` | Deschide contul de credit cu limita dată de scor și emite cardul | Dragoș |

### Valorile aplicației

Stau în `settings.py`, ca să se schimbe dintr-un singur loc.

| Ce | Valoare |
|---|---|
| Prag de eligibilitate | scor 60 (același ca acum pe pagina de scor) |
| Dobânda pe an | scor 80–100: 9,5%. Scor 60–79: 13,5% |
| Suma creditului | 1.000–50.000 RON, pe 6–60 de luni |
| Plafonul ratei | cel mult 40% din venitul lunar mediu calculat de scoring |
| Limita cardului de credit | scor 80–100: 10.000 RON. Scor 60–79: 3.000 RON |
| Rata lunară | formula ratei constante (anuitate). Ultima rată preia diferența de rotunjire |

### Claudiu: carduri și transferuri

**Pasul 1. Fundația comună.** E primul pas al etapei și se face mic, ca Dragoș să nu aștepte.
- În `banking`: tipul de cont `credit` și `credit_limit`, cu regula `balance <= credit_limit`. Tipurile de tranzacție noi, cu constrângerea extinsă. Funcțiile `credit_account()` și `debit_account()` în `services.py` (bani intrați sau ieșiți dintr-un cont, cu `select_for_update` și verificarea soldului), pe care le folosesc plata cu cardul și creditul. În `transfer()`: din contul de credit nu se fac transferuri, iar în el se poate plăti doar până la limită și doar de către proprietar. `credit_limit` apare în `/api/me/`.
- Aplicațiile goale `cards` și `loans`, adăugate în setări și în `urls.py`. Setarea `CARD_KEY`, trecută în `.env.example` și cu `generateValue` în `render.yaml`.
- În frontend: în meniu apare „Carduri” între Conturi și Transfer, iar „Scor de credit” devine „Credit”. Rutele `/carduri` și `/credit` au pagini goale, iar `/scor` duce la `/credit`.

Gata când: migrările trec, testele vechi trec, iar testele noi arată că din contul de credit nu pleacă transferuri și că un cont de credit nu trece de limită.

➜ **Sincronizare 1:** Dragoș face pull și lucrează în `loans/` și pe pagina Credit.

**Pasul 2. Cardurile de debit.** Modelul `Card`, generatorul de numere (Visa începe cu 4, Mastercard cu 51–55, cifra de control după Luhn), criptarea numărului, calculul CVV-ului și funcția `issue_card(account, network)`. Endpointurile de listă, emitere, blocare și afișare cu parola. Afișarea primește limita de încercări a login-ului în `RateLimitMiddleware`.

Gata când: testele arată că lista nu conține niciodată numărul complet, că parola greșită primește 403, că al doilea card pe același cont e refuzat și că un card al altui client dă 404.

➜ **Sincronizare 2:** Dragoș folosește `issue_card()` pentru cardul de credit.

**Pasul 3. Plata cu cardul.** `POST /api/cards/{id}/payments/` scade banii cu `debit_account()` și scrie o tranzacție `card_payment` cu descrierea „Card •• 1234 · comerciant”. Merge și cu cardul de credit, din banii disponibili.

Gata când: cardul blocat sau expirat e refuzat, iar un test cu fire pornite deodată arată că plățile simultane cu același card nu trec de sold.

**Pasul 4. Pagina Carduri și cardul de pe Conturi.** Întâi secțiunea din `docs/DESIGN.md`: cardul desenat în culorile paletei (`--primary-hover` pentru cardul de debit, cum scrie deja în paletă), cu numele ShieldBank, cipul, numărul în Plex Mono, titularul, expirarea și rețeaua. Apoi componenta `BankCard`, pe care o folosește și Dragoș.
- Pagina Carduri: toate cardurile clientului, afișarea datelor cu parola (30 de secunde, apoi se ascund singure), blocare și deblocare, emiterea unui card pentru un cont care n-are, formularul de plată simulată.
- Conturi: cardul contului ales stă deasupra soldului total și duce la `/carduri?cont=<id>`. Dacă contul n-are card, în locul lui apare „Emite un card pentru contul ăsta”. Contul de credit nu intră în soldul total.

Gata când: pagina merge la 1280 și la 390 de pixeli și cu tastatura.

**Pasul 5. Beneficiarii.** Modelul, endpointurile și verificările din tabel. Pe pagina Transfer: lista beneficiarilor, din care alegi cu un clic, plus „Salvează beneficiarul” după un transfer reușit către un IBAN nou, redenumire și ștergere.

Gata când: testele arată că beneficiarul altui client dă 404, că același IBAN nu se salvează de două ori și că al 51-lea e refuzat.

**Pasul 6. Plățile anterioare și „Repetă tranzacția”.** `GET /api/transfers/recent/` și plățile pe beneficiar. Pe pagina Transfer apare lista „Plăți recente”, cu butonul „Repetă” la fiecare plată. În panoul de detalii al unui transfer trimis apare „Repetă tranzacția”. Repetarea doar completează formularul. Plata trece prin confirmare și prin `POST /api/transfers/`, care verifică totul din nou, deci nu apare un endpoint nou de plată.

La beneficiar, plățile anterioare se deschid cu un buton vizibil, nu doar ținând apăsat. Ținutul apăsat nu se vede, nu merge cu mouse-ul sau cu tastatura și poate fi adăugat peste buton la „Extra”.

**Pasul 7. Deploy.** `CARD_KEY` pe Render, verificarea fluxului de carduri pe adresa publică, endpointurile și tabelele noi în `docs/ARCHITECTURE.md`, README-ul la zi.

**Extra.** Limită zilnică pe card. Alertă pe email la plată cu cardul peste prag, cu funcția de alertă care există deja. Ținut apăsat pe telefon pentru plățile anterioare.

### Dragoș: credit

**Pasul 1. Calculul creditului.** Poate începe imediat, fără să aștepte Sincronizarea 1. `loans/calculator.py`, cu funcții pure pe `Decimal`, fără bază de date: dobânda după scor, rata lunară cu formula ratei constante, graficul de rate (principal, dobândă, sold rămas), suma maximă după plafonul de 40% din venit.

Gata când: testele arată că suma principalului din rate e exact suma împrumutată, că ultima rată preia rotunjirea și că un exemplu calculat de mână iese la fel.

**Pasul 2. Modelele și oferta.** După Sincronizarea 1: `Loan` și `Installment` cu constrângerile din tabel. `GET /api/loans/offer/` calculează scorul pe server, apoi întoarce eligibilitatea, dobânda, rata, totalul și suma maximă.

**Pasul 3. Acordarea creditului.** `POST /api/loans/`, totul într-o tranzacție atomică: verifică din nou eligibilitatea, creează creditul și ratele, pune banii în contul curent cu `credit_account()` și tipul `loan_disbursement`. Al doilea credit activ e refuzat cu 409.

Gata când: un test cu fire pornite deodată arată că două cereri simultane dau un singur credit.

**Pasul 4. Plata ratelor.** `POST /api/loans/{id}/pay/` blochează creditul cu `select_for_update`, ia prima rată neplătită și scade banii cu `debit_account()` și tipul `loan_payment`. După ultima rată, creditul devine plătit. `GET /api/loans/` întoarce cât mai e de plătit, dobânda plătită și cea rămasă și următoarea rată.

Gata când: testele arată că nicio rată nu se plătește de două ori, nici cu cereri simultane, și că fără bani în cont rata e refuzată.

**Pasul 5. Scoringul și riscul țin cont de noutăți.** Banii primiți din credit nu intră în venitul folosit de scor. Conturile de credit nu intră în trăsăturile de sold și nici în portofoliul simulat la risc. Apoi se reantrenează modelul cu `train_scoring`.

Gata când: un test arată că scorul nu crește după ce clientul ia un credit.

**Pasul 6. Cardul de credit.** După Sincronizarea 2: `POST /api/credit-card/` verifică eligibilitatea, deschide contul de credit cu limita după scor și emite cardul cu `issue_card()`. Datoria se plătește cu un transfer obișnuit din contul curent în contul de credit.

Gata când: clientul neeligibil e refuzat, iar al doilea card de credit e refuzat.

**Pasul 7. Pagina Credit.** Întâi secțiunea din `docs/DESIGN.md`. Pagina are trei părți:
- scorul, cum e acum;
- creditul: simulatorul (sumă și luni, cu oferta de la server), confirmarea, apoi pentru creditul activ suma rămasă, următoarea rată, graficul de rate și „Plătește rata”;
- cardul de credit: „Cere card de credit” cu limita, sau cardul existent cu datoria și butonul „Plătește datoria”, care deschide Transferul completat.

Tipurile și cererile stau în `src/api/credit.ts`. Cardul se desenează cu `BankCard`.

**Extra.** Rambursarea anticipată a creditului.

### Împreună, la final

1. Treceți prin tot fluxul de mai sus, local și pe Render, cu un client nou.
2. Tag `v2.0` pe `main`.

### Dacă nu ajunge timpul

Tăiem în ordinea asta: pașii „Extra”, plățile anterioare pe beneficiar (rămân plățile recente), cardul de credit, plata simulată cu cardul. Nu se taie: emiterea și afișarea cardului, beneficiarii, creditul cu rate.

### Riscuri

| Risc | Plan B |
|---|---|
| Migrări făcute în paralel în `banking` se ciocnesc | În `banking` face migrări doar Claudiu |
| Creditul se acordă după un scor vechi | Serverul recalculează scorul la `POST`, nu se bazează pe ofertă |
| Rotunjirile fac ca ratele să nu dea exact suma împrumutată | Ultima rată preia diferența, iar un test adună ratele |
| Banii din credit cresc scorul, pentru că apar ca venit | Pasul 5 al lui Dragoș îi scoate din venit |
| `CARD_KEY` se pierde sau se schimbă și numerele criptate nu mai pot fi citite | Cheia se generează o dată pe Render și stă în `.env` local. Fără ea, cardurile se emit din nou (nu sunt carduri reale) |
| Render publică orice merge în `main` | În `main` intră doar pași terminați și testați. `v1.0-prototip` rămâne punct de întoarcere |

## Reguli de lucru

- `main` rulează mereu. Fiecare are o singură ramură, `Claudiu` și `Dragos`, din care face merge în `main` când trec testele. După merge, ramura se aduce la zi cu `git pull origin main` și se lucrează mai departe pe ea.
- Testele pentru un pas se scriu odată cu pasul. Un pas nu e gata până nu trece în CI.
- Înainte de merge, cine a scris pasul îi explică celuilalt în două minute ce face codul. Dacă nu poate explica o parte scrisă cu AI, o rescrie până o înțelege.
- Claudiu deține `settings.py` și `urls.py` din proiect. Dragoș îi cere lui Claudiu să adauge o setare sau o rută.
- Într-o aplicație Django face migrări un singur om: în `banking` și `cards` Claudiu, în `loans` Dragoș. Dragoș cere schimbările din `banking` lui Claudiu.
- În frontend, fișierele comune (`AppLayout.tsx`, `main.tsx`, `api/types.ts`, `api/queries.ts`) le schimbă Claudiu. Dragoș își ține codul în `src/api/credit.ts`, `src/pages/CreditPage.tsx` și `src/components/credit/`.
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
