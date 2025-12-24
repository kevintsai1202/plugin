"""
Groq API 服務模組

負責與 Groq API 進行互動，進行語音轉文字 (Whisper)
"""

import os
import logging
from typing import List
from models import SubtitleSegment

logger = logging.getLogger("subtitle_generator")

class GroqService:
    """
    Groq API 服務類別
    """

    BASE_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

    def __init__(self, api_key: str, model: str = "whisper-large-v3"):
        """
        初始化 Groq 服務

        Args:
            api_key: Groq API Key
            model: 使用的模型名稱
        """
        self.api_key = api_key
        self.model = model

    def transcribe(self, audio_file_path: str) -> List[SubtitleSegment]:
        """
        轉錄音訊檔案

        Args:
            audio_file_path: 音訊檔案路徑

        Returns:
            字幕片段列表

        Raises:
            Exception: 當 API 呼叫失敗時拋出
        """
        # Lazy import requests
        try:
            import requests
        except ImportError:
            raise ImportError("缺少必要的 'requests' 模組，請執行 pip install requests")

        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"找不到音訊檔案: {audio_file_path}")

        logger.info(f"開始上傳並轉錄音訊: {audio_file_path}")

        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        try:
            with open(audio_file_path, "rb") as file:
                files = {
                    "file": (os.path.basename(audio_file_path), file, "application/octet-stream")
                }
                data = {
                    "model": self.model,
                    "response_format": "verbose_json"
                }

                response = requests.post(
                    self.BASE_URL,
                    headers=headers,
                    files=files,
                    data=data
                )

            if response.status_code != 200:
                error_msg = f"Groq API 錯誤 ({response.status_code}): {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)

            result = response.json()
            segments = self._parse_response(result)
            logger.info(f"轉錄完成，共 {len(segments)} 個片段")
            return segments

        except Exception as e:
            logger.error(f"轉錄失敗: {e}")
            raise

    def _parse_response(self, response_data: dict) -> List[SubtitleSegment]:
        """
        解析 API 回應，轉換為 SubtitleSegment 列表

        Args:
            response_data: API 回應的 JSON 資料

        Returns:
            SubtitleSegment 列表
        """
        segments = []

        if "segments" in response_data:
            for seg in response_data["segments"]:
                # Groq 回傳的時間是秒，轉換為毫秒
                start_time = float(seg.get("start", 0)) * 1000
                end_time = float(seg.get("end", 0)) * 1000
                text = seg.get("text", "").strip()

                if text:
                    segments.append(SubtitleSegment(
                        start_time=start_time,
                        end_time=end_time,
                        text=text
                    ))
        else:
            # Fallback for simple json response if verbose_json fails or differs
            text = response_data.get("text", "")
            if text:
                 # 若沒有詳細分段，則視為一個大片段 (雖然我們指定了 verbose_json)
                 duration = float(response_data.get("duration", 0)) * 1000
                 segments.append(SubtitleSegment(
                     start_time=0,
                     end_time=duration,
                     text=text.strip()
                 ))

        return segments
