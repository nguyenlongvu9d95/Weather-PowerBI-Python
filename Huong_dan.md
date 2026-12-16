# Hướng dẫn xây dựng ứng dụng và sử dụng Power BI

Tài liệu này giải thích dự án làm gì, được xây dựng theo thứ tự nào, cách chạy ứng dụng và các bước làm trong Power BI Desktop. Đọc lần lượt từ trên xuống là hiểu toàn bộ dự án.


## 1. Tổng quan

Dự án thu thập dữ liệu thời tiết lịch sử theo ngày của 9 thành phố Việt Nam, xử lý bằng Python, rồi đưa vào Power BI Desktop để phân tích và dựng dashboard.

9 thành phố, chia theo vùng:

- Miền Bắc: Hà Nội, Hải Phòng, Sa Pa
- Miền Trung: Huế, Đà Nẵng, Nha Trang
- Tây Nguyên: Đà Lạt
- Miền Nam: TP. Hồ Chí Minh, Cần Thơ

Ứng dụng có hai giao diện, dùng chung một phần xử lý dữ liệu:

- Bản web, làm bằng Streamlit, chạy trong trình duyệt.
- Bản app, làm bằng CustomTkinter, là một cửa sổ trên máy tính.

Luồng dữ liệu đi qua 5 bước:

```text
1. Thu thập     Open-Meteo API      -> data/raw/*.json
2. Chuẩn bị     làm sạch bằng pandas -> data/clean/weather_clean.csv
3. Mô hình hoá  lược đồ sao          -> data/model/weather_model.xlsx
4. Kết nối      sinh file cho Power BI, Power BI đọc file Excel, dựng dashboard
5. Truy vấn     ứng dụng gửi truy vấn DAX vào Power BI đang mở, nhận kết quả về
```

Ý tưởng chính: Python lo phần thu thập và chuẩn bị dữ liệu, Power BI lo phần phân tích và trực quan hoá, rồi Python lấy lại kết quả phân tích từ Power BI để hiển thị trong ứng dụng.


## 2. Chuẩn bị môi trường

Phần mềm cần cài:

- Python 3.12 hoặc 3.13, bản 64-bit. Khi cài nhớ tích "Add Python to PATH" và "tcl/tk and IDLE" (cần cho bản app).
- Visual Studio Code, cài thêm extension Python (đi kèm Pylance).
- Power BI Desktop (miễn phí, tải từ Microsoft Store hoặc trang của Microsoft).
- ADOMD.NET, chỉ cần cho bước 5 (Truy vấn DAX). Nhiều máy đã có sẵn tại `C:\Program Files\Microsoft.NET\ADOMD.NET\160`. Nếu chưa có thì tải gói ADOMD.NET từ trang của Microsoft.

Tạo môi trường ảo và cài thư viện. Mở terminal trong thư mục dự án rồi chạy:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Các thư viện trong `requirements.txt`:

- streamlit: giao diện web
- customtkinter: giao diện app
- matplotlib: biểu đồ trong app
- plotly: biểu đồ trong web
- pandas: xử lý dữ liệu
- requests: gọi API
- openpyxl: xuất file Excel
- pythonnet: cho Python dùng thư viện .NET (ADOMD.NET), chỉ cài trên Windows

Mỗi lần mở terminal mới để làm việc với dự án, nhớ chạy lại `.venv\Scripts\activate`.


## 3. Cấu trúc dự án

```text
run_web.py          Khởi động bản web
run_app.py          Khởi động bản app
config.py           Cấu hình chung
requirements.txt    Danh sách thư viện
src/                Phần xử lý dữ liệu, dùng chung cho cả hai giao diện
  collector.py        Bước 1: thu thập
  cleaner.py          Bước 2: làm sạch
  modeler.py          Bước 3: lược đồ sao
  pipeline_state.py   Quản lý phiên bản và ghi kết quả của từng bước
  powerbi.py          Bước 4: sinh file cho Power BI
  pbi_query.py        Bước 5: truy vấn DAX
views/              Các trang của bản web (trang chủ và 5 trang ứng với 5 bước)
app/                Các tab của bản app
  widgets.py          Thành phần dùng chung: bảng, biểu đồ, chạy tác vụ nền
  tab_collect.py ...  Mỗi file là một tab ứng với một bước
data/               Dữ liệu sinh ra khi chạy (không đưa lên Git)
powerbi/            File báo cáo .pbix và các file sinh cho Power BI
```

Nguyên tắc tổ chức: một phần xử lý, hai giao diện. Mọi logic xử lý nằm trong `src/`. Các trang trong `views/` và các tab trong `app/` chỉ lo hiển thị và gọi hàm trong `src/`. Nhờ vậy sửa cách xử lý ở một chỗ thì cả hai giao diện cùng thay đổi.


## 4. Xây dựng ứng dụng

Thứ tự viết code: cấu hình trước, rồi phần xử lý, cuối cùng mới đến giao diện. Mỗi file trong `src/` có thể chạy thử riêng bằng lệnh `python -m src.ten_file` (chạy từ thư mục gốc của dự án).

### 4.1. config.py: cấu hình chung

Chứa mọi thứ dùng chung để không phải viết lặp lại ở nhiều file:

- Các đường dẫn thư mục (`data/raw`, `data/clean`, `data/model`, `powerbi`). Thư mục chưa có thì tự tạo.
- Địa chỉ API và múi giờ `Asia/Bangkok`.
- Danh sách 9 biến thời tiết cần lấy: mã thời tiết, nhiệt độ cao nhất, thấp nhất, trung bình, lượng mưa, số giờ mưa, gió mạnh nhất, độ ẩm trung bình, thời gian nắng.
- Danh sách 9 thành phố, mỗi thành phố có mã, tên, vùng, vĩ độ, kinh độ.
- Bảng mã thời tiết WMO: đổi mã số (0, 1, 61, 95...) thành mô tả và nhóm (Nắng, Mây, Mưa, Dông...).
- Ngưỡng ngày mưa: lượng mưa từ 1 mm trở lên tính là ngày mưa.

Muốn thêm thành phố chỉ cần thêm một dòng vào danh sách thành phố. Chú ý mỗi thành phố phải có tọa độ riêng. Nếu chép trùng tọa độ, các thành phố sẽ có dữ liệu giống hệt nhau.

### 4.2. src/collector.py: thu thập dữ liệu

- Hàm `fetch_city` gọi Open-Meteo Historical Weather API cho một thành phố trong một khoảng ngày, nhận về JSON.
- Nếu API báo lỗi 429 (gọi quá nhiều lần trong một phút), hàm tự chờ 60 giây rồi thử lại, tối đa 3 lần.
- Hàm `collect` tải từng thành phố vào thư mục tạm, nghỉ 0,5 giây giữa các lần gọi. Ứng dụng kiểm tra `daily.time` theo lịch yêu cầu và độ dài của 9 mảng dữ liệu. Từng giá trị đo có thể trống để bước 2 xử lý.
- Nếu không có phản hồi hợp lệ, dữ liệu hiện hành được giữ nguyên. Nếu tải thành công một phần, chỉ JSON mới hợp lệ được đưa vào `data/raw/`. Bản trước đó được giữ trong `data/raw_previous/` đến lần đổi đợt tiếp theo.
- Để khôi phục thủ công, đóng cả hai giao diện, sao lưu JSON hiện hành ra ngoài, rồi thay toàn bộ JSON trong `data/raw/` bằng bản sao từ `data/raw_previous/`. Chạy lại bước 2 và 3.
- Hàm nhận một tham số `on_progress` để báo tiến độ ra giao diện (web hoặc app tự quyết cách hiển thị).

Giới hạn của API miễn phí: 600 lượt mỗi phút, 5.000 lượt mỗi giờ, 10.000 lượt mỗi ngày. Lấy nhiều năm thì mỗi thành phố tính thành nhiều lượt, nên lấy 4 năm cho 9 thành phố có thể mất 1 đến 2 phút.

Dữ liệu lịch sử của API trễ khoảng 5 ngày, nên ô chọn ngày trên giao diện chỉ cho chọn đến "hôm nay trừ 6 ngày".

### 4.3. src/cleaner.py: chuẩn bị dữ liệu

Hàm `load_raw` đọc tất cả file JSON, thêm cột mã thành phố (lấy từ tên file) và độ cao, ghép thành một bảng duy nhất.

Hàm `clean` làm sạch theo 8 bước:

1. Đổi tên cột tiếng Anh sang tên tiếng Việt không dấu (ví dụ `temperature_2m_mean` thành `NhietDoTB`) để dễ dùng trong Power BI.
2. Ép kiểu: cột ngày thành kiểu ngày, các cột đo thành kiểu số. Giá trị lỗi thành ô trống.
3. Đổi đơn vị thời gian nắng từ giây sang giờ.
4. Xoá dòng trùng (cùng thành phố, cùng ngày).
5. Giá trị nằm ngoài khoảng hợp lý (ví dụ độ ẩm lớn hơn 100) bị coi là thiếu.
6. Lượng mưa và số giờ mưa thiếu được tính bằng 0. Các số đo khác được nội suy theo thời gian trong mỗi thành phố. Mã thời tiết được điền từ mã trước đó hoặc mã tiếp theo nếu thiếu ở đầu chuỗi. Nếu cả thành phố thiếu mã, ứng dụng nêu tên thành phố, dừng làm sạch và giữ nguyên CSV cùng báo cáo chất lượng trước đó.
7. Tạo cột mới: biên độ nhiệt (cao nhất trừ thấp nhất) và cột ngày mưa (1 là có mưa, 0 là không).
8. Làm tròn số cho gọn.

Kết quả lưu ra `data/clean/weather_clean.csv`, kèm một báo cáo chất lượng `quality_report.json` ghi lại số dòng ban đầu, số dòng trùng, số giá trị thiếu, số giá trị bất thường của từng cột.

### 4.4. src/modeler.py: mô hình lược đồ sao

Tách bảng dữ liệu sạch thành 4 bảng theo mô hình lược đồ sao (star schema), là cách tổ chức Power BI làm việc tốt nhất:

- `Fact_ThoiTiet` (bảng sự kiện): mỗi dòng là một thành phố trong một ngày, gồm các khoá `NgayKey`, `MaTP`, `MaThoiTiet` và các số đo (nhiệt độ, lượng mưa, độ ẩm, gió, giờ nắng, ngày mưa...).
- `Dim_Ngay` (bảng chiều thời gian): mỗi dòng là một ngày liên tục, gồm khoá `NgayKey` dạng yyyymmdd, ngày, năm, quý, tháng, tên tháng, thứ, tên thứ, mùa.
- `Dim_ThanhPho` (bảng chiều thành phố): mã, tên, vùng, vĩ độ, kinh độ, độ cao.
- `Dim_ThoiTiet` (bảng chiều thời tiết): mã WMO, mô tả, nhóm thời tiết.

Hai giao diện gọi `modeler.run()` để xây dựng, kiểm tra và xuất mô hình. Nếu khóa trong Fact không có ở bảng Dim tương ứng, hoặc khóa chiều trống hay trùng, ứng dụng hiển thị bảng, cột và lỗi rồi dừng trước khi ghi. Hàm `export` cũng kiểm tra khóa khi gọi trực tiếp. Kết quả hợp lệ gồm 4 CSV và một file Excel `data/model/weather_model.xlsx` có 4 sheet.

#### Trạng thái dùng chung giữa Web và Desktop

Ứng dụng ghi mã đợt, phiên bản sạch và mã băm SHA-256 vào `data/pipeline_state.json`. Thu thập thành công sẽ yêu cầu chạy lại bước 2 và 3. Mỗi lần làm sạch thành công sẽ yêu cầu chạy lại bước 3, kể cả khi số dòng giữ nguyên. Nếu đã có JSON từ phiên bản cũ, bắt đầu từ bước 2 để tạo thông tin phiên bản.

Khi kết quả cũ hoặc chưa xác minh, ứng dụng cho xem kèm cảnh báo và khóa các thao tác xuất tương ứng. Nếu đang mở cả hai giao diện, tải lại trang Web hoặc chuyển lại tab Desktop để thấy trạng thái mới. Sau khi xuất mô hình, bấm **Làm mới (Refresh)** trong Power BI Desktop. Các tệp mở trực tiếp bên ngoài ứng dụng không chịu kiểm soát của các nút này.

### 4.5. src/powerbi.py: chuẩn bị cho Power BI

Power BI Desktop không có API để chương trình khác điều khiển, nên Python giao tiếp với nó qua các file mà Power BI đọc được. Bốn hàm `create_pbids`, `create_dax_script`, `create_theme`, `create_m_queries` sinh 4 file vào thư mục `powerbi/`:

- `weather_model.pbids`: file kết nối nguồn dữ liệu, chứa đường dẫn tuyệt đối tới file Excel. Nhấp đúp là Power BI mở ra và hiện ngay 4 bảng để chọn.
- `measures.dax`: script DAX chứa sẵn 14 measure, dán vào Power BI là tạo được cả 14 phép tính một lần.
- `theme_thoi_tiet.json`: chủ đề màu sắc và phông chữ cho báo cáo.
- `power_query.m`: code Power Query để đọc các file CSV, là cách kết nối dự phòng thay cho file Excel.

14 measure gồm:

- Tổng hợp cơ bản: Số ngày quan sát, Nhiệt độ TB, Nhiệt độ cao nhất, Nhiệt độ thấp nhất, Biên độ nhiệt TB, Tổng lượng mưa, Số ngày mưa, Tỷ lệ ngày mưa, Độ ẩm TB, Giờ nắng TB mỗi ngày.
- Có điều kiện: Số ngày nắng nóng (nhiệt độ cao nhất từ 35 độ C trở lên).
- Theo thời gian: Nhiệt độ TB năm trước, Chênh lệch nhiệt độ so với năm trước, Lượng mưa lũy kế năm.

Ngoài ra còn có hàm mở Power BI (`open_in_powerbi`) và hàm tìm Power BI đang chạy (`find_local_instances`). Hàm thứ hai đọc số cổng mạng mà Power BI ghi vào file `msmdsrv.port.txt` mỗi khi mở một file báo cáo. Số cổng này dùng cho bước 5.

Chỉ cần bấm tạo các file này một lần khi dựng báo cáo. Phải tạo lại khi sang máy mới, khi di chuyển thư mục dự án, hoặc khi sửa danh sách measure hay theme trong code. Khi chỉ cập nhật dữ liệu thì không cần tạo lại.

### 4.6. src/pbi_query.py: truy vấn DAX vào Power BI

Bên trong Power BI Desktop có một máy chủ dữ liệu Analysis Services chạy ngầm, giữ mô hình dữ liệu và lắng nghe tại `localhost:<cổng>`. File này kết nối vào máy chủ đó để gửi truy vấn:

- `find_adomd_folder` tìm thư viện ADOMD.NET trên máy.
- `load_adomd` nạp thư viện đó vào Python nhờ pythonnet.
- `run_dax` mở kết nối, gửi truy vấn, đọc kết quả, đóng kết nối, rồi trả về một DataFrame của pandas.

Có 5 truy vấn mẫu: số liệu theo thành phố, theo tháng, 10 ngày mưa nhiều nhất, danh sách bảng và danh sách measure trong mô hình.

Lưu ý: truy vấn chạy trên toàn bộ mô hình, không phụ thuộc bộ lọc đang chọn trên dashboard, và trả về số thô (ví dụ 0.6 chứ không phải 60%).

### 4.7. Giao diện web (Streamlit)

Streamlit chạy lại toàn bộ file trang mỗi khi người dùng thao tác. Vì vậy code trang viết như một script từ trên xuống, và dữ liệu cần giữ lại giữa các lần chạy phải lưu vào `st.session_state`.

- `run_web.py`: cài đặt trang và tạo menu 6 mục bằng `st.navigation`, mỗi mục là một file trong `views/`.
- `views/0_Trang_chu.py`: giới thiệu dự án và các liên kết tới từng bước.
- `views/1_Thu_thap_du_lieu.py`: chọn thành phố và khoảng ngày, bấm thu thập, hiện tiến độ và bảng kết quả.
- `views/2_Chuan_bi_du_lieu.py`: chạy làm sạch, hiện các chỉ số chất lượng, bảng giá trị thiếu, bảng dữ liệu sạch và bảng thống kê mô tả.
- `views/3_Mo_hinh_du_lieu.py`: xây dựng mô hình, vẽ sơ đồ lược đồ sao, xem từng bảng, xem nhanh vài biểu đồ bằng Plotly.
- `views/4_Ket_noi_Power_BI.py`: tạo các file cho Power BI, nút mở Power BI, xem và tải từng file.
- `views/5_Truy_van_DAX.py`: chọn phiên Power BI đang mở, chọn hoặc tự viết truy vấn, chạy và xem kết quả dạng bảng và biểu đồ.

### 4.8. Giao diện app (CustomTkinter)

Bản app có cùng 5 chức năng như bản web, mỗi chức năng là một tab. Khác biệt chính so với web:

- App chạy theo sự kiện: chương trình đứng chờ trong vòng lặp `mainloop()`, người dùng bấm nút thì hàm tương ứng được gọi.
- Việc lâu (gọi API, làm sạch, truy vấn) không được chạy thẳng trong hàm của nút, nếu không cửa sổ sẽ bị treo. Lớp `BackgroundTask` trong `app/widgets.py` chạy việc đó ở một luồng phụ, gửi tin nhắn tiến độ qua một hàng đợi, và cửa sổ cứ 100 mili giây lại kiểm tra hàng đợi để cập nhật giao diện.
- Chỉ được cập nhật giao diện từ luồng chính, không được cập nhật từ luồng phụ.

Các file:

- `app/widgets.py`: `DataTable` (bảng dữ liệu dựa trên ttk.Treeview), `BackgroundTask` (chạy tác vụ nền), `ChartFrame` (khung chứa biểu đồ Matplotlib).
- `app/tab_collect.py`, `tab_clean.py`, `tab_model.py`, `tab_powerbi.py`, `tab_dax.py`: 5 tab ứng với 5 bước. Mỗi file chạy thử riêng được, ví dụ `python -m app.tab_collect`.
- `run_app.py`: tạo cửa sổ chính chứa 5 tab. Khi chuyển tab, tab mới được làm mới để luôn hiển thị dữ liệu mới nhất.


## 5. Chạy ứng dụng

Kích hoạt môi trường ảo rồi chạy một trong hai lệnh:

```powershell
streamlit run run_web.py     # bản web, tự mở trình duyệt tại http://localhost:8501
python run_app.py            # bản app
```

Lần đầu chạy Streamlit có thể hỏi email, cứ bấm Enter để bỏ qua.

Làm lần lượt 5 bước trên giao diện:

1. Thu thập dữ liệu: chọn các thành phố và khoảng ngày (ví dụ 01/01/2022 đến 31/12/2025), bấm thu thập. Đợi đến khi tất cả thành phố báo thành công.
2. Chuẩn bị dữ liệu: bấm làm sạch, xem báo cáo chất lượng. Số dòng nên bằng số thành phố nhân số ngày, và không còn giá trị thiếu.
3. Mô hình dữ liệu: bấm xây dựng mô hình và xuất file. Nếu báo lỗi không ghi được file thì đóng file Excel đang mở rồi làm lại.
4. Kết nối Power BI: bấm tạo các file cho Power BI, rồi bấm mở Power BI Desktop. Tiếp theo làm trong Power BI theo mục 6.
5. Truy vấn DAX: làm sau khi đã có báo cáo Power BI với đủ 14 measure (xem mục 6.8).

Sửa code hoặc cấu hình ở bước nào thì chạy lại từ bước đó trở về sau.


## 6. Sử dụng Power BI Desktop

### 6.1. Tải dữ liệu

1. Mở file `powerbi/weather_model.pbids` (bấm nút Mở Power BI Desktop ở bước 4 của ứng dụng, hoặc nhấp đúp file).
2. Cửa sổ Bộ điều hướng hiện file Excel với 4 sheet. Tích cả 4 bảng: `Fact_ThoiTiet`, `Dim_Ngay`, `Dim_ThanhPho`, `Dim_ThoiTiet`.
3. Bấm Chuyển đổi dữ liệu (không bấm Tải) để kiểm tra trước trong Power Query.

### 6.2. Kiểm tra trong Power Query

1. Vào thẻ Xem, bật Chất lượng cột, Phân bổ cột, Hồ sơ cột. Kiểm tra không cột nào có lỗi hay giá trị trống.
2. Kiểm tra kiểu dữ liệu ở biểu tượng bên trái tên mỗi cột:
   - `Dim_Ngay[Ngay]` phải là kiểu Ngày (biểu tượng lịch). Nếu đang là Ngày/Giờ thì bấm vào biểu tượng và chọn Ngày.
   - Các cột khoá `NgayKey` và `MaThoiTiet` là Số nguyên, `MaTP` là Văn bản.
   - Các cột số đo (nhiệt độ, lượng mưa, độ ẩm...) là Số thập phân.
3. Khi đổi kiểu, nếu Power BI hiện hộp thoại "Thay đổi loại cột", chọn Thay thế bước hiện tại để không tạo thêm bước thừa.
4. Bấm Trang chủ, chọn Đóng và áp dụng.

### 6.3. Mô hình hoá

1. Chuyển sang dạng xem Mô hình (biểu tượng thứ ba ở thanh bên trái). Power BI thường tự tạo quan hệ vì tên cột khoá trùng nhau. Kiểm tra đủ 3 quan hệ một - nhiều, hướng lọc Đơn:
   - `Dim_Ngay[NgayKey]` tới `Fact_ThoiTiet[NgayKey]`
   - `Dim_ThanhPho[MaTP]` tới `Fact_ThoiTiet[MaTP]`
   - `Dim_ThoiTiet[MaThoiTiet]` tới `Fact_ThoiTiet[MaThoiTiet]`
   Nếu thiếu thì kéo cột khoá từ bảng Dim thả vào cột cùng tên ở bảng Fact.
2. Chọn bảng `Dim_Ngay`, vào Công cụ bảng, chọn Đánh dấu là bảng ngày, chọn cột `Ngay`. Bước này bắt buộc để các measure theo thời gian (năm trước, lũy kế năm) chạy đúng.
3. Chọn cột `Dim_Ngay[TenThang]`, vào Công cụ cột, chọn Sắp xếp theo cột, chọn `Thang`. Nếu không làm, tên tháng sẽ xếp theo bảng chữ cái thay vì từ tháng 1 đến tháng 12. Làm tương tự cho `TenThu` sắp theo `ThuTrongTuan`.
4. Với các cột số không dùng để cộng (`Nam`, `Thang`, `NgayKey`, `ViDo`, `KinhDo`, `DoCao`...), chọn cột rồi đặt Tóm tắt là Không tóm tắt. Nếu không, khi kéo cột Năm vào biểu đồ, Power BI sẽ cộng các năm lại thành "Tổng của Nam".
5. Chọn `Dim_ThanhPho[TenTP]`, đặt Danh mục dữ liệu là Thành phố; `ViDo` là Vĩ độ; `KinhDo` là Kinh độ.
6. Ẩn các cột khoá trong `Fact_ThoiTiet` (chuột phải, chọn Ẩn trong dạng xem báo cáo), để khi dựng báo cáo người dùng lấy cột từ bảng Dim.
7. Tạo phân cấp ngày trong `Dim_Ngay`: Nam, Quy, TenThang.

### 6.4. Lưu file báo cáo

Lưu ngay sau khi xong phần mô hình hoá, và lưu thường xuyên trong lúc làm: File, Lưu dưới dạng, chọn thư mục `powerbi/` của dự án, đặt tên `BaoCao_ThoiTiet.pbix`.

### 6.5. Thêm 14 measure

1. Lấy nội dung file `measures.dax`: ở bản web vào trang 4, mở mục measures.dax và bấm nút sao chép ở góc khung code; ở bản app vào tab 4 và bấm sao chép nội dung.
2. Trong Power BI, chuyển sang dạng xem Truy vấn DAX (biểu tượng DAX ở thanh bên trái), dán vào, bấm Chạy (F5). Phía dưới hiện bảng kết quả theo thành phố. Đây chỉ là chạy thử.
3. Bấm Cập nhật mô hình với các thay đổi ở phía trên trình soạn thảo. Lúc này 14 measure mới thật sự được lưu vào mô hình, nằm trong bảng `Fact_ThoiTiet` ở ngăn Dữ liệu.
4. Định dạng measure: chọn từng measure trong ngăn Dữ liệu, vào Công cụ đo lường. Nhiệt độ để 1 chữ số thập phân, Tỷ lệ ngày mưa để dạng phần trăm, lượng mưa không có số lẻ.

Lưu ý: kết quả trong dạng xem Truy vấn DAX luôn là số thô (ví dụ 0.6), không theo định dạng vừa đặt. Định dạng chỉ thấy khi đưa measure lên biểu đồ hoặc thẻ trong dạng xem Báo cáo.

### 6.6. Áp dụng theme

Vào Xem, chọn Chủ đề, chọn Duyệt tìm chủ đề, chọn file `powerbi/theme_thoi_tiet.json`. Màu sắc của mọi biểu đồ đổi theo một bộ màu thống nhất.

### 6.7. Dựng dashboard

Chuyển sang dạng xem Báo cáo. Dashboard dùng các hình ảnh trực quan phổ biến, dễ giải thích:

Bộ lọc (slicer) ở thanh bên trái:

- Năm: kéo `Dim_Ngay[Nam]` vào slicer, đổi kiểu thành dạng nút để bấm chọn nhanh.
- Vùng: `Dim_ThanhPho[Vung]`, dạng danh sách.
- Thành phố: `Dim_ThanhPho[TenTP]`, dạng danh sách.

Hàng thẻ số liệu ở trên cùng: Nhiệt độ TB, Tổng lượng mưa, Tỷ lệ ngày mưa, Số ngày nắng nóng. Mỗi thẻ hiện một con số tổng quan và thay đổi theo bộ lọc.

Biểu đồ đường "Nhiệt độ trung bình theo tháng": trục X là `TenThang`, trục Y là measure Nhiệt độ TB, Chú giải là `TenTP`. Mỗi đường là một thành phố, dễ thấy Đà Lạt và Sa Pa mát quanh năm, miền Bắc có mùa đông lạnh rõ rệt, miền Nam nóng đều.

Ma trận "Nhiệt độ trung bình theo thành phố và năm": Hàng là `TenTP`, Cột là `Nam`, Giá trị là Nhiệt độ TB. Thêm định dạng có điều kiện kiểu thang màu cho nền ô (bấm mũi tên cạnh trường Nhiệt độ TB trong phần Giá trị, chọn Định dạng có điều kiện, chọn Màu nền): ô nóng màu đậm, ô mát màu nhạt, nhìn là so sánh được giữa các thành phố và giữa các năm.

Biểu đồ vành khuyên "Tỷ lệ các nhóm thời tiết": Chú giải là `Dim_ThoiTiet[NhomThoiTiet]`, Giá trị là Số ngày quan sát. Cho biết bao nhiêu phần trăm số ngày là nắng, mây, mưa, dông.

Biểu đồ cột "Lượng mưa theo tháng": trục X là `TenThang`, trục Y là Tổng lượng mưa. Thấy rõ mùa mưa của từng vùng khi lọc theo vùng hoặc thành phố.

Mẹo khi dựng:

- Đặt tiêu đề rõ nghĩa cho từng biểu đồ (chọn biểu đồ, vào Định dạng, mục Tiêu đề).
- Bấm thử từng giá trị trên slicer để chắc mọi biểu đồ đều thay đổi theo.
- Bấm vào một phần của biểu đồ (ví dụ một cột) thì các biểu đồ khác lọc theo, gọi là tương tác chéo.

Lưu lại file `.pbix` sau khi dựng xong.

### 6.8. Làm mới dữ liệu

Khi muốn cập nhật dữ liệu (ví dụ thêm năm mới hoặc thêm thành phố):

1. Trên ứng dụng, chạy lại bước 1 (thu thập), bước 2 (làm sạch), bước 3 (xây dựng mô hình và xuất file). Không cần tạo lại các file Power BI ở bước 4.
2. Trong Power BI, vào Trang chủ, bấm Làm mới.

Dashboard tự cập nhật vì file `.pbix` nhớ đường dẫn tới file Excel, mà file Excel được ghi đè đúng chỗ cũ. Đây là điểm đáng trình bày khi demo.

Nếu đã di chuyển thư mục dự án hoặc sang máy khác, Power BI sẽ báo không tìm thấy file. Sửa bằng cách vào Chuyển đổi dữ liệu, chọn Cài đặt nguồn dữ liệu, chọn Thay đổi nguồn và trỏ lại tới file `data/model/weather_model.xlsx` mới.

### 6.9. Truy vấn từ ứng dụng vào Power BI

1. Giữ file `BaoCao_ThoiTiet.pbix` đang mở trong Power BI.
2. Mở bước 5 trên ứng dụng: trang Truy vấn DAX ở bản web, hoặc tab Truy vấn DAX ở bản app (bấm Tìm Power BI đang mở).
3. Chọn phiên Power BI tìm được (phiên mới nhất nằm đầu danh sách).
4. Chọn truy vấn mẫu "Nhiệt độ & lượng mưa theo thành phố", bấm Chạy truy vấn.
5. So kết quả với ma trận trên dashboard (bỏ chọn mọi bộ lọc trước khi so). Số liệu phải khớp, vì cả hai cùng dùng chung các measure trong mô hình.
6. Thử thêm truy vấn "Danh sách measure trong mô hình" để thấy 14 measure vừa tạo.

Mỗi lần mở lại file `.pbix`, Power BI dùng một cổng khác, nên phải tìm lại phiên trên ứng dụng.


## 7. Lỗi thường gặp

`ModuleNotFoundError: No module named 'streamlit'` (hoặc pandas, customtkinter...): chưa kích hoạt môi trường ảo. Chạy `.venv\Scripts\activate` rồi `pip install -r requirements.txt`.

`ModuleNotFoundError: No module named 'config'` hoặc `'app'`: chạy sai cách. Phải đứng ở thư mục gốc dự án và chạy dạng `python -m src.collector` hoặc `python -m app.tab_collect`, không chạy `python src/collector.py`.

`ModuleNotFoundError: No module named 'tkinter'`: bản Python thiếu Tcl/Tk. Chạy lại bộ cài Python, chọn Modify và tích "tcl/tk and IDLE".

API lỗi 400: thường do gõ sai tên biến thời tiết trong `config.py`, hoặc chọn ngày bắt đầu lớn hơn ngày kết thúc.

API lỗi 429: gọi quá giới hạn của API. Code đã tự chờ và thử lại. Nếu vẫn lỗi sau 3 lần thì đợi vài phút (giới hạn theo phút) hoặc đợi sang giờ, sang ngày hôm sau (giới hạn theo giờ, theo ngày), và tránh thu thập lại liên tục.

Các thành phố có dữ liệu giống hệt nhau: tọa độ trong `config.py` bị chép trùng. Sửa tọa độ, khởi động lại ứng dụng rồi thu thập lại.

`PermissionError` khi xuất Excel: file `weather_model.xlsx` đang mở trong Excel. Đóng Excel rồi làm lại.

Measure năm trước hoặc lũy kế năm ra trống: chưa đánh dấu `Dim_Ngay` là bảng ngày, hoặc cột `Ngay` chưa phải kiểu Ngày.

Biểu đồ hiện "Tổng của Nam": cột Năm đang bị cộng. Đặt Tóm tắt của cột `Nam` là Không tóm tắt.

Bước 5 báo không tìm thấy ADOMD.NET: cài gói ADOMD.NET, hoặc đặt biến môi trường `ADOMD_PATH` trỏ tới thư mục chứa file `Microsoft.AnalysisServices.AdomdClient.dll`.

Bước 5 báo chưa cài pythonnet: chạy `pip install "pythonnet>=3.0.5"`. Python 3.13 cần bản từ 3.0.5 trở lên.

Bước 5 không tìm thấy phiên Power BI: phải mở một file `.pbix` có dữ liệu (không phải báo cáo trống), đợi vài giây rồi tìm lại.

Bước 5 báo `Failed to resolve name 'Nhiệt độ TB'`: chưa bấm Cập nhật mô hình ở mục 6.5, nên measure chưa có trong mô hình.

App bị "Not Responding" khi đang chạy: có việc lâu đang chạy thẳng trong hàm của nút. Phải chạy qua `BackgroundTask`.


## 8. Nguồn dữ liệu

Weather data by Open-Meteo.com (https://open-meteo.com/), giấy phép CC BY 4.0. Dữ liệu là dữ liệu tái phân tích ERA5, trễ khoảng 5 ngày so với hiện tại.
