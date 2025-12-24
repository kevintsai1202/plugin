"""
使用者介面模組

使用 tkinter 建立插件的圖形化使用者介面
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Optional, Callable, List
import threading
import logging
from datetime import timedelta

from models import PluginConfig, SubtitleSegment, SubtitleAnalysisResult
from config import load_config, save_config

# 取得 logger
logger = logging.getLogger("subtitle_generator")

class SubtitleEditor(ttk.Frame):
    """
    字幕編輯器元件 (Treeview)
    """
    def __init__(self, parent, segments: List[SubtitleSegment], on_update=None):
        super().__init__(parent)
        self.segments = segments
        self.on_update = on_update
        self._create_widgets()
        self.refresh()

    def _create_widgets(self):
        # 建立 Treeview
        columns = ("start", "end", "text")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("start", text="開始時間")
        self.tree.heading("end", text="結束時間")
        self.tree.heading("text", text="字幕內容")

        self.tree.column("start", width=100, anchor="center")
        self.tree.column("end", width=100, anchor="center")
        self.tree.column("text", width=400, anchor="w")

        # 捲軸
        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 雙擊編輯
        self.tree.bind("<Double-1>", self._on_double_click)

    def refresh(self):
        """重新整理列表"""
        for item in self.tree.get_children():
            self.tree.delete(item)

        for idx, seg in enumerate(self.segments):
            self.tree.insert("", "end", iid=idx, values=(
                self._format_time(seg.start_time),
                self._format_time(seg.end_time),
                seg.text
            ))

    def _format_time(self, ms: float) -> str:
        """將毫秒轉為 HH:MM:SS.mmm"""
        td = timedelta(milliseconds=ms)
        # remove days
        seconds = td.seconds
        microseconds = td.microseconds
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{microseconds//1000:03d}"

    def _parse_time(self, time_str: str) -> float:
        """將 HH:MM:SS,mmm 轉為毫秒"""
        try:
            parts = time_str.replace(',', '.').split(':')
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
            return (hours * 3600 + minutes * 60 + seconds) * 1000
        except ValueError:
            return 0.0

    def _on_double_click(self, event):
        """雙擊編輯項目"""
        item_id = self.tree.selection()[0]
        col = self.tree.identify_column(event.x)
        idx = int(item_id)
        segment = self.segments[idx]

        if col == "#1": # Start Time
            new_val = simpledialog.askstring("編輯", "開始時間:", initialvalue=self._format_time(segment.start_time))
            if new_val:
                segment.start_time = self._parse_time(new_val)
        elif col == "#2": # End Time
            new_val = simpledialog.askstring("編輯", "結束時間:", initialvalue=self._format_time(segment.end_time))
            if new_val:
                segment.end_time = self._parse_time(new_val)
        elif col == "#3": # Text
            new_val = simpledialog.askstring("編輯", "字幕內容:", initialvalue=segment.text)
            if new_val is not None:
                segment.text = new_val

        self.refresh()
        if self.on_update:
            self.on_update()

    def get_segments(self) -> List[SubtitleSegment]:
        return self.segments


class SubtitleGeneratorGUI:
    """
    字幕生成器 GUI
    """
    
    def __init__(
        self,
        on_analyze: Optional[Callable[[PluginConfig], SubtitleAnalysisResult]] = None,
        on_generate: Optional[Callable[[List[SubtitleSegment]], None]] = None,
        on_close: Optional[Callable[[], None]] = None
    ):
        self.on_analyze = on_analyze
        self.on_generate = on_generate
        self.on_close = on_close
        
        self.config = load_config()
        self.segments: List[SubtitleSegment] = []
        
        self.root = tk.Tk()
        self.root.title("Groq 字幕生成器")
        self.root.geometry("800x600")
        
        self._setup_styles()
        self._create_widgets()
        
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.is_processing = False

    def _setup_styles(self):
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Microsoft JhengHei", 14, "bold"))
        style.configure("Header.TLabel", font=("Microsoft JhengHei", 10, "bold"))
        style.configure("Action.TButton", font=("Microsoft JhengHei", 10), padding=(10, 5))

    def _create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 標題
        ttk.Label(main_frame, text="AI 字幕生成器 (Powered by Groq)", style="Title.TLabel").pack(pady=(0, 10))
        
        # 設定區
        config_frame = ttk.LabelFrame(main_frame, text="設定", padding="5")
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(config_frame, text="Groq API Key:").pack(side=tk.LEFT, padx=5)
        self.api_key_var = tk.StringVar(value=self.config.groq_api_key)
        ttk.Entry(config_frame, textvariable=self.api_key_var, width=50).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(config_frame, text="儲存設定", command=self._save_config).pack(side=tk.LEFT, padx=5)
        
        # 操作區
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.analyze_btn = ttk.Button(
            action_frame,
            text="1. 分析音訊並生成字幕",
            style="Action.TButton",
            command=self._on_analyze_click
        )
        self.analyze_btn.pack(side=tk.LEFT, padx=5)
        
        self.generate_btn = ttk.Button(
            action_frame,
            text="2. 生成至時間線",
            style="Action.TButton",
            state=tk.DISABLED,
            command=self._on_generate_click
        )
        self.generate_btn.pack(side=tk.LEFT, padx=5)
        
        # 進度條
        self.progress = ttk.Progressbar(action_frame, mode="indeterminate", length=200)
        
        self.status_label = ttk.Label(action_frame, text="就緒")
        self.status_label.pack(side=tk.RIGHT, padx=5)

        # 編輯區
        self.editor_frame = ttk.LabelFrame(main_frame, text="字幕預覽與編輯 (雙擊修改)", padding="5")
        self.editor_frame.pack(fill=tk.BOTH, expand=True)
        
        self.editor = SubtitleEditor(self.editor_frame, self.segments)
        self.editor.pack(fill=tk.BOTH, expand=True)
        
    def _save_config(self):
        self.config.groq_api_key = self.api_key_var.get().strip()
        if save_config(self.config):
            messagebox.showinfo("成功", "設定已儲存")
        else:
            messagebox.showerror("錯誤", "無法儲存設定")

    def _on_analyze_click(self):
        if self.is_processing: return
        
        # Update config from UI
        self.config.groq_api_key = self.api_key_var.get().strip()
        errors = self.config.validate()
        if errors:
            messagebox.showerror("錯誤", "\n".join(errors))
            return
            
        self.is_processing = True
        self.analyze_btn.config(state=tk.DISABLED)
        self.generate_btn.config(state=tk.DISABLED)
        self.progress.pack(side=tk.LEFT, padx=5)
        self.progress.start()
        self.status_label.config(text="分析中 (擷取音訊 + Groq 轉錄)...")

        def run():
            try:
                if self.on_analyze:
                    result = self.on_analyze(self.config)
                    self.segments = result.segments

                    def update_ui():
                        self.editor.segments = self.segments
                        self.editor.refresh()
                        self.generate_btn.config(state=tk.NORMAL)
                        self.status_label.config(text=f"分析完成，共 {len(self.segments)} 個片段")
                        self._finish_processing()

                    self.root.after(0, update_ui)
            except Exception as e:
                def show_err():
                    messagebox.showerror("執行錯誤", str(e))
                    self.status_label.config(text="錯誤")
                    self._finish_processing()
                self.root.after(0, show_err)

        threading.Thread(target=run, daemon=True).start()

    def _on_generate_click(self):
        if self.is_processing: return

        self.is_processing = True
        self.generate_btn.config(state=tk.DISABLED)
        self.status_label.config(text="生成時間線中...")

        def run():
            try:
                if self.on_generate:
                    # Get latest edited segments
                    current_segments = self.editor.get_segments()
                    self.on_generate(current_segments)

                    def update_ui():
                        messagebox.showinfo("成功", "字幕已加入時間線")
                        self.status_label.config(text="完成")
                        self._finish_processing()
                        self.generate_btn.config(state=tk.NORMAL)

                    self.root.after(0, update_ui)
            except Exception as e:
                def show_err():
                    messagebox.showerror("生成錯誤", str(e))
                    self.status_label.config(text="錯誤")
                    self._finish_processing()
                    self.generate_btn.config(state=tk.NORMAL)
                self.root.after(0, show_err)

        threading.Thread(target=run, daemon=True).start()

    def _finish_processing(self):
        self.is_processing = False
        self.analyze_btn.config(state=tk.NORMAL)
        self.progress.stop()
        self.progress.pack_forget()

    def _on_close(self):
        if self.is_processing:
            if not messagebox.askyesno("確認", "處理中，確定要關閉嗎？"):
                return
        if self.on_close:
            self.on_close()
        self.root.destroy()
        
    def update_status(self, msg):
        self.root.after(0, lambda: self.status_label.config(text=msg))

    def run(self):
        self.root.mainloop()
