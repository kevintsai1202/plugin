# Silent Remover - DaVinci Resolve 無聲片段移除插件

🔇 自動偵測並移除 DaVinci Resolve 時間線上的無聲片段，提升影片剪輯效率。

## ✨ 功能特色

- **自動靜音偵測**: 使用可調整的閾值偵測靜音區段
- **智慧切割**: 保留邊緣緩衝區，確保過渡自然
- **圖形化介面**: 簡潔易用的 GUI，快速調整設定
- **獨立分析模式**: 可脫離 DaVinci Resolve 獨立分析音訊檔案
- **非破壞性編輯**: 建立新時間線保留原始素材

## 📋 系統需求

- **DaVinci Resolve**: 18.5+ (建議使用 Studio 版本)
- **Python**: 3.6+
- **FFmpeg**: 需安裝並加入系統 PATH

## 🚀 安裝

### 1. 安裝 Python 依賴

```powershell
cd d:\github\plugin
python -m pip install -r requirements.txt
```

### 2. 安裝 FFmpeg

**Windows:**
```powershell
# 使用 winget
winget install FFmpeg

# 或使用 Chocolatey
choco install ffmpeg
```

### 3. 複製到 DaVinci Resolve Scripts 資料夾 (選用)

```powershell
# Windows 路徑
Copy-Item -Path "d:\github\plugin\src\*" -Destination "$env:APPDATA\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility" -Recurse
```

## 📖 使用方式

### 方式一: 直接執行 (建議)

```powershell
cd d:\github\plugin\src
python main.py
```

### 方式二: 從 DaVinci Resolve 執行

1. 開啟 DaVinci Resolve
2. 選擇 `Workspace > Scripts > Silent Remover`

### 方式三: 獨立分析模式

僅分析音訊檔案，不與 DaVinci Resolve 互動：

```powershell
python main.py --audio "path/to/audio.wav"
```

### 命令列參數

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `--audio` | 指定音訊檔案路徑 (獨立模式) | - |
| `--threshold` | 靜音閾值 (dBFS) | -40 |
| `--min-silence` | 最短靜音長度 (毫秒) | 500 |
| `--no-gui` | 不啟動 GUI | - |

## ⚙️ 設定說明

| 設定項目 | 說明 | 建議值 |
|----------|------|--------|
| **靜音閾值** | 低於此音量 (dBFS) 視為靜音，值越小越嚴格 | -40 (安靜環境) 至 -30 (有背景噪音) |
| **最短靜音** | 靜音區段至少要多長才會被移除 | 500ms (一般) 至 1000ms (保守) |
| **保留邊緣** | 在切點前後保留的緩衝區，避免突兀切斷 | 100ms |

## 📁 專案結構

```
d:\github\plugin\
├── src/
│   ├── main.py              # 主程式入口
│   ├── gui.py               # GUI 介面
│   ├── config.py            # 設定管理
│   ├── audio_analyzer.py    # 音訊分析模組
│   ├── resolve_api.py       # DaVinci Resolve API 整合
│   ├── models.py            # 資料模型
│   └── utils.py             # 工具函式
├── tests/                   # 單元測試
├── config/
│   └── default_config.json  # 預設設定檔
├── spec.md                  # 規格文件
├── todolist.md              # 任務清單
└── requirements.txt         # Python 依賴
```

## 🧪 執行測試

```powershell
cd d:\github\plugin
python -m pytest tests/ -v
```

## ⚠️ 已知限制

1. **API 限制**: DaVinci Resolve API 無法直接刪除時間線片段，因此採用建立新時間線的方式
2. **音訊匯出**: 部分版本可能需要手動匯出音訊軌道
3. **Studio 功能**: 某些功能可能需要 DaVinci Resolve Studio 版本

## 📝 License

MIT License

## 🤝 貢獻

歡迎提交 Issue 和 Pull Request！
