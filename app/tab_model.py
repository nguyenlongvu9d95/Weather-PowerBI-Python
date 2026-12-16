"""TAB 3 - MÔ HÌNH DỮ LIỆU VÀ XEM NHANH BẰNG BIỂU ĐỒ (app)."""
import os
import sys
from tkinter import messagebox

import customtkinter as ctk

import config
from src import modeler, pipeline_state
from app.widgets import ChartFrame, DataTable, set_textbox

CHARTS = ["Nhiệt độ TB theo tháng", "Tổng lượng mưa theo thành phố", "Tỷ lệ nhóm thời tiết"]

class ModelTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.tables = None
        self.grid_columnconfigure((0, 1), weight=1, uniform="half")
        self.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.build_button = ctk.CTkButton(top, text=" Xây dựng mô hình & xuất file", height=36, command=self.build)
        self.build_button.pack(side="left")
        ctk.CTkButton(top, text=" Mở thư mục dữ liệu", height=36, fg_color="gray", command=self.open_folder).pack(side="left", padx=8)

        self.check_box = ctk.CTkTextbox(self, height=80)
        self.check_box.grid(row=1, column=0, columnspan=2, sticky="ew", pady=8)

        # Bên trái: các bảng 
        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=2, column=0, sticky="nsew", padx=(0, 6))
        left.grid_rowconfigure(1, weight=1)
        left.grid_columnconfigure(0, weight=1)
        self.table_switch = ctk.CTkSegmentedButton(
            left, values=["Fact_ThoiTiet", "Dim_Ngay", "Dim_ThanhPho", "Dim_ThoiTiet"], command=self.show_table)
        self.table_switch.grid(row=0, column=0, sticky="w")
        self.table = DataTable(left)
        self.table.grid(row=1, column=0, sticky="nsew", pady=(6, 0))

        # Bên phải: biểu đồ 
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=2, column=1, sticky="nsew", padx=(6, 0))
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)
        self.chart_menu = ctk.CTkOptionMenu(right, values=CHARTS, command=self.draw_chart)
        self.chart_menu.grid(row=0, column=0, sticky="w")
        self.chart = ChartFrame(right)
        self.chart.grid(row=1, column=0, sticky="nsew", pady=(6, 0))

    def build(self):
        if not config.CLEAN_FILE.exists():
            messagebox.showwarning("Chưa có dữ liệu sạch", "Hãy làm sạch dữ liệu ở tab 2 trước.")
            return
        try:
            messages, files = modeler.run()
        except (OSError, ValueError, KeyError) as error:
            self.refresh()
            detail = str(error)
            if isinstance(error, PermissionError):
                detail = "Hãy đóng file Excel nếu đang mở và kiểm tra quyền ghi. " + detail
            set_textbox(self.check_box, detail + "\n" + pipeline_state.model_warning())
            messagebox.showerror("Không thể xuất mô hình", detail)
            return
        messages.append("Đã xuất: " + ", ".join(f.name for f in files))
        self.refresh()
        set_textbox(self.check_box, "\n".join([pipeline_state.REFRESH, *messages]))

    def refresh(self):
        self.build_button.configure(state="normal" if pipeline_state.clean_version() else "disabled")
        warning = pipeline_state.model_warning()
        set_textbox(self.check_box, warning or pipeline_state.REFRESH)
        if not config.MODEL_XLSX.exists():
            self.tables = None
            self.table.clear()
            self.chart.clear()
            return
        try:
            self.tables = modeler.load_model()
        except (OSError, ValueError) as error:
            self.tables = None
            self.table.clear()
            self.chart.clear()
            set_textbox(self.check_box, f"{warning}\nKhông đọc được mô hình. {error}")
            return
        self.table_switch.set("Fact_ThoiTiet")
        self.show_table("Fact_ThoiTiet")
        self.draw_chart(self.chart_menu.get())

    def show_table(self, name):
        if self.tables:
            self.table.show(self.tables[name])

    def draw_chart(self, chart_name):
        if not self.tables:
            return
        t = self.tables
        data = t["Fact_ThoiTiet"].merge(t["Dim_Ngay"], on="NgayKey").merge(t["Dim_ThanhPho"], on="MaTP")
        ax = self.chart.new_axes()

        if chart_name == CHARTS[0]:
            # bảng xoay: hàng = tháng, cột = thành phố -> mỗi cột vẽ 1 đường
            pivot = data.pivot_table(index="NamThang", columns="TenTP", values="NhietDoTB", aggfunc="mean")
            pivot.plot(ax=ax, linewidth=1.4)
            ax.set_ylabel("°C")
            ax.set_xlabel("")
            ax.legend(fontsize=7, ncol=3)
        elif chart_name == CHARTS[1]:
            rain = data.groupby("TenTP")["LuongMua"].sum().sort_values()
            ax.barh(rain.index, rain.values, color="#1F77B4")
            ax.set_xlabel("mm")
        else:
            groups = data.merge(t["Dim_ThoiTiet"], on="MaThoiTiet")["NhomThoiTiet"].value_counts()
            ax.pie(groups.values, labels=groups.index, autopct="%1.0f%%", wedgeprops={"width": 0.45})
        ax.set_title(chart_name)
        self.chart.draw()

    def open_folder(self):
        if sys.platform == "win32":
            os.startfile(config.MODEL_DIR)
        else:
            messagebox.showinfo("Thư mục dữ liệu", str(config.MODEL_DIR))

if __name__ == "__main__":
    window = ctk.CTk()
    window.geometry("1200x750")
    tab = ModelTab(window)
    tab.pack(fill="both", expand=True, padx=16, pady=16)
    tab.refresh()
    window.mainloop()
