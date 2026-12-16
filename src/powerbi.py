"""4. Kết nối PowerBI Desktop.

Sinh các file để Power BI dùng (.pbids, theme .json, script DAX,
mở Power BI Desktop và tìm các phiên Power BI Desktop đang chạy trên máy.
"""
import json
import os
import socket
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

import config

PBIDS_FILE = config.POWERBI_DIR / "weather_model.pbids"
THEME_FILE = config.POWERBI_DIR / "theme_thoi_tiet.json"
DAX_FILE = config.POWERBI_DIR / "measures.dax"
M_FILE = config.POWERBI_DIR / "power_query.m"

# File nguồn dữ liệu .pbids
def create_pbids(data_file: Path | None = None) -> Path:
    """Tạo file .pbids: nhấp đúp file này sẽ mở Power BI Desktop và kết nối sẵn tới file Excel."""
    if data_file is None:
        data_file = config.MODEL_XLSX
    pbids = {
        "version": "0.1",
        "connections": [
            {
                "details": {
                    "protocol": "file",
                    "address": {"path": str(Path(data_file).resolve())},
                },
                "options": {},
                "mode": None,
            }
        ],
    }
    with open(PBIDS_FILE, "w", encoding="utf-8") as f:
        json.dump(pbids, f, indent=2)
    return PBIDS_FILE

# Chủ đề màu (theme) cho báo cáo
def create_theme() -> Path:
    """Tạo file chủ đề màu. Trong Power BI: Xem -> Chủ đề -> Duyệt tìm chủ đề."""
    theme = {
        "name": "Thoi tiet Viet Nam",
        "dataColors": ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD",
                       "#8C564B", "#E377C2", "#17BECF", "#BCBD22"],
        "background": "#FFFFFF",
        "foreground": "#252423",
        "tableAccent": "#1F77B4",
        "good": "#2CA02C",
        "neutral": "#FFB900",
        "bad": "#D62728",
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 14, "color": "#1F3864"},
            "label": {"fontFace": "Segoe UI", "fontSize": 10},
        },
    }
    with open(THEME_FILE, "w", encoding="utf-8") as f:
        json.dump(theme, f, ensure_ascii=False, indent=2)
    return THEME_FILE

# 3. Script DAX tạo measure (dán vào chế độ xem Truy vấn DAX trên PowerBI)
# (tên measure, biểu thức DAX)
MEASURES = [
    ("Số ngày quan sát", "COUNTROWS ( Fact_ThoiTiet )"),
    ("Nhiệt độ TB", "AVERAGE ( Fact_ThoiTiet[NhietDoTB] )"),
    ("Nhiệt độ cao nhất", "MAX ( Fact_ThoiTiet[NhietDoMax] )"),
    ("Nhiệt độ thấp nhất", "MIN ( Fact_ThoiTiet[NhietDoMin] )"),
    ("Biên độ nhiệt TB", "AVERAGE ( Fact_ThoiTiet[BienDoNhiet] )"),
    ("Tổng lượng mưa", "SUM ( Fact_ThoiTiet[LuongMua] )"),
    ("Số ngày mưa", "SUM ( Fact_ThoiTiet[NgayMua] )"),
    ("Tỷ lệ ngày mưa", "DIVIDE ( [Số ngày mưa], [Số ngày quan sát] )"),
    ("Độ ẩm TB", "AVERAGE ( Fact_ThoiTiet[DoAm] )"),
    ("Giờ nắng TB mỗi ngày", "AVERAGE ( Fact_ThoiTiet[GioNang] )"),
    ("Số ngày nắng nóng",
     "CALCULATE ( COUNTROWS ( Fact_ThoiTiet ), Fact_ThoiTiet[NhietDoMax] >= 35 )"),
    ("Nhiệt độ TB năm trước",
     "CALCULATE ( [Nhiệt độ TB], SAMEPERIODLASTYEAR ( Dim_Ngay[Ngay] ) )"),
    ("Chênh lệch nhiệt độ so với năm trước",
     "VAR NamTruoc = [Nhiệt độ TB năm trước] RETURN IF ( NOT ISBLANK ( NamTruoc ), [Nhiệt độ TB] - NamTruoc )"),
    ("Lượng mưa lũy kế năm", "TOTALYTD ( [Tổng lượng mưa], Dim_Ngay[Ngay] )"),
]

def create_dax_script() -> Path:
    """Sinh truy vấn DAX dạng DEFINE MEASURE ... EVALUATE ...

    Dán vào Power BI (chế độ Truy vấn DAX) -> Chạy -> bấm 'Cập nhật mô hình' để thêm
    tất cả measure vào mô hình chỉ trong một lần.
    """
    lines = ["// Script Python - dán vào chế độ xem Truy vấn DAX", "DEFINE"]
    for name, expr in MEASURES:
        lines.append(f"    MEASURE Fact_ThoiTiet[{name}] =")
        lines.append(f"        {expr}")
    lines += [
        "",
        "EVALUATE",
        "SUMMARIZECOLUMNS (",
        "    Dim_ThanhPho[TenTP],",
        '    "Nhiệt độ TB", [Nhiệt độ TB],',
        '    "Tổng lượng mưa", [Tổng lượng mưa],',
        '    "Tỷ lệ ngày mưa", [Tỷ lệ ngày mưa]',
        ")",
        "ORDER BY [Nhiệt độ TB] DESC",
    ]
    DAX_FILE.write_text("\n".join(lines), encoding="utf-8")
    return DAX_FILE

# 4. Code Power Query M (cách kết nối thay thế: đọc từng file CSV)
def m_type_of(column: str, dtype) -> str:
    """Đổi kiểu dữ liệu pandas sang kiểu dữ liệu của Power Query M."""
    if column == "Ngay":
        return "type date"
    if pd.api.types.is_integer_dtype(dtype):
        return "Int64.Type"
    if pd.api.types.is_float_dtype(dtype):
        return "type number"
    return "type text"

def create_m_queries(tables: dict) -> Path:
    """Sinh code M cho từng bảng, dùng chung tham số ThuMucDuLieu (đường dẫn thư mục)."""
    folder = str(config.MODEL_DIR.resolve()) + os.sep
    parts = [
        "// ===== Truy vấn 1: tham số ThuMucDuLieu (Trang chủ -> Quản lý tham số, hoặc Truy vấn trống) =====",
        f'"{folder}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        "",
    ]
    for name, df in tables.items():
        types = ", ".join(f'{{"{col}", {m_type_of(col, df[col].dtype)}}}' for col in df.columns)
        parts += [
            f"// ===== Truy vấn: {name}  (Truy vấn trống -> Trình soạn thảo nâng cao -> dán) =====",
            "let",
            f'    Nguon = Csv.Document(File.Contents(ThuMucDuLieu & "{name}.csv"),',
            '        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
            "    TieuDe = Table.PromoteHeaders(Nguon, [PromoteAllScalars = true]),",
            f'    DoiKieu = Table.TransformColumnTypes(TieuDe, {{{types}}}, "en-US")',
            "in",
            "    DoiKieu",
            "",
        ]
    M_FILE.write_text("\n".join(parts), encoding="utf-8")
    return M_FILE

# 5. Mở Power BI Desktop
def open_in_powerbi(path: Path) -> None:
    """Mở file (.pbids / .pbix) bằng chương trình mặc định - tức Power BI Desktop."""
    if sys.platform != "win32":
        raise RuntimeError("Power BI Desktop chỉ chạy trên Windows.")
    os.startfile(str(path))

# 6. Tìm các phiên Power BI Desktop đang mở
def workspace_folders() -> list:
    """Các thư mục nơi Power BI Desktop lưu 'máy chủ phân tích' tạm thời của mỗi file đang mở."""
    folders = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:  # bản cài bằng file .exe
        folders.append(Path(local_app) / "Microsoft" / "Power BI Desktop" / "AnalysisServicesWorkspaces")
    # bản cài từ Microsoft Store
    folders.append(Path.home() / "Microsoft" / "Power BI Desktop Store App" / "AnalysisServicesWorkspaces")
    return folders

def read_port(port_file: Path) -> int:
    """Đọc số cổng trong msmdsrv.port.txt (file thường được ghi bằng mã UTF-16)."""
    raw = port_file.read_bytes()
    text = raw.decode("utf-16-le", errors="ignore") if b"\x00" in raw else raw.decode("utf-8", errors="ignore")
    digits = "".join(ch for ch in text if ch.isdigit())
    return int(digits) if digits else 0

def is_port_open(port: int) -> bool:
    """Thử kết nối tới localhost:port để biết phiên đó còn chạy không."""
    try:
        with socket.create_connection(("localhost", port), timeout=0.5):
            return True
    except OSError:
        return False

def find_local_instances() -> list:
    """Trả về danh sách phiên Power BI Desktop: [{port, folder, modified, running}, ...]."""
    instances = []
    for base in workspace_folders():
        if not base.exists():
            continue
        for port_file in base.glob("*/Data/msmdsrv.port.txt"):
            port = read_port(port_file)
            if not port:
                continue
            workspace = port_file.parent.parent
            mtime = port_file.stat().st_mtime
            instances.append({
                "port": port,
                "folder": workspace.name,
                "mtime": mtime,
                "modified": datetime.fromtimestamp(mtime).strftime("%d/%m/%Y %H:%M"),
                "running": is_port_open(port),
            })
    return sorted(instances, key=lambda x: x["mtime"], reverse=True)
