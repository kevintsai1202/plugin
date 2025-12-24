"""
使用者介面模組

使用 tkinter 建立插件的圖形化使用者介面，包含：
- 設定面板（閾值、靜音長度等）
- 執行按鈕
- 進度顯示
- 結果統計
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Callable
import threading
import logging

from models import PluginConfig, ProcessingResult
from config import load_config, save_config
from utils import ms_to_readable


# 取得 logger
logger = logging.getLogger("silent_remover")


class SilentRemoverGUI:
    """
    無聲片段移除插件的圖形化使用者介面
    """
    
    def __init__(
        self,
        on_execute: Optional[Callable[[PluginConfig], None]] = None,
        on_close: Optional[Callable[[], None]] = None
    ):
        """
        初始化 GUI
        
        Args:
            on_execute: 執行回調函式，接收 PluginConfig 參數
            on_close: 關閉回調函式
        """
        self.on_execute = on_execute
        self.on_close = on_close
        
        # 載入設定
        self.config = load_config()
        
        # 建立主視窗
        self.root = tk.Tk()
        self.root.title("Silent Remover - DaVinci Resolve 插件")
        self.root.geometry("450x550")
        self.root.resizable(False, False)
        
        # 設定樣式
        self._setup_styles()
        
        # 建立 UI 元件
        self._create_widgets()
        
        # 綁定關閉事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # 狀態
        self.is_processing = False
    
    def _setup_styles(self) -> None:
        """設定 UI 樣式"""
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Microsoft JhengHei", 14, "bold"))
        style.configure("Header.TLabel", font=("Microsoft JhengHei", 10, "bold"))
        style.configure("Info.TLabel", font=("Microsoft JhengHei", 9))
        style.configure("Success.TLabel", foreground="green")
        style.configure("Error.TLabel", foreground="red")
        # 按鈕樣式 - 增加高度與字體
        style.configure("Action.TButton", font=("Microsoft JhengHei", 10), padding=(15, 8))
    
    def _create_widgets(self) -> None:
        """建立 UI 元件"""
        # 主容器
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 標題
        title_label = ttk.Label(
            main_frame,
            text="[Silent Remover] 無聲片段移除工具",
            style="Title.TLabel"
        )
        title_label.pack(pady=(0, 15))
        
        # 設定區塊
        settings_frame = ttk.LabelFrame(main_frame, text="設定", padding="10")
        settings_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 靜音閾值
        threshold_frame = ttk.Frame(settings_frame)
        threshold_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(threshold_frame, text="靜音閾值 (dBFS):").pack(side=tk.LEFT)
        self.threshold_var = tk.IntVar(value=self.config.silence_threshold)
        threshold_scale = ttk.Scale(
            threshold_frame,
            from_=-60,
            to=0,
            orient=tk.HORIZONTAL,
            variable=self.threshold_var,
            command=self._on_threshold_change
        )
        threshold_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        self.threshold_label = ttk.Label(threshold_frame, text=f"{self.config.silence_threshold} dB")
        self.threshold_label.pack(side=tk.LEFT)
        
        # 最短靜音長度
        silence_len_frame = ttk.Frame(settings_frame)
        silence_len_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(silence_len_frame, text="最短靜音 (毫秒):").pack(side=tk.LEFT)
        self.silence_len_var = tk.IntVar(value=self.config.min_silence_len)
        silence_len_spinbox = ttk.Spinbox(
            silence_len_frame,
            from_=100,
            to=5000,
            increment=100,
            textvariable=self.silence_len_var,
            width=8
        )
        silence_len_spinbox.pack(side=tk.LEFT, padx=10)
        ttk.Label(silence_len_frame, text="ms", style="Info.TLabel").pack(side=tk.LEFT)
        
        # 保留靜音邊緣
        keep_silence_frame = ttk.Frame(settings_frame)
        keep_silence_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(keep_silence_frame, text="保留邊緣 (毫秒):").pack(side=tk.LEFT)
        self.keep_silence_var = tk.IntVar(value=self.config.keep_silence)
        keep_silence_spinbox = ttk.Spinbox(
            keep_silence_frame,
            from_=0,
            to=500,
            increment=50,
            textvariable=self.keep_silence_var,
            width=8
        )
        keep_silence_spinbox.pack(side=tk.LEFT, padx=10)
        ttk.Label(keep_silence_frame, text="ms", style="Info.TLabel").pack(side=tk.LEFT)
        
        # 時間線選項
        timeline_frame = ttk.Frame(settings_frame)
        timeline_frame.pack(fill=tk.X, pady=5)
        
        self.create_new_timeline_var = tk.BooleanVar(value=self.config.create_new_timeline)
        ttk.Checkbutton(
            timeline_frame,
            text="建立新時間線",
            variable=self.create_new_timeline_var
        ).pack(side=tk.LEFT)
        
        # 新時間線名稱後綴
        suffix_frame = ttk.Frame(settings_frame)
        suffix_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(suffix_frame, text="新時間線後綴:").pack(side=tk.LEFT)
        self.suffix_var = tk.StringVar(value=self.config.new_timeline_suffix)
        ttk.Entry(suffix_frame, textvariable=self.suffix_var, width=20).pack(side=tk.LEFT, padx=10)
        
        # 說明文字
        info_frame = ttk.LabelFrame(main_frame, text="說明", padding="10")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        info_text = (
            "• 靜音閾值: 低於此音量視為靜音，值越小越嚴格\n"
            "• 最短靜音: 靜音區段至少要多長才會被移除\n"
            "• 保留邊緣: 在切點前後保留的緩衝區，避免突兀"
        )
        ttk.Label(info_frame, text=info_text, style="Info.TLabel", justify=tk.LEFT).pack(anchor=tk.W)
        
        # 狀態/進度區塊
        status_frame = ttk.LabelFrame(main_frame, text="狀態", padding="10")
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_label = ttk.Label(status_frame, text="就緒", style="Info.TLabel")
        self.status_label.pack(anchor=tk.W)
        
        self.progress_bar = ttk.Progressbar(
            status_frame,
            mode="indeterminate",
            length=400
        )
        self.progress_bar.pack(fill=tk.X, pady=(5, 0))
        
        # 結果區塊 (初始隱藏)
        self.result_frame = ttk.LabelFrame(main_frame, text="結果", padding="10")
        self.result_label = ttk.Label(self.result_frame, text="", justify=tk.LEFT)
        self.result_label.pack(anchor=tk.W)
        
        # 按鈕區塊
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 5))
        
        self.execute_button = ttk.Button(
            button_frame,
            text="執行",
            style="Action.TButton",
            command=self._on_execute
        )
        self.execute_button.pack(side=tk.LEFT, padx=(0, 10), ipady=5)
        
        ttk.Button(
            button_frame,
            text="儲存設定",
            style="Action.TButton",
            command=self._save_config
        ).pack(side=tk.LEFT, padx=(0, 10), ipady=5)
        
        ttk.Button(
            button_frame,
            text="關閉",
            style="Action.TButton",
            command=self._on_close
        ).pack(side=tk.RIGHT, ipady=5)
    
    def _on_threshold_change(self, value: str) -> None:
        """閾值滑桿變更事件"""
        int_value = int(float(value))
        self.threshold_label.config(text=f"{int_value} dB")
    
    def _get_current_config(self) -> PluginConfig:
        """取得當前 UI 上的設定"""
        return PluginConfig(
            silence_threshold=int(self.threshold_var.get()),
            min_silence_len=int(self.silence_len_var.get()),
            keep_silence=int(self.keep_silence_var.get()),
            create_new_timeline=self.create_new_timeline_var.get(),
            new_timeline_suffix=self.suffix_var.get()
        )
    
    def _save_config(self) -> None:
        """儲存設定"""
        config = self._get_current_config()
        
        # 驗證設定
        errors = config.validate()
        if errors:
            messagebox.showerror("設定錯誤", "\n".join(errors))
            return
        
        if save_config(config):
            self.config = config
            messagebox.showinfo("成功", "設定已儲存")
        else:
            messagebox.showerror("錯誤", "無法儲存設定")
    
    def _on_execute(self) -> None:
        """執行按鈕點擊事件"""
        if self.is_processing:
            return
        
        config = self._get_current_config()
        
        # 驗證設定
        errors = config.validate()
        if errors:
            messagebox.showerror("設定錯誤", "\n".join(errors))
            return
        
        if self.on_execute:
            self.is_processing = True
            self.execute_button.config(state=tk.DISABLED)
            self.progress_bar.start()
            self.status_label.config(text="處理中...")
            self.result_frame.pack_forget()
            
            # 在背景執行緒中執行處理
            def run_in_thread():
                try:
                    self.on_execute(config)
                except Exception as e:
                    logger.error(f"執行時發生錯誤: {e}")
                    self.root.after(0, lambda: self.show_error(str(e)))
            
            thread = threading.Thread(target=run_in_thread, daemon=True)
            thread.start()
    
    def _on_close(self) -> None:
        """關閉視窗事件"""
        if self.is_processing:
            if not messagebox.askyesno("確認", "處理中，確定要關閉嗎？"):
                return
        
        if self.on_close:
            self.on_close()
        
        self.root.destroy()
    
    def update_status(self, message: str) -> None:
        """
        更新狀態訊息
        
        Args:
            message: 狀態訊息
        """
        self.root.after(0, lambda: self.status_label.config(text=message))
    
    def show_result(self, result: ProcessingResult) -> None:
        """
        顯示處理結果
        
        Args:
            result: 處理結果
        """
        def _update():
            self.is_processing = False
            self.execute_button.config(state=tk.NORMAL)
            self.progress_bar.stop()
            
            if result.success:
                self.status_label.config(text="[OK] 處理完成", style="Success.TLabel")
                
                result_text = (
                    f"原始時長: {ms_to_readable(result.original_duration)}\n"
                    f"新時長: {ms_to_readable(result.new_duration)}\n"
                    f"節省: {ms_to_readable(result.saved_duration)} ({result.saved_percentage:.1f}%)\n"
                    f"移除片段數: {result.removed_segments_count}\n"
                )
                
                if result.new_timeline_name:
                    result_text += f"新時間線: {result.new_timeline_name}"
                
                self.result_label.config(text=result_text)
                self.result_frame.pack(fill=tk.X, pady=(0, 10))
            else:
                self.status_label.config(text="[ERR] 處理失敗", style="Error.TLabel")
                if result.error_message:
                    messagebox.showerror("錯誤", result.error_message)
        
        self.root.after(0, _update)
    
    def show_error(self, message: str) -> None:
        """
        顯示錯誤訊息
        
        Args:
            message: 錯誤訊息
        """
        def _update():
            self.is_processing = False
            self.execute_button.config(state=tk.NORMAL)
            self.progress_bar.stop()
            self.status_label.config(text="[ERR] 發生錯誤", style="Error.TLabel")
            messagebox.showerror("錯誤", message)
        
        self.root.after(0, _update)
    
    def run(self) -> None:
        """啟動 GUI 主迴圈"""
        self.root.mainloop()


def create_simple_dialog() -> Optional[PluginConfig]:
    """
    建立簡單的設定對話框 (無需外部回調)
    
    Returns:
        使用者確認的設定，若取消則回傳 None
    """
    result = [None]
    
    def on_ok():
        result[0] = dialog.config
        dialog.root.destroy()
    
    def on_cancel():
        dialog.root.destroy()
    
    config = load_config()
    
    # 建立簡化版對話框
    root = tk.Tk()
    root.title("Silent Remover 設定")
    root.geometry("350x250")
    
    frame = ttk.Frame(root, padding="15")
    frame.pack(fill=tk.BOTH, expand=True)
    
    # 閾值
    ttk.Label(frame, text="靜音閾值 (dBFS):").grid(row=0, column=0, sticky=tk.W, pady=5)
    threshold_var = tk.IntVar(value=config.silence_threshold)
    ttk.Spinbox(frame, from_=-60, to=0, textvariable=threshold_var, width=10).grid(row=0, column=1)
    
    # 最短靜音
    ttk.Label(frame, text="最短靜音 (ms):").grid(row=1, column=0, sticky=tk.W, pady=5)
    silence_len_var = tk.IntVar(value=config.min_silence_len)
    ttk.Spinbox(frame, from_=100, to=5000, textvariable=silence_len_var, width=10).grid(row=1, column=1)
    
    # 保留邊緣
    ttk.Label(frame, text="保留邊緣 (ms):").grid(row=2, column=0, sticky=tk.W, pady=5)
    keep_silence_var = tk.IntVar(value=config.keep_silence)
    ttk.Spinbox(frame, from_=0, to=500, textvariable=keep_silence_var, width=10).grid(row=2, column=1)
    
    # 按鈕
    btn_frame = ttk.Frame(frame)
    btn_frame.grid(row=4, column=0, columnspan=2, pady=20)
    
    def confirm():
        result[0] = PluginConfig(
            silence_threshold=threshold_var.get(),
            min_silence_len=silence_len_var.get(),
            keep_silence=keep_silence_var.get()
        )
        root.destroy()
    
    ttk.Button(btn_frame, text="確定", command=confirm).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="取消", command=root.destroy).pack(side=tk.LEFT, padx=5)
    
    root.mainloop()
    
    return result[0]
