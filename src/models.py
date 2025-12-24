"""
資料模型定義模組

定義插件所需的資料結構，包含：
- SubtitleSegment: 字幕片段資料
- SubtitleAnalysisResult: 字幕生成結果
- PluginConfig: 插件設定
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SubtitleSegment:
    """
    表示一個字幕片段
    
    Attributes:
        start_time: 開始時間 (毫秒)
        end_time: 結束時間 (毫秒)
        text: 字幕文字
    """
    start_time: float  # 開始時間 (毫秒)
    end_time: float    # 結束時間 (毫秒)
    text: str          # 字幕文字
    
    @property
    def duration(self) -> float:
        """
        計算片段持續時間
        
        Returns:
            持續時間 (毫秒)
        """
        return self.end_time - self.start_time
    
    def __repr__(self) -> str:
        return f"SubtitleSegment({self.start_time:.0f}ms - {self.end_time:.0f}ms, text='{self.text}')"


@dataclass
class SubtitleAnalysisResult:
    """
    字幕生成結果
    
    Attributes:
        source_file: 原始檔案路徑
        total_duration: 總時長 (毫秒)
        segments: 字幕片段列表
    """
    source_file: str                                    # 原始檔案路徑
    total_duration: float                               # 總時長 (毫秒)
    segments: List[SubtitleSegment] = field(default_factory=list)  # 字幕片段列表


@dataclass
class PluginConfig:
    """
    插件設定
    
    Attributes:
        groq_api_key: Groq API Key
        model: 使用的模型 (預設 whisper-large-v3)
    """
    groq_api_key: str = ""
    model: str = "whisper-large-v3"
    
    def validate(self) -> List[str]:
        """
        驗證設定值是否合理
        
        Returns:
            錯誤訊息列表，若為空則表示設定有效
        """
        errors = []
        
        if not self.groq_api_key:
            errors.append("請輸入 Groq API Key")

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
            "groq_api_key": self.groq_api_key,
            "model": self.model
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
            groq_api_key=data.get("groq_api_key", ""),
            model=data.get("model", "whisper-large-v3")
        )


@dataclass
class ProcessingResult:
    """
    處理結果
    
    Attributes:
        success: 是否成功
        segments_count: 生成的字幕片段數量
        error_message: 錯誤訊息 (若失敗)
    """
    success: bool
    segments_count: int = 0
    error_message: Optional[str] = None
