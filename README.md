# Torrent Analyzer Web

這是一個基於 Python Flask 開發的 Web 應用程式，旨在提供一個直觀的介面來解析並顯示 `.torrent` 種子檔案的內部結構。使用者可以透過此工具快速查看種子內包含的檔案列表、目錄結構以及各檔案的大小。

## 🚀 檔案功能簡介

| 檔案名稱 | 說明 |
| :--- | :--- |
| `torrent_analyzer_web.py` | 核心程式邏輯，負責處理 Web 請求、解析種子檔案格式並計算易讀的文件大小。 |
| `Dockerfile` | 定義 Docker 映像檔的建置步驟，包含 Python 環境配置與依賴套件安裝。 |
| `docker-compose.yml` | **開發環境配置**：使用本地 `Dockerfile` 進行即時建置（Build），適合開發偵錯。 |
| `docker-compose.prod.yml` | **生產環境配置**：直接拉取 Docker Hub 上的預建映像檔（`raydigitallife/torrent_analyzer_web`），部署更快速。 |

## 🛠️ 快速啟動

### 1. 使用預建映像檔部署（推薦）
如果你想直接運行程式，可以使用生產環境配置：

```bash
docker-compose -f docker-compose.prod.yml up -d
```

### 2. 從原始碼建置
如果你修改了程式碼並想測試新功能：

```bash
docker-compose up --build -d
```

啟動後，請開啟瀏覽器造訪 `http://localhost:8080`。

## 🔒 安全性聲明
*   本專案配置中不包含任何敏感資訊（如資料庫密碼或 API 金鑰）。
*   容器內的 `/tmp` 使用 `tmpfs` 掛載，確保上傳的暫存種子檔案在容器重啟後會自動清除。

## 📝 技術細節
*   **Backend**: Python 3.12, Flask
*   **Parsing**: `torrent-parser`
*   **Frontend**: 簡單的 HTML/CSS 表格顯示

---
*Developed by Ray Digital Life*