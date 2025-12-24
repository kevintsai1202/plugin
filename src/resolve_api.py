"""
DaVinci Resolve API 整合模組

透過 DaVinciResolveScript API 與 DaVinci Resolve 互動，包含：
- 連接 DaVinci Resolve
- 取得專案與時間線資訊
- 建立新時間線
- 匯出音訊軌道
- 將片段加入時間線

需求:
    - DaVinci Resolve 18.5+ (建議使用 Studio 版本)
    - DaVinci Resolve 需處於運行狀態
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional, List, Tuple, Any

from models import PluginConfig
from utils import get_temp_file, ms_to_timecode


# 取得 logger
logger = logging.getLogger("silent_remover")


# 嘗試匯入 DaVinci Resolve Script API
RESOLVE_AVAILABLE = False
RESOLVE_SCRIPT_API = None

def _get_resolve_script_api():
    """
    取得 DaVinci Resolve Script API 模組
    
    根據作業系統設定正確的模組路徑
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
    
    提供與 DaVinci Resolve 互動的方法
    """
    
    def __init__(self):
        """
        初始化 Resolve API 連接
        
        Raises:
            ResolveAPIError: 無法連接到 DaVinci Resolve
        """
        self._resolve = None
        self._project_manager = None
        self._project = None
        self._media_pool = None
        
        self._connect()
    
    def _connect(self) -> None:
        """
        連接到 DaVinci Resolve
        
        Raises:
            ResolveAPIError: 連接失敗
        """
        script_api = _get_resolve_script_api()
        
        if script_api is None:
            raise ResolveAPIError(
                "無法載入 DaVinci Resolve Script API。\n"
                "請確認 DaVinci Resolve 已安裝且腳本模組路徑正確。"
            )
        
        try:
            self._resolve = script_api.scriptapp("Resolve")
            
            if self._resolve is None:
                raise ResolveAPIError(
                    "無法連接到 DaVinci Resolve。\n"
                    "請確認 DaVinci Resolve 正在運行。"
                )
            
            self._project_manager = self._resolve.GetProjectManager()
            self._project = self._project_manager.GetCurrentProject()
            
            if self._project is None:
                raise ResolveAPIError(
                    "沒有開啟的專案。\n"
                    "請在 DaVinci Resolve 中開啟一個專案。"
                )
            
            self._media_pool = self._project.GetMediaPool()
            
            logger.info(f"成功連接到專案: {self._project.GetName()}")
        
        except Exception as e:
            raise ResolveAPIError(f"連接 DaVinci Resolve 時發生錯誤: {e}")
    
    @property
    def resolve(self) -> Any:
        """取得 Resolve 物件"""
        return self._resolve
    
    @property
    def project(self) -> Any:
        """取得當前專案"""
        return self._project
    
    @property
    def media_pool(self) -> Any:
        """取得媒體池"""
        return self._media_pool
    
    def get_current_timeline(self) -> Optional[Any]:
        """
        取得當前選擇的時間線
        
        Returns:
            時間線物件，若無則回傳 None
        """
        if self._project is None:
            return None
        
        timeline = self._project.GetCurrentTimeline()
        
        if timeline:
            logger.info(f"當前時間線: {timeline.GetName()}")
        else:
            logger.warning("沒有選擇時間線")
        
        return timeline
    
    def get_timeline_info(self, timeline: Any) -> dict:
        """
        取得時間線資訊
        
        Args:
            timeline: 時間線物件
        
        Returns:
            包含時間線資訊的字典
        """
        if timeline is None:
            return {}
        
        return {
            "name": timeline.GetName(),
            "frame_rate": timeline.GetSetting("timelineFrameRate"),
            "duration_frames": timeline.GetEndFrame() - timeline.GetStartFrame(),
            "start_frame": timeline.GetStartFrame(),
            "end_frame": timeline.GetEndFrame(),
            "video_track_count": timeline.GetTrackCount("video"),
            "audio_track_count": timeline.GetTrackCount("audio")
        }
    
    def get_timeline_items(
        self,
        timeline: Any,
        track_type: str = "video",
        track_index: int = 1
    ) -> List[Any]:
        """
        取得時間線上的片段
        
        Args:
            timeline: 時間線物件
            track_type: 軌道類型 ("video" 或 "audio")
            track_index: 軌道索引 (從 1 開始)
        
        Returns:
            片段物件列表
        """
        if timeline is None:
            return []
        
        items = timeline.GetItemListInTrack(track_type, track_index)
        return items if items else []
    
    def create_timeline(self, name: str) -> Optional[Any]:
        """
        建立新的空時間線
        
        Args:
            name: 時間線名稱
        
        Returns:
            新建的時間線物件
        """
        if self._media_pool is None:
            logger.error("媒體池不可用")
            return None
        
        try:
            # 建立空時間線
            timeline = self._media_pool.CreateEmptyTimeline(name)
            
            if timeline:
                logger.info(f"成功建立時間線: {name}")
                # 設為當前時間線
                self._project.SetCurrentTimeline(timeline)
            else:
                logger.error(f"無法建立時間線: {name}")
            
            return timeline
        
        except Exception as e:
            logger.error(f"建立時間線時發生錯誤: {e}")
            return None
    
    def export_audio(
        self,
        timeline: Any,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """
        匯出時間線的音訊軌道
        
        Args:
            timeline: 時間線物件
            output_path: 輸出檔案路徑，若為 None 則使用暫存檔
        
        Returns:
            匯出的音訊檔案路徑
        """
        if timeline is None:
            logger.error("時間線為空")
            return None
        
        if output_path is None:
            output_path = str(get_temp_file(".wav"))
        
        try:
            # 設定匯出選項
            # 注意: Resolve API 的 RenderSettings 可能因版本而異
            # 這裡使用基本的音訊匯出設定
            
            # 取得專案設定的音訊格式
            project = self._project
            
            # 設定渲染工作
            project.SetRenderSettings({
                "TargetDir": str(Path(output_path).parent),
                "CustomName": Path(output_path).stem,
                "ExportVideo": False,
                "ExportAudio": True,
                "AudioCodec": "LinearPCM",
                "AudioSampleRate": 48000,
                "AudioBitDepth": 16
            })
            
            # 加入渲染工作
            pid = project.AddRenderJob()
            
            if pid:
                # 開始渲染
                project.StartRendering([pid])
                
                # 等待渲染完成
                while project.IsRenderingInProgress():
                    import time
                    time.sleep(0.5)
                
                # 檢查渲染結果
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
    
    def add_clips_to_timeline(
        self,
        timeline: Any,
        clip_infos: List[dict],
        track_index: int = 1
    ) -> bool:
        """
        將片段加入時間線
        
        Args:
            timeline: 目標時間線物件
            clip_infos: 片段資訊列表，每個包含 {"mediaPoolItem", "startFrame", "endFrame"}
            track_index: 目標軌道索引
        
        Returns:
            是否成功
        """
        if not timeline or not clip_infos:
            return False
        
        try:
            for clip_info in clip_infos:
                media_item = clip_info.get("mediaPoolItem")
                start_frame = clip_info.get("startFrame", 0)
                end_frame = clip_info.get("endFrame")
                
                if media_item:
                    # 使用 AppendToTimeline 加入片段
                    result = self._media_pool.AppendToTimeline([{
                        "mediaPoolItem": media_item,
                        "startFrame": start_frame,
                        "endFrame": end_frame,
                        "trackIndex": track_index
                    }])
                    
                    if not result:
                        logger.warning(f"無法加入片段")
            
            return True
        
        except Exception as e:
            logger.error(f"加入片段時發生錯誤: {e}")
            return False
    
    def get_media_pool_items(self) -> List[Any]:
        """
        取得媒體池中的所有項目
        
        Returns:
            媒體池項目列表
        """
        if self._media_pool is None:
            return []
        
        try:
            root_folder = self._media_pool.GetRootFolder()
            if root_folder:
                clips = root_folder.GetClipList()
                return clips if clips else []
        except Exception as e:
            logger.error(f"取得媒體池項目時發生錯誤: {e}")
        
        return []


def check_resolve_connection() -> Tuple[bool, str]:
    """
    檢查是否可以連接到 DaVinci Resolve
    
    Returns:
        (是否可連接, 訊息)
    """
    try:
        api = ResolveAPI()
        project_name = api.project.GetName() if api.project else "未知"
        return True, f"已連接到專案: {project_name}"
    except ResolveAPIError as e:
        return False, str(e)
    except Exception as e:
        return False, f"連接失敗: {e}"


def get_resolve_version() -> Optional[str]:
    """
    取得 DaVinci Resolve 版本
    
    Returns:
        版本字串，若無法取得則回傳 None
    """
    try:
        api = ResolveAPI()
        if api.resolve:
            return api.resolve.GetVersion()
    except Exception:
        pass
    
    return None
