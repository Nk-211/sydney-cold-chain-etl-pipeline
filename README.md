# Sydney Cold-Chain Logistics ETL & Analytics Pipeline

**[Open the live results page](https://nk-211.github.io/sydney-cold-chain-etl-pipeline/)**

**Which refrigerated trucks should be fixed first?**

Messy scanner logs are cleaned, loaded into a SQL star schema and analysed to find temperature breaches. **All delivery data is simulated.**

## The problem

Refrigerated deliveries must stay at or below **5.0°C**. Raw logs contain duplicate rows, missing IDs, messy suburb names, bad timestamps and mixed `°C` / `°F` readings, which hide the trucks that cause losses.

## Results

One simulated month, 13 November to 12 December 2026:

| Measure | Value |
|---|---|
| Raw rows | 630 |
| Clean deliveries loaded | 588 |
| Temperature breaches | 41 (7.0%) |
| Cargo at risk | $218,496 |
| Share of that from the 3 riskiest trucks (TRK-07, TRK-03, TRK-05) | 71.3% |

The generator gives TRK-03 and TRK-07 weak cooling on purpose. The pipeline finds both, which is a check that it works.

## How it works

1. `generate_data.py` creates raw scanner logs with known faults.
2. `fetch_weather.py` collects daily maximum temperatures from [Open-Meteo](https://open-meteo.com) (CC BY 4.0).
3. `etl_pipeline.py` cleans the logs and loads `dim_trucks`, `dim_suburbs` and `fact_deliveries` into SQLite.
4. `run_analytics.py` runs `sql/analytics.sql`: CTEs and window functions for truck ranking, suburb rates and a 7-day breach rate.
5. `quantum_maintenance.py` runs the quantum experiment.
6. `build_page.py` builds the results page.

## How I optimised it

- **Safe re-runs:** the load uses upserts in one transaction. Running it a second time changed 0 rows.
- **Faster queries:** indexes on delivery date, truck and suburb.
- **No guessing:** a missing temperature is "unknown", not "safe".
- **Quantum circuit:** tuning the angles and using 4 layers raised the chance of the best choice to 17.6%, against 0.39% for a random guess.

## Quantum experiment

"Which 3 of 8 trucks go to the workshop?" is written as a QUBO and solved with **QAOA** on a simulator written in NumPy. No quantum hardware is used.

| Layers | Chance of the best set | Chance of picking exactly 3 |
|---|---|---|
| 1 | 0.4% | 41.2% |
| 2 | 4.9% | 60.6% |
| 3 | 1.5% | 69.7% |
| 4 | 17.6% | 68.3% |

**Sorting the trucks solves this instantly and exactly, so the quantum method adds no practical value here.** It is a way to learn how such problems are set up. More layers did not always help, because tuning the angles is hard.

## Limits

- The data is simulated, so the findings are not about any real company.
- "Cargo at risk" counts the full value of each breached load.
- The published results were produced without live weather.

## Run it

```bash
pip install -r requirements.txt
python fetch_weather.py
python generate_data.py --end-date 2026-12-12 --seed 42
python etl_pipeline.py
python run_analytics.py
python quantum_maintenance.py
python build_page.py
python -m pytest
```

Live weather changes the simulated breaches (hot days raise the risk), so your numbers will differ. To repeat the published numbers, skip `fetch_weather.py` and create `data/weather/sydney_daily_max.csv` containing the header `date,suburb,temp_max_c,data_type,fetched_at`.

**Tools:** Python, pandas, NumPy, SciPy, SQL (SQLite), pytest
