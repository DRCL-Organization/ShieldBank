# ShieldBank

ShieldBank este nucleul unei bănci digitale mici: transferuri care rămân corecte când multe cereri lovesc același cont deodată, o estimare Monte Carlo a pierderii pe 30 de zile și un scor de credit. E un proiect de curs; banii, clienții și emailurile sunt simulate.

## Cum rulezi local

Ai nevoie de Python 3.12 și Docker.

```bash
docker compose up -d
cd backend
pip install -r requirements-dev.txt
cp .env.example .env        # completează valorile goale
python manage.py migrate
python manage.py seed       # 5 clienți cu 90 de zile de istoric
python manage.py runserver
```

Cont de test: `ana.popescu@example.com`, cu parola pe care ai pus-o în `SEED_PASSWORD`.

Teste: `cd backend && pytest`. Rulează pe Postgres, pentru că testele de concurență au nevoie de blocări pe rânduri.

## Cum funcționează

- **Transferul** (`backend/banking/services.py`) blochează ambele conturi într-o singură interogare, în ordinea id-ului, ca transferurile simultane să nu piardă bani și să nu se blocheze reciproc.
- **Alerta pe email**: un transfer peste pragul din `.env` trimite un email pe un fir separat, după ce transferul s-a salvat. Local, emailul apare în consolă.
- **Audit și limitare** (`backend/audit/`): fiecare cerere se salvează cu IP, status și latență; prea multe cereri de la același IP primesc 429.
- **Riscul** (`backend/risk/`): simularea Monte Carlo rulează pe mai multe procese.

## Ce nu e gata încă

- Frontendul.
- Pagina de risc, scorul de credit și testele de încărcare.
