# football-outcome-predictor

A web app that predicts NFL game outcomes from play-by-play data.

**Status:** in progress. The database, data loading and the `GET /games` endpoint work; the model, predictions and frontend are not built yet.

## Tech stack
| Layer | Choice |
|---|---|
| Frontend | SvelteKit (`web/`) |
| Backend | Java, Spring Boot with `JdbcClient` (`api/`) |
| ML | Python: data loading and training (`ml/`) |
| Inference | ONNX Runtime in Java |
| Database | Postgres, with Flyway migrations |
| Data | [nflverse](https://github.com/nflverse) via `nflreadpy` |

## Run locally
Requires Docker, Java 25 and Python 3.

1. **Start Postgres.** Create a `.env` file in the project root containing `POSTGRES_PASSWORD=yourpassword`, then run:
   ```bash
   docker compose up -d
   ```
   Postgres listens on `localhost:5433`.

2. **Create the tables.** Flyway runs the migrations when the API starts:
   ```bash
   export DB_PASSWORD="yourpassword"
   cd api && ./mvnw spring-boot:run
   ```

3. **Load teams and games.** Open a new terminal in the project root (the API keeps running in the first one) and pass one or more seasons to the script:
   ```bash
   export DB_PASSWORD="yourpassword"
   cd ml
   python -m venv .venv
   source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate
   pip install -r requirements.txt
   python load.py 2025 2026
   ```

On Windows PowerShell, set variables with `$env:DB_PASSWORD="yourpassword"` and run `.\mvnw` instead of `./mvnw`.
