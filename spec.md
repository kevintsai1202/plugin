# DaVinci Resolve 無聲片段移除插件 - 規格文件

## 1. 概述

### 1.1 目標
開發一個 DaVinci Resolve 插件，可自動偵測並移除時間線上的無聲（靜音）片段，提升影片剪輯效率。

### 1.2 適用場景
- Podcast 後製
- 訪談影片剪輯
- 教學影片製作
- 任何需要去除沉默/停頓的影片編輯工作

---

## 2. 架構與技術選型

### 2.1 技術選型

| 項目 | 選擇 | 理由 |
|------|------|------|
| 主程式語言 | Python 3.6+ | DaVinci Resolve 官方支援，生態系豐富 |
| 音訊分析 | pydub + ffmpeg | 成熟的音訊處理庫，可偵測靜音區段 |
| GUI 框架 | tkinter | Python 內建，無需額外安裝 |
| DaVinci API | DaVinciResolveScript | 官方 Scripting API |

### 2.2 系統架構

```
┌─────────────────────────────────────────────────────────────┐
│                    Silent Remover Plugin                     │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │    GUI      │  │   Config    │  │   Logger            │  │
│  │  (tkinter)  │  │  Manager    │  │                     │  │
│  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘  │
│         │                │                     │             │
│  ┌──────▼────────────────▼─────────────────────▼──────────┐ │
│  │                   Main Controller                       │ │
│  └──────┬────────────────────────────────────┬────────────┘ │
│         │                                    │              │
│  ┌──────▼──────────────┐      ┌──────────────▼───────────┐  │
│  │   Audio Analyzer    │      │   Resolve Integration    │  │
│  │   (pydub/ffmpeg)    │      │   (DaVinciResolveScript) │  │
│  └─────────────────────┘      └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
                            ┌───────────────────────┐
                            │   DaVinci Resolve     │
                            │   (Timeline/Media)    │
                            └───────────────────────┘
```

---

## 3. 資料模型

### 3.1 音訊分析結果

```python
@dataclass
class SilentSegment:
    """
    表示一個靜音片段
    """
    start_time: float      # 開始時間 (毫秒)
    end_time: float        # 結束時間 (毫秒)
    duration: float        # 持續時間 (毫秒)

@dataclass
class AudioAnalysisResult:
    """
    音訊分析結果
    """
    source_file: str                    # 原始檔案路徑
    total_duration: float               # 總時長 (毫秒)
    silent_segments: List[SilentSegment]  # 靜音片段列表
    non_silent_segments: List[Tuple[float, float]]  # 非靜音片段 (起始, 結束)
```

### 3.2 插件設定

```python
@dataclass
class PluginConfig:
    """
    插件設定
    """
    silence_threshold: int = -40    # 靜音閾值 (dBFS)，預設 -40dB
    min_silence_len: int = 500      # 最短靜音長度 (毫秒)，預設 500ms
    keep_silence: int = 100         # 保留靜音邊緣 (毫秒)，確保自然過渡
    create_new_timeline: bool = True  # 是否建立新時間線
    new_timeline_suffix: str = "_no_silence"  # 新時間線名稱後綴
```

---

## 4. 關鍵流程

### 4.1 主要處理流程

```mermaid
flowchart TD
    A[開始] --> B[取得當前時間線]
    B --> C{時間線存在?}
    C -->|否| D[顯示錯誤訊息]
    C -->|是| E[取得時間線上的片段]
    E --> F[匯出音訊軌道]
    F --> G[分析音訊偵測靜音]
    G --> H[計算非靜音區段]
    H --> I[建立新時間線]
    I --> J[將非靜音片段加入新時間線]
    J --> K[完成通知]
    K --> L[結束]
    D --> L
```

### 4.2 音訊分析流程

```mermaid
flowchart TD
    A[載入音訊檔案] --> B[轉換為統一格式]
    B --> C[使用 pydub 偵測靜音區段]
    C --> D[根據閾值過濾]
    D --> E[合併相鄰靜音區段]
    E --> F[計算非靜音區段]
    F --> G[回傳分析結果]
```

---

## 5. 虛擬碼

### 5.1 主程式進入點

```python
def main():
    """
    主程式進入點
    """
    # 1. 初始化 DaVinci Resolve 連接
    resolve = initialize_resolve_connection()
    
    # 2. 取得當前專案和時間線
    project = resolve.GetProjectManager().GetCurrentProject()
    timeline = project.GetCurrentTimeline()
    
    if not timeline:
        show_error("請先選擇一個時間線")
        return
    
    # 3. 顯示設定 GUI
    config = show_config_dialog()
    if not config:
        return  # 使用者取消
    
    # 4. 執行靜音移除
    result = remove_silence(timeline, config)
    
    # 5. 顯示結果
    show_result(result)
```

### 5.2 靜音移除核心邏輯

```python
def remove_silence(timeline, config):
    """
    移除時間線上的靜音片段
    
    Args:
        timeline: DaVinci Resolve 時間線物件
        config: 插件設定
    
    Returns:
        處理結果
    """
    # 1. 匯出音訊軌道
    audio_file = export_audio_track(timeline)
    
    # 2. 分析音訊偵測靜音
    analysis = analyze_audio(
        audio_file,
        silence_threshold=config.silence_threshold,
        min_silence_len=config.min_silence_len
    )
    
    # 3. 取得非靜音區段
    non_silent_ranges = get_non_silent_ranges(
        analysis.silent_segments,
        analysis.total_duration,
        keep_silence=config.keep_silence
    )
    
    # 4. 建立新時間線並加入非靜音片段
    new_timeline = create_timeline_with_segments(
        original_timeline=timeline,
        segments=non_silent_ranges,
        suffix=config.new_timeline_suffix
    )
    
    return {
        "original_duration": analysis.total_duration,
        "new_duration": calculate_total_duration(non_silent_ranges),
        "removed_segments": len(analysis.silent_segments),
        "new_timeline": new_timeline
    }
```

---

## 6. 系統脈絡圖

```mermaid
flowchart TB
    subgraph External["外部系統"]
        resolve["🎬 DaVinci Resolve<br/>專業影片編輯軟體"]
        ffmpeg["🔧 FFmpeg<br/>音訊處理引擎"]
    end
    
    editor["👤 影片編輯者<br/>使用 DaVinci Resolve 的用戶"]
    plugin["🔇 Silent Remover Plugin<br/>自動偵測並移除靜音片段"]
    
    editor -->|使用| plugin
    plugin -->|透過 API 控制| resolve
    plugin -->|呼叫進行音訊分析| ffmpeg
```

---

## 7. 模組關係圖

```mermaid
graph TB
    subgraph "Silent Remover Plugin"
        main[main.py<br/>主程式入口]
        gui[gui.py<br/>使用者介面]
        config[config.py<br/>設定管理]
        analyzer[audio_analyzer.py<br/>音訊分析]
        resolver[resolve_api.py<br/>DaVinci API 整合]
        models[models.py<br/>資料模型]
        utils[utils.py<br/>工具函式]
    end
    
    main --> gui
    main --> config
    main --> analyzer
    main --> resolver
    
    gui --> config
    analyzer --> models
    resolver --> models
    
    analyzer -.-> pydub[pydub]
    pydub -.-> ffmpeg[FFmpeg]
    resolver -.-> davinci[DaVinciResolveScript]
```

---

## 8. 序列圖

```mermaid
sequenceDiagram
    participant User as 使用者
    participant GUI as GUI
    participant Main as Main Controller
    participant Analyzer as Audio Analyzer
    participant Resolve as Resolve API
    participant DR as DaVinci Resolve
    
    User->>GUI: 點擊執行按鈕
    GUI->>Main: start_process(config)
    
    Main->>Resolve: get_current_timeline()
    Resolve->>DR: GetCurrentTimeline()
    DR-->>Resolve: timeline
    Resolve-->>Main: timeline
    
    Main->>Resolve: export_audio(timeline)
    Resolve->>DR: 匯出音訊
    DR-->>Resolve: audio_file_path
    Resolve-->>Main: audio_file_path
    
    Main->>Analyzer: analyze(audio_file, config)
    Analyzer->>Analyzer: detect_silence()
    Analyzer-->>Main: AnalysisResult
    
    Main->>Resolve: create_new_timeline(name)
    Resolve->>DR: CreateEmptyTimeline()
    DR-->>Resolve: new_timeline
    
    Main->>Resolve: add_clips(segments)
    Resolve->>DR: AppendToTimeline()
    DR-->>Resolve: success
    
    Main-->>GUI: result
    GUI-->>User: 顯示完成訊息
```

---

## 9. 類別圖

```mermaid
classDiagram
    class SilentSegment {
        +float start_time
        +float end_time
        +float duration
    }
    
    class AudioAnalysisResult {
        +str source_file
        +float total_duration
        +List~SilentSegment~ silent_segments
        +List~Tuple~ non_silent_segments
    }
    
    class PluginConfig {
        +int silence_threshold
        +int min_silence_len
        +int keep_silence
        +bool create_new_timeline
        +str new_timeline_suffix
        +load_from_file()
        +save_to_file()
    }
    
    class AudioAnalyzer {
        -str audio_file
        -PluginConfig config
        +analyze() AudioAnalysisResult
        -detect_silence() List~SilentSegment~
        -calculate_non_silent() List~Tuple~
    }
    
    class ResolveAPI {
        -resolve
        -project
        +get_current_timeline() Timeline
        +export_audio(timeline) str
        +create_timeline(name) Timeline
        +append_clips(timeline, clips)
    }
    
    class MainController {
        -AudioAnalyzer analyzer
        -ResolveAPI resolve_api
        -PluginConfig config
        +run()
        +remove_silence(timeline) Result
    }
    
    class GUI {
        -MainController controller
        -PluginConfig config
        +show()
        +on_execute()
        +update_progress()
    }
    
    AudioAnalyzer --> AudioAnalysisResult
    AudioAnalyzer --> SilentSegment
    AudioAnalyzer --> PluginConfig
    MainController --> AudioAnalyzer
    MainController --> ResolveAPI
    MainController --> PluginConfig
    GUI --> MainController
    GUI --> PluginConfig
```

---

## 10. 狀態圖

```mermaid
stateDiagram-v2
    [*] --> Idle: 啟動插件
    
    Idle --> Configuring: 開啟設定
    Configuring --> Idle: 取消
    Configuring --> Processing: 確認執行
    
    Processing --> Exporting: 開始處理
    Exporting --> Analyzing: 匯出完成
    Analyzing --> Building: 分析完成
    Building --> Completed: 建立完成
    
    Completed --> Idle: 返回
    
    Processing --> Error: 發生錯誤
    Exporting --> Error: 匯出失敗
    Analyzing --> Error: 分析失敗
    Building --> Error: 建立失敗
    
    Error --> Idle: 確認
```

---

## 11. 專案結構

```
d:\github\plugin\
├── src/
│   ├── __init__.py
│   ├── main.py              # 主程式入口
│   ├── gui.py               # GUI 介面
│   ├── config.py            # 設定管理
│   ├── audio_analyzer.py    # 音訊分析模組
│   ├── resolve_api.py       # DaVinci Resolve API 整合
│   ├── models.py            # 資料模型定義
│   └── utils.py             # 工具函式
├── tests/
│   ├── __init__.py
│   ├── test_audio_analyzer.py
│   ├── test_config.py
│   └── test_models.py
├── config/
│   └── default_config.json  # 預設設定檔
├── docs/
│   └── installation.md      # 安裝說明
├── spec.md                  # 規格文件
├── todolist.md              # 任務清單
├── CLAUDE.md                # 開發指引
├── README.md                # 專案說明
└── requirements.txt         # Python 依賴
```

---

## 12. 依賴套件

```
pydub>=0.25.1
```

> **注意**: FFmpeg 需要另外安裝並加入系統 PATH

---

## 13. 安裝與使用

### 13.1 前置需求
- DaVinci Resolve 18.5+（建議使用 Studio 版本）
- Python 3.6+
- FFmpeg

### 13.2 安裝步驟
1. 複製專案到 DaVinci Resolve Scripts 資料夾
2. 安裝 Python 依賴: `pip install -r requirements.txt`
3. 在 DaVinci Resolve 中透過 `Workspace > Scripts` 執行

### 13.3 使用方式
1. 開啟 DaVinci Resolve 並載入專案
2. 選擇要處理的時間線
3. 執行插件 (`Workspace > Scripts > Silent Remover`)
4. 調整設定參數
5. 點擊執行
6. 等待處理完成，新時間線會自動建立
