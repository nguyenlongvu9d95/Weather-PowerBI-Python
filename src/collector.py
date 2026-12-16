"""1. Thu thập dữ liệu gọi Open-Meteo API và lưu dữ liệu thô thành dạng JSON."""
import json
import time

from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import requests

import config
from src import pipeline_state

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

def validate_daily(data, start, end):
    daily = data.get("daily") if isinstance(data, dict) else None
    if not isinstance(daily, dict):
        raise ValueError("Thiếu hoặc sai trường daily.")
    count = (end - start).days + 1
    if count < 1 or daily.get("time") != [(start + timedelta(days=i)).isoformat() for i in range(count)]:
        raise ValueError("daily.time phải chứa đủ ngày theo thứ tự trong khoảng yêu cầu.")
    for field in sorted(set(config.DAILY_VARIABLES).union(daily) - {"time"}):
        if not isinstance(daily.get(field), list) or len(daily[field]) != count:
            raise ValueError(f"daily.{field} phải có đúng {count} giá trị.")
    return count


def save_raw(city_id: str, data: dict, directory=None) -> None:
    """Lưu JSON thô"""
    path = (directory or config.RAW_DIR) / f"{city_id}.json"
    temp = path.with_suffix(".tmp")
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    temp.replace(path)

def collect(city_ids: list, start: date, end: date, on_progress=None) -> list:
    """Thu thập dữ liệu từ nhiều thành phố
    Trả về danh sách kết quả, mỗi phần tử là dict {id, name, days, ok, error}
    """
    with TemporaryDirectory(dir=config.DATA_DIR, prefix=".raw-") as folder:
        stage = Path(folder)
        results = _download(city_ids, start, end, on_progress, stage)
        if any(r["ok"] for r in results):
            pipeline_state.publish_raw(stage)
        return results


def _download(city_ids, start, end, on_progress, stage):
    results = []

    def notify_wait(message):
        """Báo cho giao diện biết đang phải chờ (số thành phố đã xong chưa đổi)."""
        if on_progress:
            on_progress(len(results), message)

    for i, city_id in enumerate(city_ids, start=1):
        city = config.CITY_BY_ID[city_id]
        try:
            data = fetch_city(city, start, end, on_wait=notify_wait)
            days = validate_daily(data, start, end)
            save_raw(city_id, data, stage)
            results.append({"id": city_id, "name": city["name"], "days": days, "ok": True, "error": ""})
            message = f"Đã tải {city['name']}: {days} ngày"
        except Exception as e:
            results.append({"id": city_id, "name": city["name"], "days": 0, "ok": False, "error": str(e)})
            message = f"Thất bại! {city['name']}: {e}"

        if on_progress:
            on_progress(i, message)
        time.sleep(0.5)

    return results

def list_raw_files() -> list:
    """Danh sách file JSON thô hiện có."""
    return sorted(config.RAW_DIR.glob("*.json"))

if __name__ == "__main__":
    kq = collect(["HN", "HCM"], date(2025, 1, 1), date(2025, 1, 31), on_progress=lambda i, m: print(m))
    print(kq)
