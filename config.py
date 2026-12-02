from pathlib import Path

#1.Đường dẫn

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
MODEL_DIR = DATA_DIR / "model"
POWERBI_DIR = BASE_DIR / "powerbi"

CLEAN_FILE = CLEAN_DIR / "weather_clean.csv"
QUALITY_FILE = CLEAN_DIR / "quality_report.json"
MODEL_XLSX = MODEL_DIR / "weather_model.xlsx"

for folder in (RAW_DIR, CLEAN_DIR, MODEL_DIR, POWERBI_DIR):
    folder.mkdir(parents=True, exist_ok=True)

#2.Nguồn dữ liệu
API_URL = "https://archive-api.open-meteo.com/v1/archive"
TIMEZONE = "Asia/Bangkok"

DAILY_VARIABLES = [
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_sum",
    "precipitation_hours",
    "wind_speed_10m_max",
    "relative_humidity_2m_mean",
    "sunshine_duration",
]

#3.Danh sách thành phố
# id: mã ngắn gọn (dùng đặt tên file), lat/lon: vĩ độ/kinh độ

CITIES = [
    {"id": "HN",  "name": "Hà Nội",           "region": "Miền Bắc",  "lat": 21.0285, "lon": 105.8542},
    {"id": "HP",  "name": "Hải Phòng",        "region": "Miền Bắc",  "lat": 20.8449, "lon": 106.6881},
    {"id": "SP",  "name": "Sa Pa",            "region": "Miền Bắc",  "lat": 22.3364, "lon": 103.8438},
    {"id": "HUE", "name": "Huế",              "region": "Miền Trung", "lat": 16.4637, "lon": 107.5909},
    {"id": "DN",  "name": "Đà Nẵng",          "region": "Miền Trung", "lat": 16.0544, "lon": 108.2022},
    {"id": "NT",  "name": "Nha Trang",        "region": "Miền Trung", "lat": 12.2388, "lon": 109.1967},
    {"id": "DL",  "name": "Đà Lạt",           "region": "Tây Nguyên", "lat": 11.9404, "lon": 108.4583},
    {"id": "HCM", "name": "TP. Hồ Chí Minh",  "region": "Miền Nam",  "lat": 10.8231, "lon": 106.6297},
    {"id": "CT",  "name": "Cần Thơ",          "region": "Miền Nam",  "lat": 10.0452, "lon": 105.7469},
]

# Tra cứu thành phố theo id

CITY_BY_ID = {city["id"]: city for city in CITIES}

#4.Bảng mã thời tiết WMO

# mã -> (mô tả tiếng Việt, nhóm thời tiết)
WEATHER_CODES = {
    0: ("Trời quang", "Quang đãng"),
    1: ("Ít mây", "Quang đãng"),
    2: ("Mây rải rác", "Nhiều mây"),
    3: ("Nhiều mây, u ám", "Nhiều mây"),
    45: ("Sương mù", "Sương mù"),
    48: ("Sương mù đóng băng", "Sương mù"),
    51: ("Mưa phùn nhẹ", "Mưa phùn"),
    53: ("Mưa phùn vừa", "Mưa phùn"),
    55: ("Mưa phùn dày", "Mưa phùn"),
    56: ("Mưa phùn băng giá nhẹ", "Mưa phùn"),
    57: ("Mưa phùn băng giá dày", "Mưa phùn"),
    61: ("Mưa nhỏ", "Mưa"),
    63: ("Mưa vừa", "Mưa"),
    65: ("Mưa to", "Mưa"),
    66: ("Mưa băng giá nhẹ", "Mưa"),
    67: ("Mưa băng giá to", "Mưa"),
    71: ("Tuyết rơi nhẹ", "Tuyết"),
    73: ("Tuyết rơi vừa", "Tuyết"),
    75: ("Tuyết rơi dày", "Tuyết"),
    77: ("Hạt tuyết", "Tuyết"),
    80: ("Mưa rào nhẹ", "Mưa rào"),
    81: ("Mưa rào vừa", "Mưa rào"),
    82: ("Mưa rào rất to", "Mưa rào"),
    85: ("Mưa tuyết nhẹ", "Tuyết"),
    86: ("Mưa tuyết dày", "Tuyết"),
    95: ("Dông", "Dông"),
    96: ("Dông kèm mưa đá nhỏ", "Dông"),
    99: ("Dông kèm mưa đá lớn", "Dông"),
}

# Ngưỡng coi là ngày mưa
RAINY_DAY_MM = 1.0 #(mm/ngày)

