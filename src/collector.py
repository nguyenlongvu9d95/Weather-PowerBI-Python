"""1. Thu thập dữ liệu gọi Open-Meteo API và lưu dữ liệu thô thành dạng JSON."""
import json
import time

from datetime import date

import requests

import config

MAX_TRIES = 3
WAIT_SECONDS = 60
def fetch_city(city: dict, start: date, end: date, on_wait= None) -> dict:
    """Gọi API lấy dữ liệu thời tiết theo ngày của 1 thành phố.

    on_wait: hàm (tuỳ chọn) nhận 1 chuỗi thông báo, được gọi trước khi phải chờ.
    Và trả về Json dạng dict đúng như API gửi về
    """
    params = {
        "latitude": city["lat"],
        "longitude": city["lon"],
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": ",".join(config.DAILY_VARIABLES),
        "timezone": config.TIMEZONE,
    }
    attempt = 1
    while True:
        response = requests.get(config.API_URL, params=params, timeout=60)
        # 429 = gửi quá nhiều yêu cầu trong 1 phút. Đợi rồi thử lại
        if response.status_code != 429 or attempt == MAX_TRIES:
            break
        if on_wait:
            on_wait(f" {city['name']}: API báo quá giới hạn, chờ {WAIT_SECONDS} giây rồi thử lại...")
        time.sleep(WAIT_SECONDS)
        attempt += 1

    if response.status_code != 200:
        try:
            reason = response.json().get("reason", response.text)
        except ValueError:
            reason = response.text
        raise RuntimeError(f"API lỗi {response.status_code} ({city['name']}): {reason}")
    return response.json()

def save_raw(city_id: str, data: dict) -> None:
    """Lưu JSON thô"""
    path = config.RAW_DIR / f"{city_id}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def collect(city_ids: list, start: date, end: date, on_progress=None) -> list:
    """Thu thập dữ liệu từ nhiều thành phố
    Trả về danh sách kết quả, mỗi phần tử là dict {id, name, days, ok, error}
    """
    for old in config.RAW_DIR.glob("*.json"):
        old.unlink()

    results = []

    def notify_wait(message):
        """Báo cho giao diện biết đang phải chờ (số thành phố đã xong chưa đổi)."""
        if on_progress:
            on_progress(len(results), message)

    for i, city_id in enumerate(city_ids, start=1):
        city = config.CITY_BY_ID[city_id]
        try:
            data = fetch_city(city, start, end, on_wait=notify_wait)
            save_raw(city_id, data)
            days = len(data["daily"]["time"])
            results.append({"id": city_id, "name": city["name"], "days": days, "ok": True, "error": ""})
            message = f"Thành công! {city["name"]}: {days} ngày"
        except Exception as e:
            results.append({"id": city_id, "name": city["name"], "days": 0, "ok": False, "error": str(e)})
            message = f"Thất bại! {city["name"]}: {e}"

        if on_progress:
            on_progress(i, message)
        time.sleep(0.5)

    return results

def list_raw_files() -> list:
    """Danh sách fiel JSON thô hiện có"""
    return sorted(config.RAW_DIR.glob("*.json"))

if __name__ == "__main__":
    kq = collect(["HN", "HCM"], date(2025, 1, 1), date(2025, 1, 31), on_progress=lambda i, m: print(m))
    print(kq)