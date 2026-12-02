"""Chạy App - chạy bằng lệnh:  python run_app.py"""
import customtkinter as ctk

from app.tab_clean import CleanTab
from app.tab_collect import CollectTab
from app.tab_dax import DaxTab
from app.tab_model import ModelTab
from app.tab_powerbi import PowerBITab

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")

# tên tab, lớp giao diện của tab
TABS = [
    ("1. Thu thập", CollectTab),
    ("2. Chuẩn bị", CleanTab),
    ("3. Mô hình", ModelTab),
    ("4. Power BI", PowerBITab),
    ("5. Truy vấn DAX", DaxTab),
]

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Phân tích thời tiết Việt Nam")
        self.geometry("1280x800")
        self.minsize(1100, 700)

        ctk.CTkLabel(self, text=" Phân tích dữ liệu thời tiết với Python & Power BI",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w", padx=20, pady=(14, 0))

        self.tabview = ctk.CTkTabview(self, command=self.on_tab_change)
        self.tabview.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        self.pages = {}   # tên tab -> đối tượng giao diện của tab
        for name, TabClass in TABS:
            frame = self.tabview.add(name)          # tạo tab, trả về khung chứa
            page = TabClass(frame)
            page.pack(fill="both", expand=True)
            self.pages[name] = page

    def on_tab_change(self):
        """Khi chuyển tab: đọc lại dữ liệu mới nhất."""
        page = self.pages[self.tabview.get()]
        if hasattr(page, "refresh"):
            page.refresh()

if __name__ == "__main__":
    app = App()
    app.mainloop()