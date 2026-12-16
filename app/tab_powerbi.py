"""TAB 4 - KẾT NỐI POWER BI DESKTOP (app)."""
import os
import sys
from tkinter import messagebox

import customtkinter as ctk

import config
from src import modeler, pipeline_state, powerbi
from app.widgets import set_textbox

# tên hiển thị -> (đường dẫn file, hướng dẫn dùng trong Power BI)
FILES = {
    "File .pbids": (powerbi.PBIDS_FILE, "Nhấp đúp file này hoặc bấm 'Mở Power BI Desktop'."),
    "Script DAX": (powerbi.DAX_FILE, "Power BI → Truy vấn DAX → dán → Chạy → Cập nhật mô hình."),
    "Theme màu": (powerbi.THEME_FILE, "Power BI → Xem → Chủ đề → Duyệt tìm chủ đề → chọn file."),
    "Power Query M": (powerbi.M_FILE, "Truy vấn trống → Trình soạn thảo nâng cao → dán từng truy vấn."),
}

class PowerBITab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew")
        self.create_button = ctk.CTkButton(top, text=" Tạo các file cho Power BI", height=36, command=self.create_files)
        self.create_button.pack(side="left")
        self.open_button = ctk.CTkButton(top, text=" Mở Power BI Desktop", height=36, command=self.open_powerbi)
        self.open_button.pack(side="left", padx=8)
        ctk.CTkButton(top, text=" Mở thư mục powerbi", height=36, fg_color="gray", command=self.open_folder).pack(side="left")
        self.notice = ctk.CTkLabel(top, text="", wraplength=460)
        self.notice.pack(side="left", padx=10)

        self.switch = ctk.CTkSegmentedButton(self, values=list(FILES), command=self.show_file)
        self.switch.grid(row=1, column=0, sticky="w", pady=(14, 4))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew")
        self.hint = ctk.CTkLabel(bar, text="Bấm 'Tạo các file cho Power BI' để bắt đầu.")
        self.hint.pack(side="left")
        self.copy_button = ctk.CTkButton(bar, text=" Sao chép nội dung", width=150, command=self.copy_text)
        self.copy_button.pack(side="right")

        self.textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=13), wrap="none")
        self.textbox.grid(row=3, column=0, sticky="nsew", pady=(6, 0))

    def create_files(self):
        if not config.MODEL_XLSX.exists():
            messagebox.showwarning("Chưa có mô hình", "Hãy xây dựng mô hình ở tab 3 trước.")
            return
        if not self.check_current():
            return
        powerbi.create_pbids()
        powerbi.create_theme()
        powerbi.create_dax_script()
        powerbi.create_m_queries(modeler.load_model())
        self.refresh()
        messagebox.showinfo("Hoàn tất", f"Đã tạo các file trong:\n{config.POWERBI_DIR}")

    def check_current(self):
        warning = pipeline_state.model_warning()
        self.notice.configure(text=warning or pipeline_state.REFRESH)
        self.create_button.configure(state="disabled" if warning else "normal")
        self.copy_button.configure(state="disabled" if warning else "normal")
        self.open_button.configure(state="disabled" if warning or sys.platform != "win32" else "normal")
        return not warning

    def refresh(self):
        self.check_current()
        if powerbi.PBIDS_FILE.exists():
            name = self.switch.get() or "File .pbids"
            self.switch.set(name)
            self.show_file(name)

    def show_file(self, name):
        path, hint = FILES[name]
        if not path.exists():
            return
        self.hint.configure(text=hint)
        set_textbox(self.textbox, path.read_text(encoding="utf-8"))

    def copy_text(self):
        if not self.check_current():
            return
        text = self.textbox.get("1.0", "end").strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.hint.configure(text="Đã sao chép - dán vào Power BI bằng Ctrl+V")

    def open_powerbi(self):
        if not self.check_current():
            return
        if not powerbi.PBIDS_FILE.exists():
            messagebox.showwarning("Chưa có file", "Hãy bấm 'Tạo các file cho Power BI' trước.")
            return
        try:
            powerbi.open_in_powerbi(powerbi.PBIDS_FILE)
        except Exception as e:
            messagebox.showerror("Không mở được Power BI", str(e))

    def open_folder(self):
        if sys.platform == "win32":
            os.startfile(config.POWERBI_DIR)
        else:
            messagebox.showinfo("Thư mục powerbi", str(config.POWERBI_DIR))

if __name__ == "__main__":
    window = ctk.CTk()
    window.geometry("1200x750")
    tab = PowerBITab(window)
    tab.pack(fill="both", expand=True, padx=16, pady=16)
    tab.refresh()
    window.mainloop()
