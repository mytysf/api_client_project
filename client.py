import csv
import time
import requests


class ApiError(Exception):
    """Beklenen API/ağ hataları için özel istisna."""


class WeatherClient:
    def __init__(self, timeout=10.0, max_retries=2, backoff=0.5):
        # Zaman aşımı (saniye), en az 1 ek deneme ve bekleme çarpanı
        self.timeout = timeout
        self.max_retries = max(1, max_retries)
        self.backoff = backoff
        self.session = requests.Session()
        # Bonus: istek ve hata sayacı
        self.stats = {
            "total_requests": 0,
            "retries": 0,
            "ok_200": 0,
            "not_found_404": 0,
            "rate_limit_429": 0,
            "server_5xx": 0,
            "network_errors": 0,
        }

    def get_json(self, url, params=None):
        for attempt in range(self.max_retries + 1):
            self.stats["total_requests"] += 1
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                code = resp.status_code

                if code == 200:
                    self.stats["ok_200"] += 1
                    return resp.json()

                if code == 404:
                    self.stats["not_found_404"] += 1
                    raise ApiError(f"404 Bulunamadı: Adres hatalı ({url})")

                if code == 429:
                    self.stats["rate_limit_429"] += 1
                    if attempt < self.max_retries:
                        self.stats["retries"] += 1
                        time.sleep(self.backoff * (2 ** attempt))
                        continue
                    raise ApiError("429 Hız Sınırı: Çok fazla istek atıldı.")

                if 500 <= code < 600:
                    self.stats["server_5xx"] += 1
                    if attempt < self.max_retries:
                        self.stats["retries"] += 1
                        time.sleep(self.backoff * (2 ** attempt))
                        continue
                    raise ApiError(f"{code} Sunucu Hatası: API geçici olarak yanıt vermiyor.")

                raise ApiError(f"Beklenmeyen durum kodu: {code}")

            except (requests.Timeout, requests.ConnectionError) as exc:
                self.stats["network_errors"] += 1
                if attempt < self.max_retries:
                    self.stats["retries"] += 1
                    time.sleep(self.backoff * (2 ** attempt))
                    continue
                raise ApiError(f"Bağlantı/zaman aşımı hatası: {exc}") from exc

    @staticmethod
    def save_hourly_csv(payload, csv_path):
        hourly = payload.get("hourly")
        if not hourly:
            raise ApiError("JSON içinde 'hourly' alanı bulunamadı.")

        headers = list(hourly.keys())
        rows = len(hourly[headers[0]])

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for i in range(rows):
                writer.writerow([hourly[col][i] for col in headers])
        return rows