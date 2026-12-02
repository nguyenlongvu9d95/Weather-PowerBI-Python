"""5. GỬI TRUY VẤN DAX TỚI POWER BI DESKTOP ĐANG MỞ.

Khi mở một file .pbix, Power BI Desktop chạy ngầm một máy chủ Analysis Services trên
máy (localhost:<cổng>). Python kết nối tới máy chủ đó qua thư viện ADOMD.NET của
Microsoft (gọi từ Python nhờ gói pythonnet) để chạy truy vấn DAX và nhận kết quả.
Chỉ hoạt động trên Windows.
"""
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

DLL_NAME = "Microsoft.AnalysisServices.AdomdClient"

# Các thư mục có thể chứa file Microsoft.AnalysisServices.AdomdClient.dll
SEARCH_ROOTS = [
    Path(r"C:\Program Files\Microsoft.NET\ADOMD.NET"),        # cài từ gói ADOMD.NET của Microsoft
    Path(r"C:\Program Files (x86)\Microsoft.NET\ADOMD.NET"),
]
EXTRA_FOLDERS = [
    Path(r"C:\Program Files\Microsoft Power BI Desktop\bin"),  # đi kèm Power BI Desktop bản .exe
]

_loaded = False  # đã nạp thư viện chưa (chỉ cần nạp 1 lần)


def find_adomd_folder():
    """Tìm thư mục chứa DLL ADOMD.NET. Trả về Path hoặc None."""
    # Ưu tiên thư mục do người dùng tự chỉ định qua biến môi trường ADOMD_PATH
    custom = os.environ.get("ADOMD_PATH")
    if custom and (Path(custom) / f"{DLL_NAME}.dll").exists():
        return Path(custom)
    for root in SEARCH_ROOTS:
        if root.exists():
            # các thư mục con theo phiên bản: 160, 150, 140... -> ưu tiên số lớn nhất
            for sub in sorted(root.iterdir(), reverse=True):
                if (sub / f"{DLL_NAME}.dll").exists():
                    return sub
    for folder in EXTRA_FOLDERS:
        if (folder / f"{DLL_NAME}.dll").exists():
            return folder
    return None


def load_adomd() -> str:
    """Nạp thư viện ADOMD.NET vào Python. Trả về thư mục đã dùng."""
    global _loaded
    if sys.platform != "win32":
        raise RuntimeError("Chức năng này chỉ chạy trên Windows (nơi cài Power BI Desktop).")

    folder = find_adomd_folder()
    if folder is None:
        raise RuntimeError(
            "Không tìm thấy ADOMD.NET. Hãy cài 'ADOMD.NET client library' của Microsoft "
            "(xem hướng dẫn phần Truy vấn DAX)."
        )
    if _loaded:
        return str(folder)

    try:
        import clr
    except ImportError as e:
        raise RuntimeError("Chưa cài pythonnet. Chạy: pip install pythonnet") from e

    sys.path.append(str(folder))   # để .NET tìm thấy file DLL
    clr.AddReference(DLL_NAME)     # type: ignore # nạp DLL
    _loaded = True
    return str(folder)


def to_python(value):
    """Đổi giá trị kiểu .NET (DateTime, Decimal, DBNull) sang kiểu Python."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    type_name = value.GetType().FullName
    if type_name == "System.DBNull":
        return None
    if type_name == "System.DateTime":
        return datetime(value.Year, value.Month, value.Day, value.Hour, value.Minute, value.Second)
    if type_name == "System.Decimal":
        from System import Convert # type: ignore
        return Convert.ToDouble(value)
    return str(value)


def clean_column_name(name: str) -> str:
    """'Dim_ThanhPho[TenTP]' -> 'TenTP' ; '[Nhiệt độ TB]' -> 'Nhiệt độ TB'."""
    match = re.search(r"\[([^\]]+)\]$", name)
    return match.group(1) if match else name


def run_dax(port: int, query: str) -> pd.DataFrame:
    """Chạy truy vấn DAX trên Power BI Desktop đang mở tại localhost:<port>."""
    load_adomd()
    from Microsoft.AnalysisServices.AdomdClient import AdomdCommand, AdomdConnection # type: ignore

    connection = AdomdConnection(f"Data Source=localhost:{port}")
    connection.Open()
    try:
        command = AdomdCommand(query, connection)
        reader = command.ExecuteReader()
        columns = [clean_column_name(reader.GetName(i)) for i in range(reader.FieldCount)]
        rows = []
        while reader.Read():
            rows.append([to_python(reader.GetValue(i)) for i in range(reader.FieldCount)])
        reader.Close()
    finally:
        connection.Close()  # luôn đóng kết nối, kể cả khi có lỗi
    return pd.DataFrame(rows, columns=columns)

# Một số truy vấn 
SAMPLE_QUERIES = {
    "Nhiệt độ & lượng mưa theo thành phố": """EVALUATE
SUMMARIZECOLUMNS (
    Dim_ThanhPho[TenTP],
    "Nhiệt độ TB", [Nhiệt độ TB],
    "Tổng lượng mưa", [Tổng lượng mưa],
    "Số ngày mưa", [Số ngày mưa]
)
ORDER BY [Nhiệt độ TB] DESC""",
    "Nhiệt độ TB theo tháng": """EVALUATE
SUMMARIZECOLUMNS (
    Dim_Ngay[NamThang],
    "Nhiệt độ TB", [Nhiệt độ TB]
)
ORDER BY Dim_Ngay[NamThang]""",
    "Top 10 ngày mưa nhiều nhất": """EVALUATE
TOPN (
    10,
    SELECTCOLUMNS (
        Fact_ThoiTiet,
        "Ngày", RELATED ( Dim_Ngay[Ngay] ),
        "Thành phố", RELATED ( Dim_ThanhPho[TenTP] ),
        "Lượng mưa", Fact_ThoiTiet[LuongMua]
    ),
    [Lượng mưa], DESC
)
ORDER BY [Lượng mưa] DESC""",
    "Danh sách bảng trong mô hình": "SELECT [Name], [ModifiedTime] FROM $SYSTEM.TMSCHEMA_TABLES",
    "Danh sách measure trong mô hình": "SELECT [Name], [Expression] FROM $SYSTEM.TMSCHEMA_MEASURES",
}