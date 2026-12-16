"""TAB 2 - CHUẨN BỊ DỮ LIỆU (app))."""
import json
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

import config
from src import cleaner, pipeline_state
from app.widgets import BackgroundTask, DataTable, set_textbox

class CleanTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.df = None
        self.version = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        #Hàng nút
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew")
        self.run_button = ctk.CTkButton(top, text=" Làm sạch dữ liệu", height=36, command=self.start_clean)
        self.run_button.pack(side="left")
        self.export_button = ctk.CTkButton(top, text=" Xuất CSV...", height=36, fg_color="gray",
                                         command=self.export_csv, state="disabled")
        self.export_button.pack(side="left", padx=8)
        self.period_label = ctk.CTkLabel(top, text="")
        self.period_label.pack(side="left", padx=12)

        # 4 ô số liệu
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.grid(row=1, column=0, sticky="ew", pady=10)
        self.card_values = {}
        for i, (key, title) in enumerate([
            ("so_dong_ban_dau", "Số dòng ban đầu"),
            ("so_dong_sau_lam_sach", "Số dòng sau làm sạch"),
            ("so_dong_trung_da_xoa", "Dòng trùng đã xoá"),
            ("so_thanh_pho", "Số thành phố"),
        ]):
            card = ctk.CTkFrame(cards)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            cards.grid_columnconfigure(i, weight=1)
            ctk.CTkLabel(card, text=title).pack(anchor="w", padx=12, pady=(8, 0))
            value = ctk.CTkLabel(card, text="–", font=ctk.CTkFont(size=26, weight="bold"))
            value.pack(anchor="w", padx=12, pady=(0, 8))
            self.card_values[key] = value

        # Báo cáo chi tiết + lọc
        middle = ctk.CTkFrame(self, fg_color="transparent")
        middle.grid(row=2, column=0, sticky="ew")
        middle.grid_columnconfigure(0, weight=1)
        self.report_box = ctk.CTkTextbox(middle, height=110)
        self.report_box.grid(row=0, column=0, sticky="ew")
        filter_bar = ctk.CTkFrame(middle, fg_color="transparent")
        filter_bar.grid(row=1, column=0, sticky="w", pady=(8, 0))
        ctk.CTkLabel(filter_bar, text="Lọc theo thành phố:").pack(side="left")
        self.city_menu = ctk.CTkOptionMenu(filter_bar, values=["Tất cả"], command=self.apply_filter)
        self.city_menu.pack(side="left", padx=8)

        self.table = DataTable(self)
        self.table.grid(row=3, column=0, sticky="nsew", pady=(6, 0))

    def start_clean(self):
        if not list(config.RAW_DIR.glob("*.json")):
            messagebox.showwarning("Chưa có dữ liệu", "Hãy thu thập dữ liệu ở tab 1 trước.")
            return
        self.run_button.configure(state="disabled", text="Đang xử lý...")

        def on_done(_result):
            self.run_button.configure(state="normal", text=" Làm sạch dữ liệu")
            self.refresh()

        def on_error(error):
            self.run_button.configure(state="normal", text=" Làm sạch dữ liệu")
            self.refresh()
            messagebox.showerror("Lỗi khi làm sạch", str(error))

        BackgroundTask(self, task=lambda report: cleaner.run(), on_done=on_done, on_error=on_error).start()

    def refresh(self):
        """Đọc lại dữ liệu sạch và báo cáo từ file (nếu đã có)."""
        self.version = pipeline_state.clean_version()
        self.export_button.configure(state="normal" if self.version else "disabled")
        try:
            with open(config.QUALITY_FILE, encoding="utf-8") as f:
                report = json.load(f)
            self.df = cleaner.load_clean()
        except (OSError, ValueError):
            self.period_label.configure(text="Không đọc được dữ liệu sạch. Hãy chạy bước 2.")
            self.export_button.configure(state="disabled")
            self.version = None
            self.df = None
            self.table.clear()
            set_textbox(self.report_box, "")
            for label in self.card_values.values():
                label.configure(text="–")
            return

        for key, label in self.card_values.items():
            label.configure(text=f"{report[key]:,}")
        self.period_label.configure(text=f"Khoảng thời gian: {report['tu_ngay']} - {report['den_ngay']}")
        if not self.version:
            self.period_label.configure(text=pipeline_state.STALE_CLEAN)

        def fmt(counts):
            """{'DoAm': 3, 'GioMax': 0} -> 'DoAm: 3' ; không có gì -> 'không có'."""
            items = [f"{col}: {n}" for col, n in counts.items() if n > 0]
            return ", ".join(items) if items else "không có"

        lines = ["Giá trị thiếu trước xử lý:  " + fmt(report["gia_tri_thieu_truoc"]),
                 "Giá trị thiếu sau xử lý:   " + fmt(report["gia_tri_thieu_sau"]),
                 "Giá trị ngoài khoảng hợp lý (đã loại): " + fmt(report["gia_tri_bat_thuong"])]
        set_textbox(self.report_box, "\n".join(lines))

        choices = ["Tất cả"] + sorted(self.df["MaTP"].unique())
        self.city_menu.configure(values=choices)
        if self.city_menu.get() not in choices:
            self.city_menu.set("Tất cả")
        self.apply_filter(self.city_menu.get())

    def apply_filter(self, city):
        if self.df is None:
            return
        view = self.df if city == "Tất cả" else self.df[self.df["MaTP"] == city]
        self.table.show(view)

    def export_csv(self):
        if not self.version or self.version != pipeline_state.clean_version():
            self.refresh()
            messagebox.showwarning("Dữ liệu đã thay đổi", "Kiểm tra lại dữ liệu ở bước 2 trước khi xuất.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="weather_clean.csv",
                                            filetypes=[("CSV", "*.csv")])
        if path:   # người dùng bấm Huỷ thì path là chuỗi rỗng
            try:
                data = pipeline_state.download_file(config.CLEAN_FILE, self.version)
                Path(path).write_bytes(data)
            except (OSError, ValueError) as error:
                self.refresh()
                messagebox.showerror("Không thể xuất CSV", str(error))
                return
            messagebox.showinfo("Đã lưu", path)

if __name__ == "__main__":
    window = ctk.CTk()
    window.geometry("1200x750")
    tab = CleanTab(window)
    tab.pack(fill="both", expand=True, padx=16, pady=16)
    tab.refresh()
    window.mainloop()
