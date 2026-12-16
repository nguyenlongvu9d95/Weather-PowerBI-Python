"""TAB 1 - THU THẬP DỮ LIỆU (app)."""
import json
from datetime import date, datetime, timedelta
from tkinter import messagebox

import customtkinter as ctk
import pandas as pd

import config
from src import collector
from app.widgets import BackgroundTask, DataTable

class CollectTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Cột trái: lựa chọn
        left = ctk.CTkFrame(self)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 10))

        ctk.CTkLabel(left, text="Chọn thành phố", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=12, pady=(12, 4))
        city_box = ctk.CTkScrollableFrame(left, width=200, height=260)
        city_box.pack(fill="x", padx=12)
        self.city_vars = {}
        for city in config.CITIES:
            var = ctk.BooleanVar(value=True)
            ctk.CTkCheckBox(city_box, text=city["name"], variable=var).pack(anchor="w", pady=3)
            self.city_vars[city["id"]] = var

        buttons = ctk.CTkFrame(left, fg_color="transparent")
        buttons.pack(fill="x", padx=12, pady=6)
        ctk.CTkButton(buttons, text="Chọn hết", width=90, command=lambda: self.select_all(True)).pack(side="left")
        ctk.CTkButton(buttons, text="Bỏ hết", width=90, fg_color="gray", command=lambda: self.select_all(False)).pack(side="right")

        latest = date.today() - timedelta(days=6)
        ctk.CTkLabel(left, text="Từ ngày (dd/mm/yyyy)").pack(anchor="w", padx=12, pady=(10, 0))
        self.start_entry = ctk.CTkEntry(left)
        self.start_entry.insert(0, "01/01/2023")
        self.start_entry.pack(fill="x", padx=12)
        ctk.CTkLabel(left, text="Đến ngày (dd/mm/yyyy)").pack(anchor="w", padx=12, pady=(8, 0))
        self.end_entry = ctk.CTkEntry(left)
        self.end_entry.insert(0, min(date(2025, 12, 31), latest).strftime("%d/%m/%Y"))
        self.end_entry.pack(fill="x", padx=12)

        self.run_button = ctk.CTkButton(left, text=" Thu thập dữ liệu", height=38, command=self.start_collect)
        self.run_button.pack(fill="x", padx=12, pady=(16, 8))
        self.progress = ctk.CTkProgressBar(left)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=12, pady=(0, 12))

        # Cột phải: nhật ký + xem dữ liệu thô
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(3, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="Nhật ký", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w")
        self.log = ctk.CTkTextbox(right, height=150)
        self.log.grid(row=1, column=0, sticky="ew", pady=(2, 10))

        bar = ctk.CTkFrame(right, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew")
        ctk.CTkLabel(bar, text="Dữ liệu thô:", font=ctk.CTkFont(weight="bold")).pack(side="left")
        self.file_menu = ctk.CTkOptionMenu(bar, values=["(chưa có)"], command=self.show_raw)
        self.file_menu.pack(side="left", padx=8)
        self.info_label = ctk.CTkLabel(bar, text="")
        self.info_label.pack(side="left", padx=8)

        self.table = DataTable(right)
        self.table.grid(row=3, column=0, sticky="nsew", pady=(6, 0))
        self.refresh()

    # Xử lý sự kiện
    def select_all(self, value):
        for var in self.city_vars.values():
            var.set(value)

    def write_log(self, text):
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def start_collect(self):
        city_ids = [cid for cid, var in self.city_vars.items() if var.get()]
        try:
            start = datetime.strptime(self.start_entry.get().strip(), "%d/%m/%Y").date()
            end = datetime.strptime(self.end_entry.get().strip(), "%d/%m/%Y").date()
        except ValueError:
            messagebox.showerror("Sai định dạng ngày", "Hãy nhập ngày dạng dd/mm/yyyy, ví dụ 01/01/2023.")
            return
        if not city_ids:
            messagebox.showwarning("Chưa chọn", "Hãy chọn ít nhất một thành phố.")
            return
        if start > end:
            messagebox.showerror("Sai khoảng ngày", "'Từ ngày' phải nhỏ hơn 'Đến ngày'.")
            return

        self.run_button.configure(state="disabled", text="Đang thu thập...")
        self.progress.set(0)
        self.log.delete("1.0", "end")
        self.write_log(f"Thu thập {len(city_ids)} thành phố, {start:%d/%m/%Y} - {end:%d/%m/%Y}")

        def on_message(done, message):
            self.progress.set(done / len(city_ids))
            self.write_log(message)

        def on_done(results):
            ok = sum(r["ok"] for r in results)
            self.write_log(f"Hoàn tất: {ok}/{len(results)} thành phố thành công.")
            if not ok:
                self.write_log("Dữ liệu hiện có được giữ nguyên.")
            elif ok < len(results):
                self.write_log("Bước 2 chỉ dùng các thành phố vừa tải thành công.")
            self.run_button.configure(state="normal", text=" Thu thập dữ liệu")
            self.refresh()

        def on_error(error):
            self.run_button.configure(state="normal", text=" Thu thập dữ liệu")
            messagebox.showerror("Lỗi", str(error))

        task = BackgroundTask(
            self,
            task=lambda report: collector.collect(city_ids, start, end, on_progress=report),
            on_done=on_done, on_error=on_error, on_message=on_message,
        )
        task.start()

    def refresh(self):
        """Cập nhật danh sách file JSON thô."""
        names = [p.stem for p in collector.list_raw_files()]
        if names:
            self.file_menu.configure(values=names)
            self.file_menu.set(names[0])
            self.show_raw(names[0])

    def show_raw(self, city_id):
        path = config.RAW_DIR / f"{city_id}.json"
        if not path.exists():
            return
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        name = config.CITY_BY_ID[city_id]["name"]
        self.info_label.configure(text=f"{name} · độ cao {raw.get('elevation')} m · {len(raw['daily']['time'])} ngày")
        self.table.show(pd.DataFrame(raw["daily"]))

if __name__ == "__main__":
    window = ctk.CTk()
    window.geometry("1200x750")
    tab = CollectTab(window)
    tab.pack(fill="both", expand=True, padx=16, pady=16)
    window.mainloop()
