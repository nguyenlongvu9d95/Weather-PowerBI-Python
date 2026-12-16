# Phân tích dữ liệu thời tiết Việt Nam với Python và Power BI

Bài tập lớn môn Lập trình ứng dụng với Python, Đề tài 7.

Ứng dụng thu thập dữ liệu thời tiết lịch sử của 9 thành phố Việt Nam từ Open-Meteo API, làm sạch và mô hình hoá bằng pandas, sau đó kết nối với Power BI Desktop để phân tích và dựng dashboard. Có hai giao diện dùng chung một phần xử lý: web (Streamlit) và app (CustomTkinter).

## Tính năng

1. **Thu thập**: gọi API theo thành phố và khoảng ngày, lưu JSON thô, tự thử lại khi bị giới hạn tần suất.
2. **Chuẩn bị**: ép kiểu, xoá trùng, xử lý giá trị thiếu và bất thường, tạo cột mới, xuất báo cáo chất lượng.
3. **Mô hình hoá**: tách thành lược đồ sao (1 bảng Fact, 3 bảng Dim), xuất Excel và CSV.
4. **Kết nối Power BI**: sinh file `.pbids`, script DAX, theme, code Power Query; mở Power BI Desktop.
5. **Truy vấn DAX**: truy vấn mô hình dữ liệu của Power BI Desktop đang mở và hiển thị kết quả trong ứng dụng.

Luồng dữ liệu:

```text
Open-Meteo API -> data/raw (JSON) -> data/clean (CSV) -> data/model (Excel) -> Power BI Desktop
                                                                                    |
                                        ứng dụng web / app <- truy vấn DAX --------+
```

## Công nghệ sử dụng

| Vai trò | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.12 / 3.13 |
| Nguồn dữ liệu | Open-Meteo Historical Weather API, requests |
| Xử lý dữ liệu | pandas, openpyxl |
| Giao diện web | Streamlit, Plotly |
| Giao diện app | CustomTkinter, Matplotlib |
| Phân tích, dashboard | Power BI Desktop, DAX, Power Query M |
| Kết nối Python với Power BI | ADOMD.NET, pythonnet |

## Cấu trúc thư mục

```text
run_web.py          Khởi động bản web
run_app.py          Khởi động bản app
config.py           Cấu hình: đường dẫn, thành phố, biến thời tiết
requirements.txt    Thư viện cần cài
src/                Xử lý dữ liệu (dùng chung)
  collector.py        Bước 1: thu thập
  cleaner.py          Bước 2: làm sạch
  modeler.py          Bước 3: lược đồ sao
  pipeline_state.py   Theo dõi phiên bản, kiểm tra và lưu kết quả từng bước
  powerbi.py          Bước 4: sinh file cho Power BI
  pbi_query.py        Bước 5: truy vấn DAX
views/              Các trang của bản web
app/                Các tab của bản app
data/               Dữ liệu sinh ra khi chạy
powerbi/            Báo cáo Power BI (.pbix) và các file sinh ra
```

## Yêu cầu

- Windows 10/11 64-bit
- Python 3.12 hoặc 3.13 (bản 64-bit, có tcl/tk)
- Power BI Desktop
- ADOMD.NET, chỉ cần cho chức năng Truy vấn DAX

## Cài đặt

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Chạy ứng dụng

```powershell
streamlit run run_web.py    # bản web, mở tại http://localhost:8501
python run_app.py           # bản app
python -m app.tab_collect   # chạy thử riêng một tab của bản app
```

Làm lần lượt 5 bước theo thứ tự trên giao diện. Sửa code hay cấu hình ở bước nào thì chạy lại từ bước đó trở về sau.

### Khi đã có dữ liệu

- Nếu đã có JSON trong `data/raw/` nhưng chưa có `data/pipeline_state.json`, hãy chạy **bước 2 rồi bước 3**. Không cần thu thập lại.
- Nếu tải thất bại toàn bộ, ứng dụng giữ đợt hiện hành. Nếu chỉ tải được một phần, bước 2 chỉ dùng những thành phố vừa tải thành công. Bản JSON trước đó nằm trong `data/raw_previous/`.
- Web và Desktop cho xem kết quả cũ kèm cảnh báo. Để xuất CSV, hãy làm sạch lại. Để xuất mô hình và mở Power BI từ ứng dụng, hãy xây dựng lại mô hình từ dữ liệu sạch hiện hành.
- Web dùng Streamlit 1.68 trở lên để kiểm tra lại phiên bản khi bấm tải. Nếu một giao diện khác vừa thay dữ liệu, hãy tải lại trang hoặc chuyển lại tab để xem trạng thái mới.

### Kiểm thử hồi quy

Nếu có bộ kiểm thử cục bộ trong `tests/`, chạy `python -m unittest discover -s tests -v` từ môi trường ảo của dự án. Bộ kiểm thử dùng thư mục tạm, giả lập API và DAX. Các ca giao diện Desktop cần môi trường có Tk.

## Power BI

1. Mở `powerbi/weather_model.pbids`, chọn cả 4 bảng, kiểm tra kiểu dữ liệu trong Power Query.
2. Tạo quan hệ một - nhiều từ các bảng Dim tới `Fact_ThoiTiet`, đánh dấu `Dim_Ngay` là bảng ngày.
3. Dán `powerbi/measures.dax` vào chế độ Truy vấn DAX, chạy rồi cập nhật mô hình.
4. Dựng dashboard trong `powerbi/BaoCao_ThoiTiet.pbix`.
5. Khi có dữ liệu mới: chạy lại bước 1-3 trên ứng dụng, rồi bấm Làm mới trong Power BI.

## Mô hình dữ liệu

| Bảng | Khoá | Nội dung |
|---|---|---|
| `Fact_ThoiTiet` | `NgayKey`, `MaTP`, `MaThoiTiet` | Nhiệt độ, lượng mưa, độ ẩm, gió, giờ nắng theo ngày |
| `Dim_Ngay` | `NgayKey` | Ngày, năm, quý, tháng, thứ, mùa |
| `Dim_ThanhPho` | `MaTP` | Tên, vùng, vĩ độ, kinh độ, độ cao |
| `Dim_ThoiTiet` | `MaThoiTiet` | Mô tả và nhóm thời tiết (mã WMO) |

## Nguồn dữ liệu

Weather data by [Open-Meteo.com](https://open-meteo.com/), giấy phép CC BY 4.0. Bản miễn phí giới hạn 600 lượt gọi/phút và 10.000 lượt/ngày, chỉ dùng phi thương mại.

## Nhóm thực hiện

| Họ và tên | MSSV | Nhiệm vụ |
|---|---|---|
| | | |
| | | |
| | | |
