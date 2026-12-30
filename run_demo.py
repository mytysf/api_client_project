from pathlib import Path
from client import ApiError, WeatherClient

BASE_URL = "https://api.open-meteo.com/v1/forecast"


def main():
    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    logs = []

    client = WeatherClient(timeout=10.0, max_retries=2, backoff=0.5)

    # 1. Başarılı senaryo: Ankara saatlik veri -> CSV
    try:
        params = {
            "latitude": 39.9334,
            "longitude": 32.8597,
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "forecast_days": 2,
        }
        data = client.get_json(BASE_URL, params=params)
        row_count = client.save_hourly_csv(data, out_dir / "weather.csv")
        logs.append(f"[OK] weather.csv oluşturuldu ({row_count} satır).")
    except ApiError as exc:
        logs.append(f"[HATA] Başarılı senaryo: {exc}")

    # 2. Hata senaryosu: Yanlış adres (404)
    try:
        client.get_json("https://api.open-meteo.com/v1/yok-boyle-adres")
    except ApiError as exc:
        logs.append(f"[404 SENARYO] {exc}")

    # 3. Hata senaryosu: Bilerek hatalı parametre
    try:
        client.get_json(BASE_URL, params={"latitude": "hatali", "longitude": 9999})
    except ApiError as exc:
        logs.append(f"[PARAMETRE SENARYO] {exc}")

    logs.append(f"[SAYAÇ] {client.stats}")
    log_text = "\n".join(logs) + "\n"
    (out_dir / "error_scenarios.log").write_text(log_text, encoding="utf-8")
    print(log_text)


if __name__ == "__main__":
    main()