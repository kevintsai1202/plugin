"""
Groq 字幕生成器 - DaVinci Resolve 插件

主程式入口點
"""

import sys
import logging
from pathlib import Path
from typing import Optional, List

# 確保模組路徑正確
src_dir = Path(__file__).parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from models import PluginConfig, SubtitleAnalysisResult, SubtitleSegment
from config import load_config
from utils import setup_logger, cleanup_temp_files
from subtitle_generator import SubtitleGenerator, check_dependencies
from resolve_api import ResolveAPI, ResolveAPIError
from gui import SubtitleGeneratorGUI

# 設定 logger
logger = setup_logger("subtitle_generator", logging.INFO)

class AppController:
    """
    應用程式控制器
    """
    
    def __init__(self):
        self.resolve_api: Optional[ResolveAPI] = None
        self.generator: Optional[SubtitleGenerator] = None
        self.current_timeline = None
        
    def initialize(self) -> bool:
        """初始化"""
        try:
            # 檢查依賴
            ok, msg = check_dependencies()
            if not ok:
                logger.error(msg)
                raise Exception(msg)

            # 連接 Resolve
            self.resolve_api = ResolveAPI()
            
            return True
        except Exception as e:
            logger.error(f"初始化失敗: {e}")
            raise

    def analyze_audio(self, config: PluginConfig) -> SubtitleAnalysisResult:
        """分析音訊並生成字幕"""
        if not self.resolve_api:
            self.initialize()
            
        self.generator = SubtitleGenerator(config)
        
        # 1. 取得當前時間線
        timeline = self.resolve_api.get_current_timeline()
        if not timeline:
            raise Exception("請先在 DaVinci Resolve 中選擇一個時間線")
        self.current_timeline = timeline
        
        # 2. 匯出音訊
        logger.info("正在匯出音訊...")
        audio_path = self.resolve_api.export_audio(timeline)
        if not audio_path:
            raise Exception("無法匯出音訊")

        # 3. 生成字幕
        logger.info("正在生成字幕...")
        result = self.generator.generate_subtitles(audio_path)
        
        # 清理音訊暫存檔 (但如果使用者要重試可能需要保留？ 暫時先清理)
        # cleanup_temp_files()
        # Better to cleanup at exit or next run

        return result

    def generate_timeline_subtitles(self, segments: List[SubtitleSegment]):
        """將字幕加入時間線"""
        if not self.resolve_api or not self.current_timeline:
            raise Exception("尚未初始化或未選擇時間線")

        logger.info(f"正在將 {len(segments)} 個字幕片段加入時間線...")
        success = self.resolve_api.add_subtitles_to_timeline(self.current_timeline, segments)

        if not success:
            raise Exception("加入字幕失敗，請檢查 DaVinci Resolve 日誌")

        cleanup_temp_files()

def main():
    """主程式入口"""
    logger.info("啟動 Groq 字幕生成器...")
    
    controller = AppController()
    
    def on_analyze(config: PluginConfig) -> SubtitleAnalysisResult:
        return controller.analyze_audio(config)

    def on_generate(segments: List[SubtitleSegment]):
        controller.generate_timeline_subtitles(segments)

    def on_close():
        cleanup_temp_files()
        logger.info("插件已關閉")
        
    gui = SubtitleGeneratorGUI(
        on_analyze=on_analyze,
        on_generate=on_generate,
        on_close=on_close
    )
    gui.run()

if __name__ == "__main__":
    main()
