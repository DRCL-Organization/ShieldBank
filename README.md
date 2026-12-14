# ShieldBank

ShieldBank este nucleul unei bănci digitale mici: transferuri care rămân corecte când multe cereri lovesc același cont deodată, o estimare Monte Carlo a pierderii pe 30 de zile și un scor de credit. E un proiect de curs; banii, clienții și emailurile sunt simulate.

## Cum rulezi local

Ai nevoie de Python 3.12 și Docker.

Întâi parolele, o singură dată:

1. `cp .env.example .env` în rădăcina proiectului și alegi o parolă pentru `POSTGRES_PASSWORD`.
2. `cp backend/.env.example backend/.env` și completezi `SECRET_KEY`, `SEED_PASSWORD`, iar în `DATABASE_URL` pui aceeași parolă ca la pasul 1.

```bash
docker compose up -d
cd backend
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Cont de test: `ana.popescu@example.com`, cu parola pe care ai pus-o în `SEED_PASSWORD`.

Frontendul, într-un alt terminal (Node 22):

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Se deschide pe `http://localhost:5500`. În `backend/.env`, `CORS_ALLOWED_ORIGINS` trebuie să conțină `http://localhost:5500`, altfel browserul blochează cererile către API.

Teste: `cd backend && pytest`, `cd frontend && npm test`. Rulează pe Postgres, pentru că testele de concurență au nevoie de blocări pe rânduri.

## Cum funcționează

- **Transferul** (`backend/banking/services.py`) blochează ambele conturi într-o singură interogare, în ordinea id-ului, ca transferurile simultane să nu piardă bani și să nu se blocheze reciproc.
- **Alerta pe email**: un transfer peste pragul din `.env` trimite un email pe un fir separat, după ce transferul s-a salvat. Local, emailul apare în consolă.
- **Audit și limitare** (`backend/audit/`): fiecare cerere se salvează cu IP, status și latență; prea multe cereri de la același IP primesc 429.
- **Riscul** (`backend/risk/`): simularea Monte Carlo rulează pe mai multe procese.
- **Frontendul** (`frontend/`): React cu Vite. Nu verifică nimic singur: trimite cererea și afișează eroarea serverului. Aspectul e descris în `docs/DESIGN.md`, securitatea în `docs/ARCHITECTURE.md`.

## Ce nu e gata încă

- Pagina de audit din frontend: API-ul nu are încă `GET /api/audit/`.
