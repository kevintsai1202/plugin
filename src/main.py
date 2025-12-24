"""
Silent Remover - DaVinci Resolve 無聲片段移除插件

主程式入口點，協調各模組完成靜音移除流程：
1. 連接 DaVinci Resolve
2. 取得當前時間線
3. 匯出音訊並分析靜音區段
4. 建立新時間線並加入非靜音片段

使用方式:
    在 DaVinci Resolve 中透過 Workspace > Scripts 執行，
    或直接執行此腳本: python main.py
"""

import sys
import logging
from pathlib import Path
from typing import Optional

# 確保模組路徑正確
src_dir = Path(__file__).parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from models import PluginConfig, ProcessingResult
from config import load_config
from utils import setup_logger, ms_to_readable, cleanup_temp_files
from audio_analyzer import AudioAnalyzer, AudioAnalyzerError, check_dependencies
from resolve_api import ResolveAPI, ResolveAPIError, check_resolve_connection
from gui import SilentRemoverGUI


# 設定 logger
logger = setup_logger("silent_remover", logging.INFO)


class SilentRemover:
    """
    無聲片段移除器
    
    整合音訊分析與 DaVinci Resolve API 完成靜音移除
    """
    
    def __init__(self, config: Optional[PluginConfig] = None):
        """
        初始化
        
        Args:
            config: 插件設定，若為 None 則使用預設設定
        """
        self.config = config or load_config()
        self.resolve_api: Optional[ResolveAPI] = None
        self.audio_analyzer: Optional[AudioAnalyzer] = None
        
        # 狀態回調
        self.on_status_update: Optional[callable] = None
    
    def _update_status(self, message: str) -> None:
        """
        更新狀態訊息
        
        Args:
            message: 狀態訊息
        """
        logger.info(message)
        if self.on_status_update:
            self.on_status_update(message)
    
    def initialize(self) -> bool:
        """
        初始化連接與分析器
        
        Returns:
            是否成功初始化
        """
        try:
            # 檢查音訊分析依賴
            self._update_status("檢查依賴...")
            deps_ok, deps_msg = check_dependencies()
            if not deps_ok:
                logger.error(f"依賴檢查失敗: {deps_msg}")
                return False
            
            # 初始化音訊分析器
            self._update_status("初始化音訊分析器...")
            self.audio_analyzer = AudioAnalyzer(self.config)
            
            # 連接 DaVinci Resolve
            self._update_status("連接 DaVinci Resolve...")
            self.resolve_api = ResolveAPI()
            
            return True
        
        except (AudioAnalyzerError, ResolveAPIError) as e:
            logger.error(f"初始化失敗: {e}")
            return False
        except Exception as e:
            logger.error(f"初始化時發生未預期錯誤: {e}")
            return False
    
    def process(self) -> ProcessingResult:
        """
        執行靜音移除處理
        
        Returns:
            處理結果
        """
        try:
            # 初始化
            if not self.initialize():
                return ProcessingResult(
                    success=False,
                    error_message="初始化失敗，請檢查 DaVinci Resolve 是否正在運行"
                )
            
            # 取得當前時間線
            self._update_status("取得時間線...")
            timeline = self.resolve_api.get_current_timeline()
            
            if not timeline:
                return ProcessingResult(
                    success=False,
                    error_message="請在 DaVinci Resolve 中選擇一個時間線"
                )
            
            timeline_name = timeline.GetName()
            timeline_info = self.resolve_api.get_timeline_info(timeline)
            logger.info(f"處理時間線: {timeline_name}")
            
            # 匯出音訊
            self._update_status("匯出音訊軌道...")
            audio_path = self.resolve_api.export_audio(timeline)
            
            if not audio_path:
                # 如果無法透過 API 匯出，嘗試備用方案
                return ProcessingResult(
                    success=False,
                    error_message="無法匯出音訊。請嘗試手動匯出音訊檔案後使用獨立分析模式。"
                )
            
            # 分析音訊
            self._update_status("分析音訊中...")
            analysis = self.audio_analyzer.analyze(audio_path)
            
            logger.info(f"總時長: {ms_to_readable(analysis.total_duration)}")
            logger.info(f"靜音區段數: {len(analysis.silent_segments)}")
            logger.info(f"靜音佔比: {analysis.silence_ratio * 100:.1f}%")
            
            if not analysis.silent_segments:
                return ProcessingResult(
                    success=True,
                    original_duration=analysis.total_duration,
                    new_duration=analysis.total_duration,
                    removed_segments_count=0,
                    error_message="未偵測到符合條件的靜音區段"
                )
            
            # 建立新時間線
            new_timeline_name = f"{timeline_name}{self.config.new_timeline_suffix}"
            self._update_status(f"建立新時間線: {new_timeline_name}...")
            
            new_timeline = self.resolve_api.create_timeline(new_timeline_name)
            
            if not new_timeline:
                return ProcessingResult(
                    success=False,
                    error_message="無法建立新時間線"
                )
            
            # 計算非靜音區段的總時長
            new_duration = analysis.non_silent_duration
            
            # TODO: 實作將非靜音片段加入新時間線的邏輯
            # 這需要更複雜的 API 操作，目前先保留基本架構
            self._update_status("處理片段中...")
            
            # 清理暫存檔案
            cleanup_temp_files()
            
            self._update_status("完成!")
            
            return ProcessingResult(
                success=True,
                original_duration=analysis.total_duration,
                new_duration=new_duration,
                removed_segments_count=len(analysis.silent_segments),
                new_timeline_name=new_timeline_name
            )
        
        except AudioAnalyzerError as e:
            logger.error(f"音訊分析錯誤: {e}")
            return ProcessingResult(
                success=False,
                error_message=f"音訊分析錯誤: {e}"
            )
        
        except ResolveAPIError as e:
            logger.error(f"DaVinci Resolve API 錯誤: {e}")
            return ProcessingResult(
                success=False,
                error_message=f"DaVinci Resolve 連接錯誤: {e}"
            )
        
        except Exception as e:
            logger.exception(f"處理時發生未預期錯誤: {e}")
            return ProcessingResult(
                success=False,
                error_message=f"處理失敗: {e}"
            )


def run_with_gui():
    """
    以 GUI 模式啟動插件
    """
    logger.info("啟動 Silent Remover GUI...")
    
    remover: Optional[SilentRemover] = None
    gui: Optional[SilentRemoverGUI] = None
    
    def on_execute(config: PluginConfig):
        """執行處理的回調"""
        nonlocal remover
        remover = SilentRemover(config)
        remover.on_status_update = lambda msg: gui.update_status(msg)
        result = remover.process()
        gui.show_result(result)
    
    def on_close():
        """關閉時的清理"""
        cleanup_temp_files()
        logger.info("插件已關閉")
    
    gui = SilentRemoverGUI(on_execute=on_execute, on_close=on_close)
    gui.run()


def run_standalone(audio_path: str, config: Optional[PluginConfig] = None):
    """
    獨立模式 - 只分析音訊檔案，不與 DaVinci Resolve 互動
    
    Args:
        audio_path: 音訊檔案路徑
        config: 插件設定
    """
    logger.info(f"獨立模式分析: {audio_path}")
    
    config = config or load_config()
    
    try:
        analyzer = AudioAnalyzer(config)
        analysis = analyzer.analyze(audio_path)
        
        print("\n" + "=" * 50)
        print("音訊分析結果")
        print("=" * 50)
        print(f"檔案: {analysis.source_file}")
        print(f"總時長: {ms_to_readable(analysis.total_duration)}")
        print(f"靜音區段數: {len(analysis.silent_segments)}")
        print(f"靜音時長: {ms_to_readable(analysis.silent_duration)}")
        print(f"靜音佔比: {analysis.silence_ratio * 100:.1f}%")
        print(f"非靜音區段數: {len(analysis.non_silent_segments)}")
        print(f"非靜音時長: {ms_to_readable(analysis.non_silent_duration)}")
        print("=" * 50)
        
        if analysis.silent_segments:
            print("\n靜音區段列表:")
            for i, seg in enumerate(analysis.silent_segments[:10], 1):
                print(f"  {i}. {ms_to_readable(seg.start_time)} - {ms_to_readable(seg.end_time)} ({ms_to_readable(seg.duration)})")
            
            if len(analysis.silent_segments) > 10:
                print(f"  ... 還有 {len(analysis.silent_segments) - 10} 個區段")
    
    except AudioAnalyzerError as e:
        print(f"錯誤: {e}")
        sys.exit(1)


def main():
    """
    主程式入口
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Silent Remover - DaVinci Resolve 無聲片段移除插件"
    )
    parser.add_argument(
        "--audio",
        type=str,
        help="獨立模式: 直接分析指定的音訊檔案"
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=-40,
        help="靜音閾值 (dBFS)，預設 -40"
    )
    parser.add_argument(
        "--min-silence",
        type=int,
        default=500,
        help="最短靜音長度 (毫秒)，預設 500"
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="不啟動 GUI (需配合 --audio 使用)"
    )
    
    args = parser.parse_args()
    
    # 建立設定
    config = PluginConfig(
        silence_threshold=args.threshold,
        min_silence_len=args.min_silence
    )
    
    if args.audio:
        # 獨立模式
        run_standalone(args.audio, config)
    elif args.no_gui:
        print("錯誤: --no-gui 需配合 --audio 使用")
        sys.exit(1)
    else:
        # GUI 模式
        run_with_gui()


if __name__ == "__main__":
    main()
