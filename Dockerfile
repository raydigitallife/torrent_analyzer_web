# 使用最新版本的 Python 官方映像檔
FROM python:latest

# 設定容器內的工作目錄
WORKDIR /app

# 預先安裝必要的 Python 套件
RUN pip install --no-cache-dir flask torrent-parser

# 將目前的程式碼複製到容器中
COPY torrent_analyzer_web.py .

# 啟動程式
CMD ["python", "torrent_analyzer_web.py"]
