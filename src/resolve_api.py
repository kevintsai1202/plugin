"""
DaVinci Resolve API 整合模組

透過 DaVinciResolveScript API 與 DaVinci Resolve 互動
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional, List, Tuple, Any

from models import SubtitleSegment
from utils import get_temp_file


# 取得 logger
logger = logging.getLogger("subtitle_generator")


# 嘗試匯入 DaVinci Resolve Script API
RESOLVE_AVAILABLE = False
RESOLVE_SCRIPT_API = None

def _get_resolve_script_api():
    """
    取得 DaVinci Resolve Script API 模組
    """
    global RESOLVE_SCRIPT_API, RESOLVE_AVAILABLE
    
    if RESOLVE_SCRIPT_API is not None:
        return RESOLVE_SCRIPT_API
    
    try:
        # Windows 路徑
        if sys.platform.startswith("win"):
            resolve_script_path = (
                r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules"
            )
        # macOS 路徑
        elif sys.platform.startswith("darwin"):
            resolve_script_path = (
                "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules"
            )
        # Linux 路徑
        else:
            resolve_script_path = (
                "/opt/resolve/Developer/Scripting/Modules"
            )
        
        # 將路徑加入 sys.path
        if resolve_script_path not in sys.path:
            sys.path.append(resolve_script_path)
        
        import DaVinciResolveScript as dvr_script
        RESOLVE_SCRIPT_API = dvr_script
        RESOLVE_AVAILABLE = True
        logger.info("成功載入 DaVinci Resolve Script API")
        return RESOLVE_SCRIPT_API
    
    except ImportError as e:
        logger.warning(f"無法載入 DaVinci Resolve Script API: {e}")
        RESOLVE_AVAILABLE = False
        return None


class ResolveAPIError(Exception):
    """DaVinci Resolve API 相關的錯誤"""
    pass


class ResolveAPI:
    """
    DaVinci Resolve API 整合類別
    """
    
    def __init__(self):
        self._resolve = None
        self._project_manager = None
        self._project = None
        self._media_pool = None
        
        self._connect()
    
    def _connect(self) -> None:
        """連接到 DaVinci Resolve"""
        script_api = _get_resolve_script_api()
        
        if script_api is None:
            raise ResolveAPIError("無法載入 DaVinci Resolve Script API")
        
        try:
            self._resolve = script_api.scriptapp("Resolve")
            if self._resolve is None:
                raise ResolveAPIError("無法連接到 DaVinci Resolve")
            
            self._project_manager = self._resolve.GetProjectManager()
            self._project = self._project_manager.GetCurrentProject()
            
            if self._project is None:
                raise ResolveAPIError("沒有開啟的專案")
            
            self._media_pool = self._project.GetMediaPool()
            logger.info(f"成功連接到專案: {self._project.GetName()}")
        
        except Exception as e:
            raise ResolveAPIError(f"連接 DaVinci Resolve 時發生錯誤: {e}")
    
    def get_current_timeline(self) -> Optional[Any]:
        """取得當前選擇的時間線"""
        if self._project is None:
            return None
        timeline = self._project.GetCurrentTimeline()
        return timeline
    
    def export_audio(self, timeline: Any, output_path: Optional[str] = None) -> Optional[str]:
        """
        匯出時間線的音訊軌道
        """
        if timeline is None:
            logger.error("時間線為空")
            return None
        
        if output_path is None:
            output_path = str(get_temp_file(".wav"))
        
        try:
            project = self._project
            
            project.SetRenderSettings({
                "TargetDir": str(Path(output_path).parent),
                "CustomName": Path(output_path).stem,
                "ExportVideo": False,
                "ExportAudio": True,
                "AudioCodec": "LinearPCM",
                "AudioSampleRate": 48000,
                "AudioBitDepth": 16
            })
            
            pid = project.AddRenderJob()
            
            if pid:
                project.StartRendering([pid])
                
                # 等待渲染完成 (這裡應該要有超時機制，暫略)
                while project.IsRenderingInProgress():
                    import time
                    time.sleep(0.5)
                
                job_status = project.GetRenderJobStatus(pid)
                
                if job_status and job_status.get("JobStatus") == "Complete":
                    logger.info(f"音訊匯出完成: {output_path}")
                    return output_path
                else:
                    logger.error(f"音訊匯出失敗: {job_status}")
                    return None
            else:
                logger.error("無法建立渲染工作")
                return None
        
        except Exception as e:
            logger.error(f"匯出音訊時發生錯誤: {e}")
            return None

    def add_subtitles_to_timeline(self, timeline: Any, segments: List[SubtitleSegment]) -> bool:
        """
        將字幕加入時間線
        
        由於 Script API 對字幕支援有限，這裡採用產生 SRT 檔案並匯入的方式。
        """
        if not timeline:
            return False

        try:
            # 1. 產生 SRT 檔案
            srt_path = get_temp_file(".srt")
            self._write_srt(segments, srt_path)
            
            # 2. 匯入 SRT
            # ImportSubtitleFromPath 是 timeline 的方法 (Resolve 18.5+)
            if hasattr(timeline, "ImportSubtitleFromPath"):
                 result = timeline.ImportSubtitleFromPath(str(srt_path))
                 if result:
                     logger.info("成功匯入字幕")
                     return True
                 else:
                     logger.error("匯入字幕失敗 (API 回傳 False)")
                     return False
            else:
                # Fallback mechanism if API not supported
                # Maybe trying media pool import then add to timeline?
                # Usually subtitles are better handled via direct timeline import.
                logger.warning("當前 DaVinci Resolve 版本不支援 ImportSubtitleFromPath，嘗試媒體池匯入")

                # 嘗試作為媒體項目匯入
                imported_items = self._media_pool.ImportMedia([str(srt_path)])
                if imported_items and len(imported_items) > 0:
                     # 嘗試加入時間線
                     # 字幕通常需要加到字幕軌，AppendToTimeline 可能會加到音訊或視訊軌
                     # 這裡僅作嘗試
                     clip_info = {
                         "mediaPoolItem": imported_items[0],
                         "startFrame": 0,
                         "mediaType": 3 # Subtitle? No standard enum for this in simple map
                     }
                     # 通常 SRT 匯入媒體池是作為 Subtitle 媒體
                     # 試著把它放到時間線開頭
                     if self._media_pool.AppendToTimeline([clip_info]):
                         return True

                logger.error("無法匯入字幕：API 不支援且媒體池匯入失敗")
                return False

        except Exception as e:
            logger.error(f"加入字幕時發生錯誤: {e}")
            return False

    def _write_srt(self, segments: List[SubtitleSegment], path: Path):
        """寫入 SRT 檔案"""
        def format_time(ms):
            import datetime
            td = datetime.timedelta(milliseconds=ms)
            seconds = td.seconds
            microseconds = td.microseconds
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            seconds = seconds % 60
            milliseconds = microseconds // 1000
            return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"

        with open(path, "w", encoding="utf-8") as f:
            for i, seg in enumerate(segments, 1):
                f.write(f"{i}\n")
                f.write(f"{format_time(seg.start_time)} --> {format_time(seg.end_time)}\n")
                f.write(f"{seg.text}\n\n")


def check_resolve_connection() -> Tuple[bool, str]:
    try:
        api = ResolveAPI()
        project_name = api.project.GetName() if hasattr(api, 'project') and api.project else "未知"
        return True, f"已連接到專案: {project_name}"
    except ResolveAPIError as e:
        return False, str(e)
    except Exception as e:
        return False, f"連接失敗: {e}"
