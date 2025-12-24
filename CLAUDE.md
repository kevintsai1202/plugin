# CLAUDE.md - Silent Remover 開發指引

## 專案概述

DaVinci Resolve 無聲片段移除插件，使用 Python 開發。

## 技術棧

- **語言**: Python 3.6+
- **音訊處理**: pydub + FFmpeg
- **GUI**: tkinter
- **測試**: pytest
- **DaVinci API**: DaVinciResolveScript

## 開發環境設定

```powershell
# 安裝依賴
python -m pip install -r requirements.txt

# 執行測試
python -m pytest tests/ -v

# 啟動應用
python src/main.py
```

## 程式碼規範

1. 所有函式需有中文文檔字串 (docstring)
2. 重要變數需有註解說明
3. 遵循 PEP 8 風格指南
4. 所有模組需有對應的單元測試

## 模組架構

| 模組 | 職責 |
|------|------|
| `main.py` | 主程式入口，整合各模組 |
| `gui.py` | 圖形化使用者介面 |
| `config.py` | 設定檔載入與儲存 |
| `audio_analyzer.py` | 使用 pydub 分析音訊 |
| `resolve_api.py` | DaVinci Resolve API 介接 |
| `models.py` | 資料模型定義 |
| `utils.py` | 共用工具函式 |

## 核心流程

1. 連接 DaVinci Resolve
2. 取得當前時間線
3. 匯出音訊軌道
4. 使用 pydub 偵測靜音區段
5. 計算非靜音區段
6. 建立新時間線並加入非靜音片段

## 測試

- 測試檔案位於 `tests/` 目錄
- 使用 mock 避免實際依賴 DaVinci Resolve
- 覆蓋率目標: 80%+

## 相關文件

- [規格文件](spec.md)
- [任務清單](todolist.md)
- [README](README.md)
