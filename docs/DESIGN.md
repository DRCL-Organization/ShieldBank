# Designul ShieldBank

Aici sunt deciziile de aspect pentru tot frontendul: login, conturi, carduri, transfer, risc și credit. Culorile, fonturile și mărimile se iau doar de aici. Dacă ai nevoie de ceva ce nu e în fișierul ăsta, îl adaugi întâi aici.

## Cum îl construim

| Parte | Alegere | De ce |
|---|---|---|
| Aplicația | React + Vite + TypeScript, în `frontend/` | O singură aplicație pentru toate paginile, cu meniul, stările și formatarea banilor scrise o dată |
| Stil | Tailwind CSS, cu culorile, mărimile și colțurile din fișierul ăsta puse ca variabile în tema lui | Componentele pot folosi doar valorile de aici |
| Rute | React Router: `/login`, `/conturi`, `/conturi/:id/istoric`, `/carduri`, `/transfer`, `/risc`, `/credit` (`/scor` duce aici), `/audit` | Refresh-ul și butonul înapoi merg pe orice pagină |
| Date de la API | TanStack Query | Încărcarea, eroarea și reîncărcarea după un transfer vin gata făcute |
| Panoul de detalii | Elementul `<dialog>` din browser, deschis cu `showModal()` | Focusul rămâne în panou, Escape îl închide, iar restul paginii nu mai poate fi atins. Fără bibliotecă în plus |
| Histograma | SVG desenat de noi, în `LossHistogram.tsx` | Sunt doar 24 de bare și două linii. Desenate direct, arată exact ca în fișierul ăsta și nu au nevoie de stiluri inline, pe care CSP-ul le blochează |
| Fonturi | Pachetele `@fontsource` pentru IBM Plex Sans și Mono | Fonturile intră în build și merg și fără internet |
| Animații | Tranziții CSS | Sunt doar trei mișcări, nu e nevoie de o bibliotecă |

Serverul de dezvoltare rulează pe portul `5500`, cel din `CORS_ALLOWED_ORIGINS`. Pe Render, frontendul e un site static: se construiește cu `npm ci && npm run build`, se publică folderul `dist`, iar orice adresă se rescrie spre `index.html`, ca rutele să meargă și la refresh.

## Subiect

- **Ce e și cine îl folosește:** internet banking pentru un client care își verifică soldul, face un transfer și se uită la riscul și la scorul lui.
- **Ce face primul ecran:** după login, clientul vede cât are în total, cum se împart banii pe conturi și ce s-a mișcat în ultimele zile.
- **De unde vine aspectul:** extrasul de cont tipărit al unei bănci private elvețiene. Linii subțiri, cifre aliniate la dreapta, IBAN-ul grupat câte 4 caractere, negru pe alb. Cardul bancar din carbon dă singura suprafață închisă la culoare.
- **Cum trebuie să se simtă:** sobru, precis, liniștit. **Nu** trebuie să pară o aplicație de crypto sau un dashboard de startup.
- **Elementul memorabil:** panoul negru cu soldul total, cu cifra foarte mare și zecimalele mai mici, în gri. Restul paginii rămâne alb și liniștit.

## Culoare

Paleta 04, Monocrom & Argintiu. Nicio altă culoare în afară de cele de aici.

| Rol | Variabilă CSS | Valoare | Unde se folosește |
|---|---|---|---|
| Fundalul paginii | `--canvas` | `#F5F5F5` | Fundalul paginii |
| Suprafață | `--surface` | `#FFFFFF` | Panouri, formulare, tabele |
| Text și acțiune principală | `--primary` | `#111111` | Titluri, sume, butonul principal, elementul curent din meniu, panoul cu soldul |
| Hover și card | `--primary-hover` | `#262626` | Hover pe butonul negru, cardul de debit |
| Text secundar | `--muted` | `#6B7280` | Etichete, date, IBAN-ul scurt, antetele de tabel, borduri de input |
| Linii | `--line` | `#E5E5E5` | Linii între rânduri, marginea panourilor; text mic pe panoul negru |
| Încasări | `--good` | `#15803D` | Sume intrate, „Eligibil” |
| Plăți și erori | `--bad` | `#B91C1C` | Mesaje de eroare, câmp greșit, „Neeligibil”, coada pierderilor din histogramă |
| Atenționare | `--warning` | `#B45309` | Limita de cereri depășită (429), alerta pentru transfer mare |

**Accentul e negrul.** Nu avem o culoare de accent separată: butonul principal și elementul selectat sunt `#111111`. Verdele, roșul și chihlimbarul arată doar starea unei sume sau a unui mesaj, niciodată nu decorează.

**Sumele ieșite nu sunt roșii.** Plățile sunt cele mai multe rânduri din istoric, iar o listă jumătate roșie arată ca o listă de erori. Sumele ieșite rămân `--primary` cu semnul `−`. Doar încasările sunt verzi, cu `+`. Așa, semnul spune direcția și fără culoare.

**Contrast, măsurat** (minimum 4,5:1 pentru text mic, 3:1 pentru text mare și pentru marginea unui câmp):

| Combinație | Raport | Regula care rezultă |
|---|---|---|
| `#6B7280` pe `#FFFFFF` | 4,83 | Bun pentru text secundar |
| `#6B7280` pe `#F5F5F5` | 4,43 | **Prea puțin pentru text mic.** Textul secundar stă doar pe alb. Direct pe fundalul paginii scriem cu `--primary` |
| `#6B7280` pe `#111111` | 3,91 | Pe panoul negru, doar pentru text mare (zecimalele soldului) |
| `#E5E5E5` pe `#111111` | peste 15 | Etichetele mici de pe panoul negru |
| `#E5E5E5` pe `#FFFFFF` | 1,26 | Merge pentru linii decorative. **Nu** pentru marginea unui câmp, care primește `--muted` |
| `#15803D`, `#B91C1C`, `#B45309` pe alb | 5,02 / 6,47 / 5,02 | Bune pentru text |

**Doar luminos.** Paleta e făcută pentru fundal deschis. Fără mod întunecat.

## Text

- **Font:** IBM Plex Sans pentru tot, IBM Plex Mono doar pentru IBAN, numărul tranzacției și numărul cardului. Plex are ș și ț cu virgulă dedesubt și cifre de lățime egală pentru coloanele de sume. Varianta Mono deosebește clar `0` de `O` și `1` de `I`, iar într-un IBAN contează. Fonturile nu se încarcă de pe Google Fonts. Am verificat fișierele: cifrele din Plex Sans au toate aceeași lățime chiar fără `tnum`, iar ș și ț sunt în setul `latin-ext`. Încărcăm doar seturile `latin` și `latin-ext`.
- **Cifre:** `font-variant-numeric: tabular-nums` pe orice sumă, ca virgulele să cadă una sub alta.
- **Mărimi:** 14 / 16 / 20 / 28 / 48 px.
  - 14: etichete, antetele de tabel, date, text secundar
  - 16: textul de bază, rândurile de tabel, câmpurile (16, ca iOS să nu facă zoom)
  - 20: titlurile de secțiune („Activitate”, „Detalii”)
  - 28: titlul paginii, soldul fiecărui cont
  - 48: soldul total (36 pe telefon)
- **Grosimi:** 400 pentru text, 600 pentru titluri, sume și butoane. Doar două.
- **Rânduri:** 1,5 la textul de bază, 1,2 la cifrele mari. Paragrafele au cel mult 70 de caractere pe rând.

**Formatul banilor și al datelor:**

| Ce | Format |
|---|---|
| Sumă | `12.450,00 RON`, cu `Intl.NumberFormat("ro-RO")`. Moneda după cifră |
| Sumă cu direcție | `+4.800,00` (verde) și `−250,00`, cu semnul minus adevărat (U+2212), nu cratimă |
| Soldul total | `48.250` mare și `,00 RON` mai mic, în `--muted` |
| IBAN întreg | `RO49 SHBK 0000 0000 0000 0003`, în Plex Mono |
| IBAN scurt | `•• 0003` |
| Dată în istoric | Rândurile se grupează pe zile: „Azi”, „Ieri”, „Miercuri, 10 decembrie”. Pe rând apare doar ora: `09:14` |
| Dată completă | `10 decembrie 2026, 09:14` |

## Spațiu și formă

- **Pași de spațiu:** 4, 8, 12, 16, 24, 32, 48, 64 px. Strâns în interiorul unui grup (8–12), larg între grupuri (32–48).
- **Colțuri, după rol:** butoane și câmpuri 6 px, panouri și foaia de jos de pe telefon 10 px. Nimic rotund complet, nimic mai mare de 10.
- **Adâncime:** doar linii de 1 px în `--line`. Fără umbre, cu o excepție: foaia de detalii de pe telefon, care chiar plutește peste pagină.
- **Densitate:** medie. Rânduri de tabel de 48 px pe desktop, ținte de atingere de cel puțin 44 px pe telefon. Conținutul are cel mult 1120 px lățime, centrat.
- **Focus:** contur de 2 px `--primary`, depărtat 2 px de element. Pe panoul negru, conturul e alb.

## Așezare

### Meniul

- **Desktop:** bară sus, pe alb, cu o linie dedesubt. În stânga, numele „ShieldBank” scris cu 600. Urmează legăturile Conturi, Carduri, Transfer, Risc și Credit, plus Audit pentru staff. În dreapta, numele clientului și „Ieșire”. Pagina curentă are textul în `--primary` și o linie de 2 px dedesubt. Celelalte sunt în `--muted`.
- **Telefon:** bară jos, fixă, cu cinci cuvinte și fără iconițe: Conturi, Carduri, Transfer, Risc, Credit (șase cu Audit). Pagina curentă are o linie de 2 px deasupra. Numele și „Ieșire” urcă într-o bară subțire, sus.
- **De ce:** avem cinci locuri, iar cinci cuvinte scurte încap ca text și pe un telefon de 390 px. Un meniu lateral ar fi prea mult pentru cinci legături.

### Conturi (prima pagină după login)

```
┌ ShieldBank   Conturi  Transfer  Risc  Scor de credit      Ana Popescu  Ieșire ┐
│                                                                              │
│  ███████████████████████████████████████████████████████████████████████████  │
│  █ Sold total                                                             █  │
│  █ 48.250,00 RON                                     [ Transfer nou ]     █  │
│  ███████████████████████████████████████████████████████████████████████████  │
│                                                                              │
│  Cont curent        │ Economii           │ Investiții                        │
│  •• 0003            │ •• 0004            │ •• 0005                           │
│  12.450,00          │ 20.800,00          │ 15.000,00                         │
│  ━━━━━━━━ (selectat)                                                         │
│                                                                              │
│  Activitate · Cont curent                              Tot istoricul         │
│  Azi                                                                         │
│  09:14   Chirie decembrie          RO12 SHBK … 0007            −250,00       │
│  Ieri                                                                        │
│  08:00   Salariu                   Depunere                  +4.800,00       │
└──────────────────────────────────────────────────────────────────────────────┘
```

- Panoul negru: eticheta „Sold total” în `--line`, cifra în alb la 48 px, zecimalele și „RON” în `--muted`. Butonul „Transfer nou” e alb cu text negru, singurul buton alb din aplicație.
- Conturile stau pe un rând de coloane despărțite de linii verticale, pe alb, nu în carduri separate. Contul selectat are o linie de 2 px dedesubt, iar activitatea de sub ele arată tranzacțiile lui.
- Activitatea e un tabel pe alb: oră, descriere, cealaltă parte (IBAN scurt sau „Depunere” / „Retragere”), sumă. Antetele de zi stau pe rândul lor, cu 14 px și 600.
- Un clic pe un rând deschide detaliile tranzacției.
- Lângă IBAN-ul contului selectat e butonul „Copiază IBAN”, care devine „Copiat” timp de 2 secunde.
- Cardul contului selectat stă înaintea soldului total: în stânga panoului negru pe desktop, deasupra lui pe telefon. Un clic pe card duce la `/carduri?cont=<id>`. Dacă contul n-are card, locul lui e un dreptunghi de aceeași mărime, cu margine punctată `--muted` pe alb și textul „Contul ăsta n-are card. Emite unul”.
- Contul de credit apare în rândul de conturi ca „Card de credit”, cu banii disponibili, dar nu intră în soldul total: sunt banii băncii, nu ai clientului.

**Pe telefon:** panoul negru ocupă toată lățimea, cu soldul la 36 px și butonul „Transfer nou” dedesubt, pe toată lățimea. Conturile devin o listă: tipul și IBAN-ul scurt în stânga, soldul în dreapta. Activitatea are două rânduri pe tranzacție: descrierea și suma pe primul, ora și cealaltă parte pe al doilea, în `--muted`.

### Detaliile tranzacției

- **Desktop:** panou pe dreapta, lângă tabel, despărțit de el printr-o linie. Se închide cu × sau cu Escape.
- **Telefon:** foaie care urcă de jos, cu colțurile de sus de 10 px.
- **Conținut:** suma mare, cu semn și culoare, și data completă. Dedesubt, o listă „etichetă în stânga, valoare în dreapta”: Tip (Transfer, Depunere, Retragere, Plată cu cardul, Credit primit, Rată credit), Din contul, Către (IBAN întreg), Descriere, Nr. tranzacție, Stare: Finalizată.
- La un transfer trimis, jos e butonul „Repetă tranzacția”. Deschide pagina Transfer cu formularul completat și cu butonul deja pe „Confirmă transferul de …”. Banii pleacă abia după confirmare, iar serverul verifică totul din nou. Alte butoane nu sunt: nu avem extras PDF.

### Istoricul contului

Același tabel ca la activitate, câte 20 pe pagină, cu „Pagina anterioară” și „Pagina următoare” jos. Pagina curentă e în adresă (`?pagina=3`), ca să meargă refresh-ul și butonul înapoi. Fără căutare și fără filtre, pentru că API-ul nu le are.

### Transfer

```
┌ Transfer nou ─────────────────────────┐  ┌ Verifică înainte să trimiți ────┐
│ Din contul                            │  │ Din     Cont curent •• 0003      │
│ [ Cont curent •• 0003 · 12.450,00 ▾ ] │  │ Către   RO12 SHBK 0000 … 0007    │
│ IBAN destinatar                       │  │ Suma    6.000,00 RON             │
│ [ RO12 SHBK 0000 0000 0000 0007     ] │  │ Sold disponibil    12.450,00 RON │
│ Suma                                  │  │ Descriere  Avans mașină          │
│ [ 6.000,00                     RON  ] │  │                                  │
│ Descriere                             │  └──────────────────────────────────┘
│ [ Avans mașină                      ] │
│ [          Trimite banii            ] │
└───────────────────────────────────────┘
```

- Eticheta stă deasupra câmpului, nu în interiorul lui. Câmpurile au marginea în `--muted`.
- IBAN-ul e scris în Plex Mono și se grupează câte 4 caractere când ieși din câmp. Sub el, butoane pentru celelalte conturi ale clientului, care completează IBAN-ul. Suma are „RON” în dreapta, în câmp, și `inputmode="decimal"` pe telefon.
- Rezumatul din dreapta se actualizează pe măsură ce completezi formularul. Pe telefon coboară sub formular.
- „Trimite banii” cere confirmarea pe loc: butonul devine „Confirmă transferul de 6.000,00 RON”, cu „Anulează” lângă. Fără fereastră modală.
- Cât se trimite: „Se trimite…”, butonul dezactivat.
- Reușit: în locul formularului apare „Transfer trimis”, cu suma, destinatarul și noul sold, plus „Fă alt transfer” și „Vezi în istoric”.
- Formularul nu verifică nimic în browser. Trimite ce a scris clientul, iar serverul decide. Erorile pe câmp (`{"amount": [...]}`) apar sub câmpul lor, în `--bad`. Erorile generale (`{"detail": ...}`, de exemplu fonduri insuficiente sau cont inexistent) apar deasupra butonului.
- Suma se poate scrie și românește: „6.000,50” pleacă spre API ca `6000.50`. Doar convertim formatul, fără să verificăm valoarea.
- „Din contul” nu arată contul de credit: din el se plătește doar cu cardul.
- Sub rezumat, în coloana din dreapta (sub formular pe telefon), stau două liste pe alb:
  - **Beneficiari:** nume și IBAN scurt pe fiecare rând. Un clic pe rând pune IBAN-ul în formular și numele în rezumat, la „Către”. Butonul „Detalii” de pe rând deschide panoul beneficiarului (același panou ca la tranzacție): numele, care se poate schimba, ultimele plăți către el, fiecare cu „Repetă”, și „Șterge beneficiarul”, care cere confirmarea pe loc, ca transferul.
  - **Plăți recente:** ultimele 10 transferuri trimise: către cine (numele beneficiarului dacă e salvat, altfel IBAN-ul scurt), descrierea, suma, și butonul „Repetă”, care completează formularul și îl duce direct la confirmare.
  - Goale, spun ce ai de făcut: „Nu ai beneficiari salvați. După un transfer către un IBAN nou, îl poți salva cu un clic.” și „Nu ai trimis încă bani.”
- Plățile anterioare se deschid cu un buton vizibil, nu ținând apăsat: ținutul apăsat nu se vede și nu merge cu mouse-ul sau cu tastatura.
- După un transfer reușit către un IBAN care nu e salvat și nu e al tău, „Transfer trimis” are și un câmp „Nume beneficiar” cu butonul „Salvează beneficiarul”, care devine „Beneficiar salvat”.

### Cardul

Cardul e desenat în pagină, nu e o imagine. Are proporțiile unui card adevărat (85,6 × 54 mm) și cel mult 340 px lățime.

```
┌──────────────────────────────────────┐
│ ⛉ ShieldBank                  Debit  │
│ ▭ (cipul)                            │
│                                      │
│ •••• •••• •••• 4821                  │
│ ANA POPESCU      12/30          VISA │
└──────────────────────────────────────┘
```

- Fundal `--primary-hover` pentru cardul de debit și `--primary` pentru cel de credit, cu colțuri de 10 px. Textul e alb, iar etichetele mici sunt în `--line`, ca pe panoul cu soldul.
- Cipul e un dreptunghi `--line` cu linii subțiri `--muted`: argintiul din paletă, fără auriu.
- Numărul e în Plex Mono, 20 px, grupat câte 4. Ascuns, arată doar ultimele 4 cifre.
- Rețeaua e scrisă ca text, „VISA” sau „Mastercard”, cu 600. Fără siglele oficiale.
- Sus în dreapta scrie „Debit” sau „Credit”. Cardul blocat are acolo „Blocat temporar”, cu o margine de 1 px `--line` în jurul cuvintelor.

### Carduri

- Sus, același rând de conturi ca pe pagina Conturi. Contul ales e în adresă (`?cont=<id>`).
- Dedesubt, pe desktop, cardul în stânga și un panou alb în dreapta, cu perechi etichetă–valoare: Cont, Rețea, Titular, Valabil până la, Stare. Sub ele, două butoane secundare: „Arată datele cardului” și „Blochează temporar” (sau „Deblochează”). Pe telefon, panoul coboară sub card.
- „Arată datele cardului” deschide același panou ca detaliile tranzacției: „Scrie parola contului ca să vezi numărul complet și CVV-ul.”, câmpul de parolă și butonul „Arată datele”. Parola greșită apare sub câmp. După ce merge, panoul se închide, iar cardul arată numărul complet și CVV-ul. Butonul devine „Ascunde datele (27 s)”, cu secundele numărând în jos. La zero, datele dispar singure.
- Sub ele, panoul „Simulează o plată cu cardul”: Comerciant, Suma și butonul „Plătește cu cardul”. Răspunsul apare sub buton: „Plată de 120,50 RON la Farmacie. Sold nou: 879,50 RON.” sau eroarea de la server (card blocat, expirat, fonduri insuficiente). Titlul spune că e o simulare, ca să nu pară o plată reală.
- Contul fără card: în locul cardului, dreptunghiul punctat. În panoul din dreapta, „Emite un card pentru contul ăsta”, cu alegerea rețelei (Visa sau Mastercard, ca selectorul de la Risc) și butonul „Emite cardul”. Pentru contul de credit, textul trimite la pagina Credit.
### Login

- Un singur panou alb pe fundalul paginii, centrat, de 400 px: „ShieldBank”, email, parolă cu butonul „Arată” / „Ascunde”, apoi butonul negru „Intră în cont” pe toată lățimea.
- Eroarea apare deasupra butonului, în `--bad`, cu mesajul de la API.
- La 429: „Prea multe încercări. Încearcă din nou peste 12 secunde.”, în `--warning`, cu secundele numărând în jos. Butonul rămâne dezactivat până la zero.
- Pe telefon, panoul își pierde marginea și ocupă toată lățimea.

### Risc

- Sus: „Câte simulări” cu trei opțiuni alăturate (10.000, 100.000, 200.000; implicit 100.000) și butonul „Rulează simularea”. Cât rulează: „Se simulează 100.000 de scenarii…”, iar butonul e dezactivat.
- Rezultatul e un rând de trei coloane despărțite de linii, ca la conturi: VaR 95%, VaR 99%, CVaR 99%. Cifra are 28 px, iar sub ea o propoziție la 14 px: „În 99 din 100 de scenarii pierzi cel mult 3.415 lei în 30 de zile.”
- Histograma pierderilor: bare în `--primary-hover`, iar barele dincolo de VaR 99% în `--bad`. Două linii verticale subțiri la VaR 95% și VaR 99%, cu eticheta scrisă direct lângă ele. Grilă în `--line`, axe cu text de 14 px în `--muted`. Fără legendă, fără umbre, fără gradient. Când treci cu mouse-ul peste o bară sau o atingi, bara devine `--muted`, iar rândul de deasupra graficului spune intervalul și câte scenarii au căzut în el: „Pierdere între 500 și 1.000 RON: 24.000 de scenarii”.
- Tabelul de speedup: Procese, Timp (s), Speedup, Eficiență, cu cifrele aliniate la dreapta.

### Credit

Pagina se numește Credit și pornește cu scorul. Dragoș adaugă aici creditul și cardul de credit (vezi `docs/PLAN.md`, etapa 2).

- Scorul la 48 px, „72 din 100”.
- Dedesubt, o bară orizontală de la 0 la 100: fundal `--line`, umplută cu `--primary` până la scor, cu un semn vertical la 60 și eticheta „Prag: 60”. Fără cadran circular.
- Decizia scrisă: „Eligibil pentru credit” în `--good` sau „Neeligibil pentru credit” în `--bad`. Cuvântul spune decizia și fără culoare.
- Cele 3 motive, ca listă: eticheta în română, valoarea formatată (`4.800,00 RON`, `62%`, `2 zile`) și efectul scris: „crește scorul” sau „scade scorul”.
- Modelul folosit, cu 14 px, în `--muted`: „Calculat cu regresia logistică”.

### Audit (doar staff)

Tabel dens, cu rânduri de 40 px: oră, IP, email, metodă, cale, status, latență în ms. Cererile blocate au statusul `429` scris în `--warning`. Cele mai noi sunt primele.

## Stări

| Stare | Cum arată |
|---|---|
| Se încarcă | Locul rămâne la aceeași mărime. Pentru așteptări peste o jumătate de secundă, rânduri gri `--canvas` în forma conținutului. Fără spinner pe toată pagina |
| Gol | Un rând de text care spune ce să faci: „Contul ăsta nu are încă tranzacții. Trimite primii bani din pagina Transfer.” |
| Eroare de rețea | „Nu am putut ajunge la server. Verifică dacă rulează și încearcă din nou.”, cu butonul „Încearcă din nou”. Nu arătăm niciodată date vechi sau inventate în loc |
| 401 | Încercăm o dată refresh-ul. Dacă nu merge, trimitem la login cu „Sesiunea a expirat. Intră din nou în cont.” |
| 429 | Bandă sus, pe alb, cu margine de 1 px și text în `--warning`: „Prea multe cereri. Încearcă din nou peste 12 secunde.”, cu secundele numărând în jos |
| Text lung | Descrierile lungi se taie cu „…” în tabel și apar întregi în detalii |

## Cuvinte

- **Un nume pentru fiecare lucru:** cont, tranzacție, transfer, depunere, retragere, sold. Tipurile de cont: Cont curent, Economii, Investiții.
- **Butoane și confirmări:**
  - „Intră în cont” / „Ieșire”
  - „Transfer nou” (pe pagina de conturi), apoi „Trimite banii” → „Transfer trimis”
  - „Rulează simularea” → rezultatul
- **Ton:** fiecare eroare spune ce s-a întâmplat și ce ai de făcut. Fără „Ups!” și fără „Ceva n-a mers” singur. Mesajele de la API sunt deja scrise așa și le afișăm cum vin.
- **Tot în română:** nimic lăsat în engleză („Submit”, „Loading”). Titlul fiecărei pagini din tab: „Conturi · ShieldBank”, „Transfer · ShieldBank”.

## Mișcare

Se mișcă doar panoul de detalii, care intră din dreapta pe desktop și de jos pe telefon, în 200 ms. Culorile la hover se schimbă tot în 200 ms. Restul apare direct.

Cu `prefers-reduced-motion`, totul apare direct, fără animație.

## Ce am luat din fiecare imagine

| Imagine | Ce am luat |
|---|---|
| Paleta 04 (Alpine Bank) | Paleta, bara de sus cu linie sub pagina curentă, formularul de transfer cu etichete deasupra și butonul negru pe toată lățimea, panoul de detalii pe dreapta cu perechi etichetă–valoare, loginul pe un singur panou alb |
| Rhino | Soldul uriaș cu zecimalele mai stinse, conturile pe un rând de coloane despărțite de linii, tabelul de activitate dens cu sumele aliniate la dreapta |
| Xapo | Panoul închis cu soldul total și butonul de transfer chiar sub el, linia de deasupra paginii curente în bara de jos de pe telefon |
| Ecranele de telefon | Tranzacțiile grupate pe zile, detaliile tranzacției într-o foaie care urcă de jos, cu suma mare sus |

## Ce nu facem

Le scriem aici ca să nu le adauge nimeni înapoi:

- **Login cu QR, „Ține-mă minte”, „Ai uitat datele de acces?”.** Nu avem nimic din ele în backend, iar tokenurile stau intenționat în `sessionStorage`.
- **Schimb valutar, extras PDF, PIN.** Nu le avem în backend. Un buton care nu face nimic e mai rău decât niciun buton.
- **Graficul mic al soldului pe luni.** API-ul nu dă istoricul soldului.
- **Căutare, filtre pe categorii, coloana „Categorie”.** Tranzacțiile nu au categorie, iar API-ul nu filtrează.
- **Coloana „Stare” în tabel.** Toate tranzacțiile sunt finalizate pe loc. Starea apare doar în detalii.
- **Logouri de comercianți și iconițe pe fiecare rând.** Avem doar transferuri între IBAN-uri, iar semnul sumei spune deja direcția.
- **„Bună ziua, Ana” și „Ultima conectare”.** Salutul nu spune nimic, iar ultima conectare nu o salvăm.
- **Fundal închis cu accent verde neon (din Rhino).** Arată a crypto, și oricum nu e în paletă.
- **Antete de tabel cu majuscule și etichete mici cu font monospace.** Antetele sunt cu literă mică, la 14 px. Mono doar pentru IBAN.
- **Liniile decorative de pe fundalul loginului, „Conexiune criptată SSL 256-bit”.** Prima e decor, a doua nu e adevărată când rulăm local, pe http.
- **Mod întunecat, umbre pe panouri, gradienturi, săgeți după fiecare legătură, animații la scroll.**
