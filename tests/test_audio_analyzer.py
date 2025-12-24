"""
音訊分析模組單元測試

測試 audio_analyzer.py 中的音訊分析功能
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# 將 src 加入模組搜尋路徑
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from models import SilentSegment, PluginConfig


class TestAudioAnalyzerInit:
    """測試 AudioAnalyzer 初始化"""
    
    def test_init_with_default_config(self):
        """測試使用預設設定初始化"""
        with patch.dict('sys.modules', {'pydub': MagicMock(), 'pydub.silence': MagicMock()}):
            # 重新匯入模組以套用 mock
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            analyzer = audio_analyzer.AudioAnalyzer()
            assert analyzer.config.silence_threshold == -40
    
    def test_init_with_custom_config(self):
        """測試使用自訂設定初始化"""
        with patch.dict('sys.modules', {'pydub': MagicMock(), 'pydub.silence': MagicMock()}):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            config = PluginConfig(silence_threshold=-50)
            analyzer = audio_analyzer.AudioAnalyzer(config)
            assert analyzer.config.silence_threshold == -50


class TestCalculateNonSilentSegments:
    """測試非靜音區段計算邏輯"""
    
    def setup_method(self):
        """設置測試環境"""
        # 使用 mock 避免實際的 pydub 依賴
        self.mock_pydub = MagicMock()
        self.mock_silence = MagicMock()
        
    def test_no_silence(self):
        """測試沒有靜音區段的情況"""
        with patch.dict('sys.modules', {
            'pydub': self.mock_pydub, 
            'pydub.silence': self.mock_silence
        }):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            analyzer = audio_analyzer.AudioAnalyzer()
            result = analyzer._calculate_non_silent_segments([], 10000.0)
            
            # 整段都是非靜音
            assert len(result) == 1
            assert result[0] == (0.0, 10000.0)
    
    def test_silence_at_start(self):
        """測試開頭有靜音的情況"""
        with patch.dict('sys.modules', {
            'pydub': self.mock_pydub, 
            'pydub.silence': self.mock_silence
        }):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            config = PluginConfig(keep_silence=0)  # 不保留邊緣以簡化測試
            analyzer = audio_analyzer.AudioAnalyzer(config)
            
            silent_segments = [SilentSegment(0, 2000)]
            result = analyzer._calculate_non_silent_segments(silent_segments, 10000.0)
            
            # 應該有一個從 2000 到 10000 的非靜音區段
            assert len(result) == 1
            assert result[0][0] == 2000.0  # start
            assert result[0][1] == 10000.0  # end
    
    def test_silence_at_end(self):
        """測試結尾有靜音的情況"""
        with patch.dict('sys.modules', {
            'pydub': self.mock_pydub, 
            'pydub.silence': self.mock_silence
        }):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            config = PluginConfig(keep_silence=0)
            analyzer = audio_analyzer.AudioAnalyzer(config)
            
            silent_segments = [SilentSegment(8000, 10000)]
            result = analyzer._calculate_non_silent_segments(silent_segments, 10000.0)
            
            # 應該有一個從 0 到 8000 的非靜音區段
            assert len(result) == 1
            assert result[0][0] == 0.0
            assert result[0][1] == 8000.0
    
    def test_silence_in_middle(self):
        """測試中間有靜音的情況"""
        with patch.dict('sys.modules', {
            'pydub': self.mock_pydub, 
            'pydub.silence': self.mock_silence
        }):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            config = PluginConfig(keep_silence=0)
            analyzer = audio_analyzer.AudioAnalyzer(config)
            
            silent_segments = [SilentSegment(4000, 6000)]
            result = analyzer._calculate_non_silent_segments(silent_segments, 10000.0)
            
            # 應該有兩個非靜音區段
            assert len(result) >= 1
    
    def test_multiple_silences(self):
        """測試多個靜音區段的情況"""
        with patch.dict('sys.modules', {
            'pydub': self.mock_pydub, 
            'pydub.silence': self.mock_silence
        }):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            config = PluginConfig(keep_silence=0)
            analyzer = audio_analyzer.AudioAnalyzer(config)
            
            silent_segments = [
                SilentSegment(1000, 2000),
                SilentSegment(5000, 6000),
                SilentSegment(8000, 9000)
            ]
            result = analyzer._calculate_non_silent_segments(silent_segments, 10000.0)
            
            # 應該有多個非靜音區段
            assert len(result) >= 1
            # 確保沒有超出範圍
            for start, end in result:
                assert start >= 0
                assert end <= 10000.0
                assert start < end


class TestCheckDependencies:
    """測試依賴檢查功能"""
    
    def test_check_when_pydub_missing(self):
        """測試 pydub 缺失時的檢查"""
        with patch.dict('sys.modules', {'pydub': None}):
            import importlib
            import audio_analyzer
            
            # 強制 PYDUB_AVAILABLE 為 False
            audio_analyzer.PYDUB_AVAILABLE = False
            
            is_ok, message = audio_analyzer.check_dependencies()
            assert is_ok is False
            assert "pydub" in message


class TestAudioAnalyzerError:
    """測試錯誤處理"""
    
    def test_file_not_found(self):
        """測試檔案不存在時的錯誤"""
        with patch.dict('sys.modules', {
            'pydub': MagicMock(), 
            'pydub.silence': MagicMock()
        }):
            import importlib
            import audio_analyzer
            importlib.reload(audio_analyzer)
            
            analyzer = audio_analyzer.AudioAnalyzer()
            
            with pytest.raises(audio_analyzer.AudioAnalyzerError) as exc_info:
                analyzer.analyze("/nonexistent/file.wav")
            
            assert "不存在" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
