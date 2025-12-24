"""
設定模組單元測試

測試 config.py 中的設定管理功能
"""

import pytest
import json
import tempfile
import sys
from pathlib import Path

# 將 src 加入模組搜尋路徑
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from models import PluginConfig
from config import (
    get_default_config,
    load_config,
    save_config,
    config_exists
)


class TestGetDefaultConfig:
    """測試取得預設設定"""
    
    def test_returns_plugin_config(self):
        """測試回傳 PluginConfig 物件"""
        config = get_default_config()
        assert isinstance(config, PluginConfig)
    
    def test_default_values(self):
        """測試預設值正確"""
        config = get_default_config()
        assert config.silence_threshold == -40
        assert config.min_silence_len == 500


class TestLoadConfig:
    """測試載入設定"""
    
    def test_load_nonexistent_file(self):
        """測試載入不存在的檔案回傳預設值"""
        config = load_config("/nonexistent/path/config.json")
        assert isinstance(config, PluginConfig)
        assert config.silence_threshold == -40
    
    def test_load_valid_config(self):
        """測試載入有效設定檔"""
        # 建立暫時設定檔
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            config_data = {
                "silence_threshold": -50,
                "min_silence_len": 300
            }
            json.dump(config_data, f)
            temp_path = f.name
        
        try:
            config = load_config(temp_path)
            assert config.silence_threshold == -50
            assert config.min_silence_len == 300
        finally:
            Path(temp_path).unlink()
    
    def test_load_invalid_json(self):
        """測試載入無效 JSON 回傳預設值"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("{ invalid json }")
            temp_path = f.name
        
        try:
            config = load_config(temp_path)
            # 應回傳預設值
            assert config.silence_threshold == -40
        finally:
            Path(temp_path).unlink()


class TestSaveConfig:
    """測試儲存設定"""
    
    def test_save_config(self):
        """測試儲存設定檔"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "test_config.json"
            
            config = PluginConfig(silence_threshold=-45)
            result = save_config(config, str(config_path))
            
            assert result is True
            assert config_path.exists()
            
            # 驗證內容
            with open(config_path, "r", encoding="utf-8") as f:
                saved_data = json.load(f)
            
            assert saved_data["silence_threshold"] == -45
    
    def test_save_creates_parent_dirs(self):
        """測試儲存時自動建立父目錄"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "subdir" / "nested" / "config.json"
            
            config = PluginConfig()
            result = save_config(config, str(config_path))
            
            assert result is True
            assert config_path.exists()


class TestConfigExists:
    """測試設定檔存在檢查"""
    
    def test_exists_true(self):
        """測試檔案存在"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            f.write("{}")
            temp_path = f.name
        
        try:
            assert config_exists(temp_path) is True
        finally:
            Path(temp_path).unlink()
    
    def test_exists_false(self):
        """測試檔案不存在"""
        assert config_exists("/nonexistent/config.json") is False


class TestConfigRoundTrip:
    """測試設定儲存與載入的完整流程"""
    
    def test_save_and_load(self):
        """測試儲存後載入的完整性"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.json"
            
            # 建立自訂設定
            original = PluginConfig(
                silence_threshold=-55,
                min_silence_len=800,
                keep_silence=150,
                create_new_timeline=False,
                new_timeline_suffix="_silent_removed"
            )
            
            # 儲存
            save_config(original, str(config_path))
            
            # 載入
            loaded = load_config(str(config_path))
            
            # 驗證
            assert loaded.silence_threshold == original.silence_threshold
            assert loaded.min_silence_len == original.min_silence_len
            assert loaded.keep_silence == original.keep_silence
            assert loaded.create_new_timeline == original.create_new_timeline
            assert loaded.new_timeline_suffix == original.new_timeline_suffix


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
