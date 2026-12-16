"""3. Mô hình hóa: tách bảng sạch thành lược đồ sao (1 bảng Fact + 3 bảng Dim)."""
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

import config
from src import cleaner, pipeline_state

MONTH_NAMES = {i: f"Tháng {i}" for i in range(1, 13)}
WEEKDAY_NAMES = {0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4", 3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ nhật"}

def season_of(month: int) -> str:
    """Mùa theo khí hậu miền Bắc."""
    if month in (2, 3, 4):
        return "Xuân"
    if month in (5, 6, 7):
        return "Hạ"
    if month in (8, 9, 10):
        return "Thu"
    return "Đông"

def build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng ngày: đủ MỌI ngày liên tục từ ngày nhỏ nhất đến lớn nhất trong dữ liệu."""
    dates = pd.date_range(df["Ngay"].min(), df["Ngay"].max(), freq="D")
    dim = pd.DataFrame({"Ngay": dates})
    dim["NgayKey"] = dim["Ngay"].dt.strftime("%Y%m%d").astype(int)
    dim["Nam"] = dim["Ngay"].dt.year
    dim["Quy"] = "Q" + dim["Ngay"].dt.quarter.astype(str)
    dim["Thang"] = dim["Ngay"].dt.month
    dim["TenThang"] = dim["Thang"].map(MONTH_NAMES)
    dim["NamThang"] = dim["Ngay"].dt.strftime("%Y-%m")
    dim["ThuTrongTuan"] = dim["Ngay"].dt.day_of_week + 1
    dim["TenThu"] = dim["Ngay"].dt.day_of_week.map(WEEKDAY_NAMES)
    dim["Mua"] = dim["Thang"].map(season_of)
    dim["Ngay"] = dim["Ngay"].dt.date
    return dim[["NgayKey", "Ngay", "Nam", "Quy", "Thang", "TenThang", "NamThang",
                "ThuTrongTuan", "TenThu", "Mua"]]

def build_dim_city(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng thành phố: lấy thông tin từ config + độ cao từ dữ liệu API."""
    elevation = df.groupby("MaTP")["DoCao"].first()
    rows = []
    for city_id in sorted(df["MaTP"].unique()):
        if city_id not in config.CITY_BY_ID:
            raise ValueError(f"MaTP không có trong Dim_ThanhPho: {city_id}")
        c = config.CITY_BY_ID[city_id]
        rows.append({
            "MaTP": city_id,
            "TenTP": c["name"],
            "Vung": c["region"],
            "ViDo": c["lat"],
            "KinhDo": c["lon"],
            "DoCao": elevation.get(city_id),
        })
    return pd.DataFrame(rows)

def build_dim_weather() -> pd.DataFrame:
    """Bảng mã thời tiết WMO -> mô tả tiếng Việt."""
    rows = [{"MaThoiTiet": code, "MoTa": desc, "NhomThoiTiet": group}
            for code, (desc, group) in config.WEATHER_CODES.items()]
    return pd.DataFrame(rows)

def build_fact(df: pd.DataFrame) -> pd.DataFrame:
    """Bảng sự kiện: mỗi dòng = 1 thành phố x 1 ngày, chỉ gồm khoá + số đo."""
    fact = df.copy()
    fact["NgayKey"] = fact["Ngay"].dt.strftime("%Y%m%d").astype(int)
    measures = ["NhietDoMax", "NhietDoMin", "NhietDoTB", "BienDoNhiet", "LuongMua",
                "SoGioMua", "NgayMua", "GioMax", "DoAm", "GioNang"]
    measures = [m for m in measures if m in fact.columns]
    return fact[["NgayKey", "MaTP", "MaThoiTiet"] + measures]

def build_model(df: pd.DataFrame) -> dict:
    """Tạo cả 4 bảng. Trả về dict {tên bảng: DataFrame}."""
    return {
        "Fact_ThoiTiet": build_fact(df),
        "Dim_Ngay": build_dim_date(df),
        "Dim_ThanhPho": build_dim_city(df),
        "Dim_ThoiTiet": build_dim_weather(),
    }

def export(tables: dict, *, source=None) -> list:
    """Xuất mỗi bảng ra 1 file CSV và gộp tất cả vào 1 file Excel (mỗi bảng 1 sheet)."""
    validate_model(tables).require_valid()
    files = [config.MODEL_DIR / f"{name}.csv" for name in pipeline_state.TABLES]
    files.append(config.MODEL_XLSX)
    with TemporaryDirectory(dir=config.DATA_DIR, prefix=".model-") as folder:
        stage = Path(folder)
        with pd.ExcelWriter(stage / config.MODEL_XLSX.name, engine="openpyxl") as writer:
            for name in pipeline_state.TABLES:
                table = tables[name]
                table.to_csv(stage / f"{name}.csv", index=False, encoding="utf-8-sig")
                table.to_excel(writer, sheet_name=name, index=False)
        pipeline_state.publish_model(stage, files, source)
    return files

@dataclass
class Validation:
    errors: list[str]
    messages: list[str]

    @property
    def valid(self):
        return not self.errors

    def require_valid(self):
        if not self.valid:
            raise ValueError("\n".join(self.errors))


def validate_model(tables: dict) -> Validation:
    """Kiểm tra tính toàn vẹn: mọi khoá trong Fact phải có trong bảng Dim tương ứng."""
    fact = tables["Fact_ThoiTiet"]
    checks = [
        ("NgayKey", "Dim_Ngay"),
        ("MaTP", "Dim_ThanhPho"),
        ("MaThoiTiet", "Dim_ThoiTiet"),
    ]
    result = Validation([], [])
    for key, dim_name in checks:
        keys = tables[dim_name][key]
        missing = fact.loc[~fact[key].isin(keys.dropna()), key].drop_duplicates()
        duplicates = keys[keys.duplicated()].drop_duplicates()
        if not missing.empty:
            result.errors.append(f"Error {key}: {len(missing)} giá trị trong Fact không có trong {dim_name}: {missing.head().tolist()}")
        if not duplicates.empty:
            result.errors.append(f"Error! {key} trong {dim_name} bị trùng: {duplicates.head().tolist()}")
        if keys.isna().any():
            result.errors.append(f"Error! {key} trong {dim_name} có giá trị trống.")
        if missing.empty and duplicates.empty and not keys.isna().any():
            result.messages.append(f"Success! {key}: khớp hoàn toàn với {dim_name}")
    return result


def check_model(tables: dict) -> list:
    result = validate_model(tables)
    return result.errors + result.messages


def run():
    """Chỉ xuất mô hình đã kiểm tra từ phiên bản sạch hiện hành."""
    source = pipeline_state.clean_version()
    if not source:
        raise ValueError(pipeline_state.STALE_CLEAN)
    tables = build_model(cleaner.load_clean())
    result = validate_model(tables)
    result.require_valid()
    return result.messages, export(tables, source=source)

def load_model() -> dict:
    """Đọc lại các bảng mô hình đã xuất (CSV)."""
    return {n: pd.read_csv(config.MODEL_DIR / f"{n}.csv") for n in pipeline_state.TABLES}

if __name__ == "__main__":
    messages, files = run()
    for line in messages:
        print(line)
    for f in files:
        print("Đã ghi:", f)
