"""
資料模型單元測試

測試 models.py 中定義的資料結構
"""

import pytest
import sys
from pathlib import Path

# 將 src 加入模組搜尋路徑
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from models import SilentSegment, AudioAnalysisResult, PluginConfig, ProcessingResult


class TestSilentSegment:
    """測試 SilentSegment 類別"""
    
    def test_create_segment(self):
        """測試建立靜音片段"""
        segment = SilentSegment(start_time=1000.0, end_time=2000.0)
        assert segment.start_time == 1000.0
        assert segment.end_time == 2000.0
    
    def test_duration_property(self):
        """測試持續時間計算"""
        segment = SilentSegment(start_time=1000.0, end_time=3500.0)
        assert segment.duration == 2500.0
    
    def test_zero_duration(self):
        """測試零長度片段"""
        segment = SilentSegment(start_time=1000.0, end_time=1000.0)
        assert segment.duration == 0.0
    
    def test_repr(self):
        """測試字串表示"""
        segment = SilentSegment(start_time=1000.0, end_time=2000.0)
        repr_str = repr(segment)
        assert "1000ms" in repr_str
        assert "2000ms" in repr_str


class TestAudioAnalysisResult:
    """測試 AudioAnalysisResult 類別"""
    
    def test_create_empty_result(self):
        """測試建立空結果"""
        result = AudioAnalysisResult(
            source_file="test.wav",
            total_duration=10000.0
        )
        assert result.source_file == "test.wav"
        assert result.total_duration == 10000.0
        assert len(result.silent_segments) == 0
        assert len(result.non_silent_segments) == 0
    
    def test_silent_duration(self):
        """測試靜音時長計算"""
        result = AudioAnalysisResult(
            source_file="test.wav",
            total_duration=10000.0,
            silent_segments=[
                SilentSegment(0, 1000),
                SilentSegment(5000, 7000)
            ]
        )
        assert result.silent_duration == 3000.0
    
    def test_non_silent_duration(self):
        """測試非靜音時長計算"""
        result = AudioAnalysisResult(
            source_file="test.wav",
            total_duration=10000.0,
            non_silent_segments=[(1000, 5000), (7000, 10000)]
        )
        assert result.non_silent_duration == 7000.0
    
    def test_silence_ratio(self):
        """測試靜音佔比計算"""
        result = AudioAnalysisResult(
            source_file="test.wav",
            total_duration=10000.0,
            silent_segments=[
                SilentSegment(0, 2500)
            ]
        )
        assert result.silence_ratio == 0.25
    
    def test_silence_ratio_zero_duration(self):
        """測試零時長時的靜音佔比"""
        result = AudioAnalysisResult(
            source_file="test.wav",
            total_duration=0.0
        )
        assert result.silence_ratio == 0.0


class TestPluginConfig:
    """測試 PluginConfig 類別"""
    
    def test_default_values(self):
        """測試預設值"""
        config = PluginConfig()
        assert config.silence_threshold == -40
        assert config.min_silence_len == 500
        assert config.keep_silence == 100
        assert config.create_new_timeline is True
        assert config.new_timeline_suffix == "_no_silence"
    
    def test_custom_values(self):
        """測試自訂值"""
        config = PluginConfig(
            silence_threshold=-50,
            min_silence_len=300,
            keep_silence=50
        )
        assert config.silence_threshold == -50
        assert config.min_silence_len == 300
        assert config.keep_silence == 50
    
    def test_validate_valid_config(self):
        """測試有效設定驗證"""
        config = PluginConfig()
        errors = config.validate()
        assert len(errors) == 0
        assert config.is_valid() is True
    
    def test_validate_invalid_threshold(self):
        """測試無效閾值驗證"""
        config = PluginConfig(silence_threshold=10)
        errors = config.validate()
        assert len(errors) > 0
        assert config.is_valid() is False
    
    def test_validate_invalid_min_silence_len(self):
        """測試無效靜音長度驗證"""
        config = PluginConfig(min_silence_len=-100)
        errors = config.validate()
        assert len(errors) > 0
    
    def test_validate_keep_silence_too_large(self):
        """測試保留邊緣過大驗證"""
        config = PluginConfig(min_silence_len=500, keep_silence=300)
        errors = config.validate()
        assert len(errors) > 0
    
    def test_to_dict(self):
        """測試轉換為字典"""
        config = PluginConfig(silence_threshold=-35)
        data = config.to_dict()
        assert data["silence_threshold"] == -35
        assert "min_silence_len" in data
    
    def test_from_dict(self):
        """測試從字典建立"""
        data = {
            "silence_threshold": -45,
            "min_silence_len": 600
        }
        config = PluginConfig.from_dict(data)
        assert config.silence_threshold == -45
        assert config.min_silence_len == 600
        # 未指定的應使用預設值
        assert config.keep_silence == 100


class TestProcessingResult:
    """測試 ProcessingResult 類別"""
    
    def test_create_success_result(self):
        """測試建立成功結果"""
        result = ProcessingResult(
            success=True,
            original_duration=60000.0,
            new_duration=45000.0,
            removed_segments_count=5,
            new_timeline_name="test_no_silence"
        )
        assert result.success is True
        assert result.error_message is None
    
    def test_create_failure_result(self):
        """測試建立失敗結果"""
        result = ProcessingResult(
            success=False,
            error_message="無法連接到 DaVinci Resolve"
        )
        assert result.success is False
        assert result.error_message == "無法連接到 DaVinci Resolve"
    
    def test_saved_duration(self):
        """測試節省時長計算"""
        result = ProcessingResult(
            success=True,
            original_duration=60000.0,
            new_duration=45000.0
        )
        assert result.saved_duration == 15000.0
    
    def test_saved_percentage(self):
        """測試節省百分比計算"""
        result = ProcessingResult(
            success=True,
            original_duration=100000.0,
            new_duration=75000.0
        )
        assert result.saved_percentage == 25.0
    
    def test_saved_percentage_zero_duration(self):
        """測試零時長時的節省百分比"""
        result = ProcessingResult(
            success=True,
            original_duration=0.0,
            new_duration=0.0
        )
        assert result.saved_percentage == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
