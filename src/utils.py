"""
工具函式模組

提供通用工具函式，包含：
- 時間格式轉換
- 檔案路徑處理
- 日誌記錄
"""

import logging
import os
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Optional


# 設定日誌
def setup_logger(
    name: str = "silent_remover",
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    disable_console: bool = False
) -> logging.Logger:
    """
    設定並回傳 logger
    
    Args:
        name: Logger 名稱
        level: 日誌等級
        log_file: 日誌檔案路徑 (可選)
        disable_console: 是否禁用控制台輸出 (DaVinci Resolve 環境建議禁用)
    
    Returns:
        設定好的 Logger 實例
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重複添加 handler
    if logger.handlers:
        return logger
    
    # 建立格式化器
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # 控制台 handler (如果未禁用)
    if not disable_console:
        try:
            import sys
            # 嘗試設定編碼
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            console_handler = logging.StreamHandler()
            console_handler.setLevel(level)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        except Exception:
            # 如果控制台設定失敗，跳過
            pass
    
    # 檔案 handler (如果指定)
    if log_file:
        try:
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception:
            pass
    
    # 如果沒有任何 handler，添加 NullHandler
    if not logger.handlers:
        logger.addHandler(logging.NullHandler())
    
    return logger


# 預設 logger - 在 DaVinci Resolve 環境中禁用控制台
def _is_resolve_environment():
    """檢查是否在 DaVinci Resolve 環境中"""
    try:
        import sys
        # 檢查是否為 Fusion/Resolve 環境
        return 'fusion' in sys.modules or 'DaVinciResolveScript' in sys.modules
    except Exception:
        return False

logger = setup_logger(disable_console=_is_resolve_environment())


def ms_to_timecode(ms: float, fps: float = 24.0) -> str:
    """
    將毫秒轉換為時間碼格式 (HH:MM:SS:FF)
    
    Args:
        ms: 毫秒數
        fps: 幀率，預設 24fps
    
    Returns:
        時間碼字串 (HH:MM:SS:FF)
    """
    total_seconds = ms / 1000.0
    hours = int(total_seconds // 3600)
    minutes = int((total_seconds % 3600) // 60)
    seconds = int(total_seconds % 60)
    frames = int((total_seconds % 1) * fps)
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{frames:02d}"


def timecode_to_ms(timecode: str, fps: float = 24.0) -> float:
    """
    將時間碼轉換為毫秒
    
    Args:
        timecode: 時間碼字串 (HH:MM:SS:FF)
        fps: 幀率，預設 24fps
    
    Returns:
        毫秒數
    """
    parts = timecode.split(":")
    if len(parts) != 4:
        raise ValueError(f"無效的時間碼格式: {timecode}")
    
    hours, minutes, seconds, frames = map(int, parts)
    
    total_seconds = hours * 3600 + minutes * 60 + seconds + (frames / fps)
    return total_seconds * 1000.0


def ms_to_readable(ms: float) -> str:
    """
    將毫秒轉換為易讀格式
    
    Args:
        ms: 毫秒數
    
    Returns:
        易讀格式字串 (例如: "1分30秒")
    """
    total_seconds = ms / 1000.0
    
    if total_seconds < 60:
        return f"{total_seconds:.1f}秒"
    
    minutes = int(total_seconds // 60)
    seconds = total_seconds % 60
    
    if minutes < 60:
        return f"{minutes}分{seconds:.0f}秒"
    
    hours = minutes // 60
    minutes = minutes % 60
    
    return f"{hours}時{minutes}分{seconds:.0f}秒"


def get_temp_dir() -> Path:
    """
    取得暫存目錄路徑
    
    Returns:
        暫存目錄 Path 物件
    """
    temp_dir = Path(tempfile.gettempdir()) / "silent_remover"
    temp_dir.mkdir(parents=True, exist_ok=True)
    return temp_dir


def get_temp_file(suffix: str = ".wav") -> Path:
    """
    取得暫存檔案路徑
    
    Args:
        suffix: 檔案副檔名
    
    Returns:
        暫存檔案 Path 物件
    """
    temp_dir = get_temp_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return temp_dir / f"audio_{timestamp}{suffix}"


def cleanup_temp_files(max_age_hours: int = 24) -> int:
    """
    清理過期的暫存檔案
    
    Args:
        max_age_hours: 檔案保留時間 (小時)
    
    Returns:
        清理的檔案數量
    """
    temp_dir = get_temp_dir()
    if not temp_dir.exists():
        return 0
    
    now = datetime.now()
    cleaned = 0
    
    for file in temp_dir.iterdir():
        if file.is_file():
            # 取得檔案修改時間
            mtime = datetime.fromtimestamp(file.stat().st_mtime)
            age_hours = (now - mtime).total_seconds() / 3600
            
            if age_hours > max_age_hours:
                try:
                    file.unlink()
                    cleaned += 1
                    logger.debug(f"已清理暫存檔案: {file}")
                except OSError as e:
                    logger.warning(f"無法清理暫存檔案 {file}: {e}")
    
    if cleaned > 0:
        logger.info(f"已清理 {cleaned} 個暫存檔案")
    
    return cleaned


def ensure_path_exists(path: str) -> Path:
    """
    確保路徑的父目錄存在
    
    Args:
        path: 檔案路徑
    
    Returns:
        Path 物件
    """
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def is_valid_audio_file(path: str) -> bool:
    """
    檢查是否為有效的音訊檔案
    
    Args:
        path: 檔案路徑
    
    Returns:
        True 表示為支援的音訊格式
    """
    supported_extensions = {".wav", ".mp3", ".aac", ".m4a", ".flac", ".ogg"}
    p = Path(path)
    
    if not p.exists():
        return False
    
    return p.suffix.lower() in supported_extensions
