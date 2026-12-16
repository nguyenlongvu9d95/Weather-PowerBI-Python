"""TAB 5 - TRUY VẤN DAX TỚI POWER BI DESKTOP ĐANG MỞ (app)."""
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from src import pbi_query, powerbi
from app.widgets import BackgroundTask, ChartFrame, DataTable

class DaxTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.result = None
        self.grid_columnconfigure((0, 1), weight=1, uniform="half")
        self.grid_rowconfigure(3, weight=1)

        # Chọn phiên Power BI
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        ctk.CTkButton(top, text=" Tìm Power BI đang mở", height=34, command=self.find_instances).pack(side="left")
        ctk.CTkLabel(top, text="Cổng:").pack(side="left", padx=(14, 4))
        self.port_entry = ctk.CTkEntry(top, width=90, placeholder_text="vd 51542")
        self.port_entry.pack(side="left")
        self.status = ctk.CTkLabel(top, text="")
        self.status.pack(side="left", padx=12)

        # Soạn truy vấn
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 4))
        ctk.CTkLabel(bar, text="Truy vấn mẫu:").pack(side="left")
        self.sample_menu = ctk.CTkOptionMenu(bar, values=list(pbi_query.SAMPLE_QUERIES), width=280,
                                             command=self.load_sample)
        self.sample_menu.pack(side="left", padx=8)
        self.run_button = ctk.CTkButton(bar, text=" Chạy truy vấn", command=self.run_query)
        self.run_button.pack(side="right")

        self.query_box = ctk.CTkTextbox(self, height=150, font=ctk.CTkFont(family="Consolas", size=13))
        self.query_box.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.load_sample(self.sample_menu.get())

        # Kết quả: bảng + biểu đồ
        self.table = DataTable(self)
        self.table.grid(row=3, column=0, sticky="nsew", pady=(10, 0), padx=(0, 6))
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=3, column=1, sticky="nsew", pady=(10, 0), padx=(6, 0))
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.value_menu = ctk.CTkOptionMenu(right, values=["(chưa có kết quả)"], command=self.draw_chart)
        self.value_menu.grid(row=0, column=0, sticky="w")
        self.chart = ChartFrame(right)
        self.chart.grid(row=1, column=0, sticky="nsew", pady=(6, 0))

    def find_instances(self):
        running = [i for i in powerbi.find_local_instances() if i["running"]]
        if not running:
            self.status.configure(text="Không thấy Power BI Desktop đang mở file .pbix")
            return
        newest = running[0]
        self.port_entry.delete(0, tk.END)
        self.port_entry.insert(0, str(newest["port"]))
        self.status.configure(text=f"Tìm thấy {len(running)} phiên · dùng phiên mở lúc {newest['modified']}")

    def load_sample(self, name):
        self.query_box.delete("1.0", tk.END)
        self.query_box.insert("1.0", pbi_query.SAMPLE_QUERIES[name])

    def clear_result(self):
        self.result = None
        self.table.clear()
        self.chart.clear()
        self.value_menu.configure(values=[], state="disabled")
        self.value_menu.set("(không có biểu đồ)")

    def run_query(self):
        self.clear_result()
        port_text = self.port_entry.get().strip()
        if not port_text.isdigit():
            self.status.configure(text="Thiếu cổng truy vấn")
            messagebox.showwarning("Thiếu cổng", "Bấm 'Tìm Power BI đang mở' hoặc nhập số cổng.")
            return
        query = self.query_box.get("1.0", tk.END)
        self.status.configure(text="Đang truy vấn...")
        self.run_button.configure(state="disabled", text="Đang chạy...")

        def on_done(df):
            self.run_button.configure(state="normal", text=" Chạy truy vấn")
            self.result = df
            self.status.configure(text=f"Nhận được {len(df)} dòng, {len(df.columns)} cột")
            self.table.show(df)
            numbers = list(df.select_dtypes(include="number").columns)
            if not df.empty and numbers and len(df.select_dtypes(exclude="number").columns):
                self.value_menu.configure(values=numbers, state="normal")
                self.value_menu.set(numbers[0])
                self.draw_chart(numbers[0])

        def on_error(error):
            self.status.configure(text="Truy vấn thất bại")
            self.run_button.configure(state="normal", text=" Chạy truy vấn")
            messagebox.showerror("Lỗi truy vấn", str(error))

        BackgroundTask(self, task=lambda report: pbi_query.run_dax(int(port_text), query),
                       on_done=on_done, on_error=on_error).start()

    def draw_chart(self, value_column):
        df = self.result
        texts = list(df.select_dtypes(exclude="number").columns) if df is not None else []
        if df is None or not texts or value_column not in df.columns:
            return
        ax = self.chart.new_axes()
        ax.bar(df[texts[0]].astype(str), df[value_column], color="#1F77B4")
        ax.set_title(f"{value_column} theo {texts[0]}")
        ax.tick_params(axis="x", rotation=45, labelsize=8)
        self.chart.draw()

if __name__ == "__main__":
    window = ctk.CTk()
    window.geometry("1200x750")
    tab = DaxTab(window)
    tab.pack(fill="both", expand=True, padx=16, pady=16)
    window.mainloop()
