"""
音訊分析模組

使用 pydub 分析音訊檔案，偵測靜音區段並計算非靜音區段列表。

依賴:
    - pydub: 音訊處理庫
    - ffmpeg: 音訊解碼器 (需安裝並加入 PATH)
"""

from pathlib import Path
from typing import List, Tuple, Optional
import logging

try:
    from pydub import AudioSegment
    from pydub.silence import detect_silence
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False

from models import SilentSegment, AudioAnalysisResult, PluginConfig


# 取得 logger
logger = logging.getLogger("silent_remover")


class AudioAnalyzerError(Exception):
    """音訊分析相關的錯誤"""
    pass


class AudioAnalyzer:
    """
    音訊分析器
    
    使用 pydub 分析音訊檔案，偵測靜音區段
    """
    
    def __init__(self, config: Optional[PluginConfig] = None):
        """
        初始化音訊分析器
        
        Args:
            config: 插件設定，若為 None 則使用預設設定
        """
        if not PYDUB_AVAILABLE:
            raise AudioAnalyzerError(
                "pydub 套件未安裝。請執行: pip install pydub"
            )
        
        self.config = config or PluginConfig()
    
    def analyze(self, audio_path: str) -> AudioAnalysisResult:
        """
        分析音訊檔案，偵測靜音區段
        
        Args:
            audio_path: 音訊檔案路徑
        
        Returns:
            AudioAnalysisResult 分析結果
        
        Raises:
            AudioAnalyzerError: 分析失敗時拋出
        """
        path = Path(audio_path)
        
        # 驗證檔案存在
        if not path.exists():
            raise AudioAnalyzerError(f"音訊檔案不存在: {audio_path}")
        
        logger.info(f"開始分析音訊: {audio_path}")
        
        try:
            # 載入音訊檔案
            audio = AudioSegment.from_file(str(path))
            total_duration = len(audio)  # 毫秒
            
            logger.info(f"音訊時長: {total_duration / 1000:.1f} 秒")
            
            # 偵測靜音區段
            # detect_silence 回傳 [(start, end), ...] 的靜音區段列表
            silence_ranges = detect_silence(
                audio,
                min_silence_len=self.config.min_silence_len,
                silence_thresh=self.config.silence_threshold
            )
            
            logger.info(f"偵測到 {len(silence_ranges)} 個靜音區段")
            
            # 轉換為 SilentSegment 物件
            silent_segments = [
                SilentSegment(start_time=start, end_time=end)
                for start, end in silence_ranges
            ]
            
            # 計算非靜音區段
            non_silent_segments = self._calculate_non_silent_segments(
                silent_segments,
                total_duration
            )
            
            logger.info(f"計算出 {len(non_silent_segments)} 個非靜音區段")
            
            return AudioAnalysisResult(
                source_file=str(path),
                total_duration=total_duration,
                silent_segments=silent_segments,
                non_silent_segments=non_silent_segments
            )
        
        except FileNotFoundError as e:
            raise AudioAnalyzerError(f"無法找到 ffmpeg，請確認已安裝: {e}")
        except Exception as e:
            raise AudioAnalyzerError(f"分析音訊時發生錯誤: {e}")
    
    def _calculate_non_silent_segments(
        self,
        silent_segments: List[SilentSegment],
        total_duration: float
    ) -> List[Tuple[float, float]]:
        """
        根據靜音區段計算非靜音區段
        
        Args:
            silent_segments: 靜音區段列表
            total_duration: 音訊總時長 (毫秒)
        
        Returns:
            非靜音區段列表 [(start, end), ...]
        """
        if not silent_segments:
            # 如果沒有靜音區段，整段都是非靜音
            return [(0.0, total_duration)]
        
        non_silent = []
        keep = self.config.keep_silence
        
        # 處理開頭的非靜音部分
        first_silence_start = silent_segments[0].start_time
        if first_silence_start > 0:
            # 在靜音開始前加上保留邊緣
            end_with_margin = min(first_silence_start + keep, total_duration)
            non_silent.append((0.0, end_with_margin))
        
        # 處理中間的非靜音部分（兩個靜音區段之間）
        for i in range(len(silent_segments) - 1):
            current_silence_end = silent_segments[i].end_time
            next_silence_start = silent_segments[i + 1].start_time
            
            # 計算考慮保留邊緣後的區段
            start = max(0, current_silence_end - keep)
            end = min(next_silence_start + keep, total_duration)
            
            # 只有當區段有實際長度時才加入
            if end > start:
                # 合併重疊的區段
                if non_silent and start <= non_silent[-1][1]:
                    # 與前一個區段合併
                    non_silent[-1] = (non_silent[-1][0], max(non_silent[-1][1], end))
                else:
                    non_silent.append((start, end))
        
        # 處理結尾的非靜音部分
        last_silence_end = silent_segments[-1].end_time
        if last_silence_end < total_duration:
            start = max(0, last_silence_end - keep)
            
            # 合併重疊的區段
            if non_silent and start <= non_silent[-1][1]:
                non_silent[-1] = (non_silent[-1][0], total_duration)
            else:
                non_silent.append((start, total_duration))
        
        return non_silent
    
    def get_segment_audio(
        self,
        audio_path: str,
        segments: List[Tuple[float, float]]
    ) -> Optional[AudioSegment]:
        """
        根據區段列表擷取並合併音訊
        
        Args:
            audio_path: 原始音訊檔案路徑
            segments: 要擷取的區段列表 [(start, end), ...]
        
        Returns:
            合併後的 AudioSegment，若無區段則回傳 None
        """
        if not segments:
            return None
        
        try:
            audio = AudioSegment.from_file(audio_path)
            
            # 擷取並合併所有區段
            combined = AudioSegment.empty()
            for start, end in segments:
                segment = audio[int(start):int(end)]
                combined += segment
            
            return combined
        
        except Exception as e:
            logger.error(f"擷取音訊區段時發生錯誤: {e}")
            return None


def analyze_audio_file(
    audio_path: str,
    config: Optional[PluginConfig] = None
) -> AudioAnalysisResult:
    """
    分析音訊檔案的便捷函式
    
    Args:
        audio_path: 音訊檔案路徑
        config: 插件設定
    
    Returns:
        AudioAnalysisResult 分析結果
    """
    analyzer = AudioAnalyzer(config)
    return analyzer.analyze(audio_path)


def check_dependencies() -> Tuple[bool, str]:
    """
    檢查音訊分析所需的依賴
    
    Returns:
        (是否滿足, 訊息)
    """
    issues = []
    
    # 檢查 pydub
    if not PYDUB_AVAILABLE:
        issues.append("pydub 套件未安裝，請執行: pip install pydub")
    
    # 檢查 ffmpeg (透過嘗試載入一個空的音訊)
    try:
        # 簡單測試 ffmpeg 是否可用
        from pydub.utils import which
        if which("ffmpeg") is None and which("avconv") is None:
            issues.append("FFmpeg 未安裝或未加入 PATH")
    except Exception:
        issues.append("無法檢查 FFmpeg 狀態")
    
    if issues:
        return False, "\n".join(issues)
    
    return True, "所有依賴已滿足"
