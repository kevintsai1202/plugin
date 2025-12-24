
import pytest
import tempfile
import json
import os
from pathlib import Path
from config import load_config, save_config, get_default_config
from models import PluginConfig

class TestGetDefaultConfig:
    def test_default_values(self):
        """測試預設值正確"""
        config = get_default_config()
        assert config.groq_api_key == ""
        assert config.model == "whisper-large-v3"

class TestLoadConfig:
    def test_load_nonexistent_file(self):
        """測試載入不存在的檔案回傳預設值"""
        config = load_config("/nonexistent/path/config.json")
        assert isinstance(config, PluginConfig)
        assert config.groq_api_key == ""

    def test_load_valid_config(self):
        """測試載入有效設定檔"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            config_data = {
                "groq_api_key": "test_key",
                "model": "distil-whisper"
            }
            json.dump(config_data, f)
            temp_path = f.name

        try:
            config = load_config(temp_path)
            assert config.groq_api_key == "test_key"
            assert config.model == "distil-whisper"
        finally:
            os.remove(temp_path)

class TestSaveConfig:
    def test_save_config(self):
        """測試儲存設定檔"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "test_config.json"
            
            config = PluginConfig(groq_api_key="saved_key")
            
            # 測試儲存
            assert save_config(config, str(config_path)) is True
            assert config_path.exists()
            
            # 驗證內容
            with open(config_path, "r", encoding="utf-8") as f:
                saved_data = json.load(f)
                assert saved_data["groq_api_key"] == "saved_key"
