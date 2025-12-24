"""
設定管理模組

負責載入、儲存與管理插件設定，包含：
- 從 JSON 檔案載入設定
- 儲存設定到 JSON 檔案
- 提供預設設定
"""

import json
import os
from pathlib import Path
from typing import Optional

from models import PluginConfig


# 預設設定檔路徑
DEFAULT_CONFIG_DIR = Path(__file__).parent.parent / "config"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "default_config.json"


def get_default_config() -> PluginConfig:
    """
    取得預設設定
    
    Returns:
        預設的 PluginConfig 實例
    """
    return PluginConfig()


def load_config(config_path: Optional[str] = None) -> PluginConfig:
    """
    從檔案載入設定
    
    Args:
        config_path: 設定檔路徑，若為 None 則使用預設路徑
    
    Returns:
        PluginConfig 實例
    """
    if config_path is None:
        config_path = str(DEFAULT_CONFIG_FILE)
    
    path = Path(config_path)
    
    # 若設定檔不存在，回傳預設設定
    if not path.exists():
        return get_default_config()
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return PluginConfig.from_dict(data)
    except (json.JSONDecodeError, IOError) as e:
        print(f"警告: 無法載入設定檔 {config_path}: {e}")
        return get_default_config()


def save_config(config: PluginConfig, config_path: Optional[str] = None) -> bool:
    """
    儲存設定到檔案
    
    Args:
        config: 要儲存的設定
        config_path: 設定檔路徑，若為 None 則使用預設路徑
    
    Returns:
        True 表示儲存成功
    """
    if config_path is None:
        config_path = str(DEFAULT_CONFIG_FILE)
    
    path = Path(config_path)
    
    # 確保目錄存在
    path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(config.to_dict(), f, indent=2, ensure_ascii=False)
        return True
    except IOError as e:
        print(f"錯誤: 無法儲存設定檔 {config_path}: {e}")
        return False


def create_default_config_file() -> bool:
    """
    建立預設設定檔
    
    Returns:
        True 表示建立成功
    """
    return save_config(get_default_config(), str(DEFAULT_CONFIG_FILE))


def config_exists(config_path: Optional[str] = None) -> bool:
    """
    檢查設定檔是否存在
    
    Args:
        config_path: 設定檔路徑，若為 None 則檢查預設路徑
    
    Returns:
        True 表示設定檔存在
    """
    if config_path is None:
        config_path = str(DEFAULT_CONFIG_FILE)
    
    return Path(config_path).exists()


# 模組初始化時確保預設設定檔存在
if not config_exists():
    create_default_config_file()
