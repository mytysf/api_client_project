```mermaid
flowchart LR
    A[run_demo.py] --> B[WeatherClient]
    B --> C{Timeout / 5xx / Hata?}
    C -- Evet --> D[Bekle & Retry]
    D --> B
    C -- Hayır --> E[outputs/weather.csv & error_scenarios.log]