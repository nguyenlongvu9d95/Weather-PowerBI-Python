# Các thành phần dùng chung cho app
import queue
import threading
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

class DataTable(ctk.CTkFrame):
    """Bảng hiển thị DataFrame, dùng ttk.Treeview"""
    def __init__(self, master, height=12, **kwargs):
        super().__init__(master, **kwargs)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        self.tree = ttk.Treeview(self, show="headings", height=height)
        scroll_y = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        # Bố cục lưới
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def clear(self):
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = ()

    def show(self, df, max_rows=500):
        """Hiển thị tối đa max_rows dòng đầu của dataframe"""
        self.clear()
        columns = [str(c) for c in df.columns]
        self.tree["columns"] = columns
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=max(90, len(col) * 9), anchor= "w", stretch=False)
        for row in df.head(max_rows).itertuples(index=False):
            self.tree.insert("", "end", values=["" if v is None else v for v in row])

class BackgroundTask:
    """Chạy một hàm tốn thời gian ở luồng phụ để cửa sổ không bị 'đơ'.

    Tkinter chỉ cho phép cập nhật giao diện ở luồng chính, nên luồng phụ gửi kết quả
    vào một hàng đợi (queue); luồng chính cứ 100 ms kiểm tra hàng đợi một lần.
    task: hàm nhận 1 tham số 'report' - gọi report(...) để gửi thông báo tiến độ.
    """
    def __init__(self, widget, task, on_done=None, on_error=None, on_message=None):
        self.widget = widget
        self.task = task
        self.on_done = on_done
        self.on_error = on_error
        self.on_message = on_message
        self.queue = queue.Queue()

    def start(self):
        threading.Thread(target=self._worker, daemon=True).start()
        self._poll()

    def _report(self, *args):
        """Được gọi ở LUỒNG PHỤ: chỉ bỏ thông báo vào hàng đợi."""
        self.queue.put(("message", args))

    def _worker(self):
        try:
            result = self.task(self._report)
        except Exception as e:
            self.queue.put(("error", e))
        else:
            self.queue.put(("done", result))

    def _poll(self):
        """Chạy ở LUỒNG CHÍNH: lấy hết thông báo trong hàng đợi và cập nhật giao diện."""
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "message" and self.on_message:
                    self.on_message(*payload)
                elif kind == "done":
                    if self.on_done:
                        self.on_done(payload)
                    return                          
                elif kind == "error":
                    if self.on_error:
                        self.on_error(payload)
                    return
        except queue.Empty:
            pass
        self.widget.after(100, self._poll)          #kiểm tra sau 100 ms


class ChartFrame(ctk.CTkFrame):
    """Khung chứa biểu đồ matplotlib nhúng trong cửa sổ."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.figure = Figure(figsize=(7, 3.6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def new_axes(self):
        """Xoá biểu đồ cũ, trả về trục (axes) mới để vẽ."""
        self.figure.clear()
        return self.figure.add_subplot(111)

    def clear(self):
        self.figure.clear()
        self.canvas.draw()

    def draw(self):
        self.figure.tight_layout()
        self.canvas.draw()


def set_textbox(textbox, text):
    """Ghi nội dung vào CTkTextbox ở chế độ chỉ đọc."""
    textbox.configure(state="normal")
    textbox.delete("1.0", tk.END)
    textbox.insert("1.0", text)
    textbox.configure(state="disabled")
