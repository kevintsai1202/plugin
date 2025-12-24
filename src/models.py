"""
資料模型定義模組

定義插件所需的資料結構，包含：
- SilentSegment: 靜音片段資料
- AudioAnalysisResult: 音訊分析結果
- PluginConfig: 插件設定
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional


@dataclass
class SilentSegment:
    """
    表示一個靜音片段
    
    Attributes:
        start_time: 開始時間 (毫秒)
        end_time: 結束時間 (毫秒)
    """
    start_time: float  # 開始時間 (毫秒)
    end_time: float    # 結束時間 (毫秒)
    
    @property
    def duration(self) -> float:
        """
        計算靜音片段持續時間
        
        Returns:
            持續時間 (毫秒)
        """
        return self.end_time - self.start_time
    
    def __repr__(self) -> str:
        return f"SilentSegment({self.start_time:.0f}ms - {self.end_time:.0f}ms, duration={self.duration:.0f}ms)"


@dataclass
class AudioAnalysisResult:
    """
    音訊分析結果
    
    Attributes:
        source_file: 原始檔案路徑
        total_duration: 總時長 (毫秒)
        silent_segments: 靜音片段列表
        non_silent_segments: 非靜音片段列表 [(start, end), ...]
    """
    source_file: str                                    # 原始檔案路徑
    total_duration: float                               # 總時長 (毫秒)
    silent_segments: List[SilentSegment] = field(default_factory=list)  # 靜音片段列表
    non_silent_segments: List[Tuple[float, float]] = field(default_factory=list)  # 非靜音片段

    @property
    def silent_duration(self) -> float:
        """
        計算總靜音時長
        
        Returns:
            總靜音時長 (毫秒)
        """
        return sum(seg.duration for seg in self.silent_segments)
    
    @property
    def non_silent_duration(self) -> float:
        """
        計算總非靜音時長
        
        Returns:
            總非靜音時長 (毫秒)
        """
        return sum(end - start for start, end in self.non_silent_segments)
    
    @property
    def silence_ratio(self) -> float:
        """
        計算靜音佔比
        
        Returns:
            靜音佔總時長的比例 (0.0 - 1.0)
        """
        if self.total_duration == 0:
            return 0.0
        return self.silent_duration / self.total_duration


@dataclass
class PluginConfig:
    """
    插件設定
    
    Attributes:
        silence_threshold: 靜音閾值 (dBFS)，低於此值視為靜音
        min_silence_len: 最短靜音長度 (毫秒)，短於此值的靜音會被忽略
        keep_silence: 保留靜音邊緣 (毫秒)，確保過渡自然
        create_new_timeline: 是否建立新時間線
        new_timeline_suffix: 新時間線名稱後綴
    """
    silence_threshold: int = -40      # 靜音閾值 (dBFS)
    min_silence_len: int = 500        # 最短靜音長度 (毫秒)
    keep_silence: int = 100           # 保留靜音邊緣 (毫秒)
    create_new_timeline: bool = True  # 是否建立新時間線
    new_timeline_suffix: str = "_no_silence"  # 新時間線名稱後綴
    
    def validate(self) -> List[str]:
        """
        驗證設定值是否合理
        
        Returns:
            錯誤訊息列表，若為空則表示設定有效
        """
        errors = []
        
        # 閾值應在合理範圍內 (-60 ~ 0 dBFS)
        if not -60 <= self.silence_threshold <= 0:
            errors.append(f"靜音閾值應在 -60 到 0 dBFS 之間，目前為 {self.silence_threshold}")
        
        # 最短靜音長度應為正數
        if self.min_silence_len <= 0:
            errors.append(f"最短靜音長度應大於 0，目前為 {self.min_silence_len}")
        
        # 保留靜音邊緣應為非負數
        if self.keep_silence < 0:
            errors.append(f"保留靜音邊緣應大於或等於 0，目前為 {self.keep_silence}")
        
        # 保留邊緣不應大於最短靜音長度的一半
        if self.keep_silence > self.min_silence_len / 2:
            errors.append(f"保留靜音邊緣不應大於最短靜音長度的一半")
        
        return errors
    
    def is_valid(self) -> bool:
        """
        檢查設定是否有效
        
        Returns:
            True 表示設定有效
        """
        return len(self.validate()) == 0
    
    def to_dict(self) -> dict:
        """
        轉換為字典格式
        
        Returns:
            設定的字典表示
        """
        return {
            "silence_threshold": self.silence_threshold,
            "min_silence_len": self.min_silence_len,
            "keep_silence": self.keep_silence,
            "create_new_timeline": self.create_new_timeline,
            "new_timeline_suffix": self.new_timeline_suffix
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "PluginConfig":
        """
        從字典建立設定物件
        
        Args:
            data: 設定資料字典
        
        Returns:
            PluginConfig 實例
        """
        return cls(
            silence_threshold=data.get("silence_threshold", -40),
            min_silence_len=data.get("min_silence_len", 500),
            keep_silence=data.get("keep_silence", 100),
            create_new_timeline=data.get("create_new_timeline", True),
            new_timeline_suffix=data.get("new_timeline_suffix", "_no_silence")
        )


@dataclass
class ProcessingResult:
    """
    處理結果
    
    Attributes:
        success: 是否成功
        original_duration: 原始時長 (毫秒)
        new_duration: 新時長 (毫秒)
        removed_segments_count: 移除的靜音片段數量
        new_timeline_name: 新時間線名稱
        error_message: 錯誤訊息 (若失敗)
    """
    success: bool
    original_duration: float = 0.0
    new_duration: float = 0.0
    removed_segments_count: int = 0
    new_timeline_name: Optional[str] = None
    error_message: Optional[str] = None
    
    @property
    def saved_duration(self) -> float:
        """
        計算節省的時長
        
        Returns:
            節省的時長 (毫秒)
        """
        return self.original_duration - self.new_duration
    
    @property
    def saved_percentage(self) -> float:
        """
        計算節省的百分比
        
        Returns:
            節省的百分比 (0.0 - 100.0)
        """
        if self.original_duration == 0:
            return 0.0
        return (self.saved_duration / self.original_duration) * 100
