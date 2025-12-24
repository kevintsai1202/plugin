"""
字幕生成器模組

負責協調音訊擷取與字幕生成
"""

import os
import logging
from typing import List
from pathlib import Path

from models import PluginConfig, SubtitleAnalysisResult, SubtitleSegment
from services.groq_service import GroqService

logger = logging.getLogger("subtitle_generator")

class SubtitleGenerator:
    """
    字幕生成器
    """

    def __init__(self, config: PluginConfig):
        self.config = config
        self.groq_service = GroqService(config.groq_api_key, config.model)

    def generate_subtitles(self, audio_path: str) -> SubtitleAnalysisResult:
        """
        從音訊檔案生成字幕

        Args:
            audio_path: 音訊檔案路徑

        Returns:
            字幕分析結果
        """
        # Lazy import pydub
        try:
            from pydub import AudioSegment
        except ImportError:
            raise ImportError("缺少必要的 'pydub' 模組，請執行 pip install pydub")

        logger.info(f"開始處理音訊: {audio_path}")

        # 取得音訊總時長
        try:
            audio = AudioSegment.from_file(audio_path)
            total_duration = len(audio)
        except Exception as e:
            logger.warning(f"無法讀取音訊時長: {e}")
            total_duration = 0

        # 呼叫 Groq API 生成字幕
        segments = self.groq_service.transcribe(audio_path)

        return SubtitleAnalysisResult(
            source_file=audio_path,
            total_duration=total_duration,
            segments=segments
        )

def check_dependencies() -> tuple[bool, str]:
    """
    檢查必要依賴 (FFmpeg, requests, pydub)

    Returns:
        (是否通過, 訊息)
    """
    missing = []

    # Check FFmpeg
    from shutil import which
    if not which("ffmpeg"):
        missing.append("FFmpeg (請確保已安裝並加入 PATH)")

    # Check requests
    try:
        import requests
    except ImportError:
        missing.append("requests (Python 套件)")

    # Check pydub
    try:
        import pydub
    except ImportError:
        missing.append("pydub (Python 套件)")

    if missing:
        return False, f"缺少必要依賴: {', '.join(missing)}"

    return True, "依賴檢查通過"
