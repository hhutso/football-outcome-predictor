# football-outcome-predictor

A web app that predicts NFL game outcomes from play-by-play data.

**Status:** in progress. The database, the `GET /games` endpoint and data loading work: teams, games and per-team play-by-play stats (EPA per play, success rate, yards, turnovers) for 2015–2026. A logistic regression is evaluated on later seasons, `ml/predict.py` stores win probabilities for upcoming games in the database, and the API returns them along with each week's accuracy so far. The frontend shows a week's games with win probabilities and an accuracy meter, plus a playoff bracket page that fills in as matchups are set.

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

3. **Load data.** Open a new terminal in the project root (the API keeps running in the first one). `load.py` loads teams and games, and `load_stats.py` loads per-team stats from play-by-play. Pass one or more seasons to each, and run `load.py` first, since stats reference games:
   ```bash
   export DB_PASSWORD="yourpassword"
   cd ml
   python -m venv .venv
   source .venv/bin/activate        # Windows Git Bash: source .venv/Scripts/activate
   pip install -r requirements.txt
   python load.py 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 2026
   python load_stats.py 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 2026
   ```
   Play-by-play data is large: if `load_stats.py` runs out of memory, load fewer seasons at a time.

On Windows PowerShell, set variables with `$env:DB_PASSWORD="yourpassword"` and run `.\mvnw` instead of `./mvnw`.
