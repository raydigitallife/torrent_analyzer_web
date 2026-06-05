import os
import sys
import subprocess
import tempfile
import csv
import io
from pathlib import Path

# 為了讓 Flask session 正常運作，需要設定一個 SECRET_KEY
import secrets

# 自動強制安裝/更新必要套件 (加入 flask)
subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "--force-reinstall", "torrent-parser", "flask"])

# 導入必要的 Flask 模組與解析工具
import torrent_parser as tp
from flask import Flask, request, render_template_string, make_response, session, redirect, url_for

# HTML 介面設計 (內嵌 HTML 以簡化部署)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <title>Torrent 檔案解析器</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background-color: #f4f7f6; padding-top: 50px; }
        .main-container { max-width: 900px; background: white; padding: 40px; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
        .torrent-item { border-left: 5px solid #007bff; background: #f8f9fa; margin-bottom: 20px; padding: 15px; border-radius: 0 5px 5px 0; }
        .file-list { font-size: 0.9em; margin-top: 10px; }
    </style>
</head>
<body>
    <div class="container main-container">
        <h2 class="text-center mb-4">🌀 Torrent 檔案內容解析器</h2>
        
        <form method="post" enctype="multipart/form-data" class="mb-5">
            <div class="mb-3">
                <label class="form-label">請選擇要上傳的 .torrent 檔案 (可多選)：</label>
                <input type="file" name="files" class="form-control" multiple accept=".torrent">
            </div>
            
            <div class="mb-4">
                <label class="form-label d-block">選擇執行方式：</label>
                <div class="form-check form-check-inline">
                    <input class="form-check-input" type="radio" name="action" id="act_screen" value="screen" checked>
                    <label class="form-check-label" for="act_screen">🔍 印出內容在螢幕上</label>
                </div>
                <div class="form-check form-check-inline">
                    <input class="form-check-input" type="radio" name="action" id="act_csv" value="csv">
                    <label class="form-check-label" for="act_csv">📥 匯出清單 .csv 下載</label>
                </div>
            </div>

            <div class="d-grid">
                <button type="submit" class="btn btn-primary btn-lg">開始執行</button>
            </div>
        </form>

        {% if results %}
            <h4 class="mb-3">📊 解析結果：</h4>
            {% for item in results %}
                <div class="torrent-item">
                    <h5 class="text-primary">📦 {{ item.name }} (總大小: {{ item.total_size }})</h5>
                    <div class="file-list">
                        <table class="table table-sm table-hover">
                            <thead class="table-light"><tr><th>大小</th><th>內部檔案路徑</th></tr></thead>
                            <tbody>
                                {% for f in item.files %}
                                <tr><td nowrap>{{ f.size }}</td><td>{{ f.path }}</td></tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            {% endfor %}
        {% endif %}

        {% if error %}
            <div class="alert alert-danger">{{ error }}</div>
        {% endif %}
    </div>
</body>
</html>
"""

app = Flask(__name__)
app.secret_key = secrets.token_hex(16) # 設定一個隨機的 SECRET_KEY

# 臨時檔案儲存目錄
UPLOAD_FOLDER = tempfile.mkdtemp()

def cleanup_temp_files(file_paths):
    """清除臨時檔案"""
    for f_path in file_paths:
        try:
            os.unlink(f_path)
        except OSError:
            pass # 忽略檔案不存在的錯誤

def bytes_to_readable(size_bytes):
    """將 Byte 轉換為易讀的 GB/TB 格式"""
    if size_bytes == 0:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"

def parse_torrent_logic(file_path):
    """解析種子檔案並返回結構化資料"""
    try:
        data = tp.parse_torrent_file(str(file_path))
        info = data.get('info', {})
        if not info: return None

        torrent_name = info.get('name', 'Unknown')
        file_data = []
        total_size_str = "0 B"

        if 'files' in info:
            total_size = sum(f.get('length', 0) for f in info['files'])
            total_size_str = bytes_to_readable(total_size)
            for file_info in info['files']:
                path_list = file_info.get('path', [])
                internal_path = "/".join(path_list) if isinstance(path_list, list) else str(path_list)
                file_data.append({'size': bytes_to_readable(file_info.get('length', 0)), 'path': internal_path})
        elif 'length' in info:
            total_size_str = bytes_to_readable(info['length'])
            file_data.append({'size': total_size_str, 'path': torrent_name})
        return {'name': torrent_name, 'total_size': total_size_str, 'files': file_data}
    except Exception:
        return None

@app.route('/', methods=['GET', 'POST'])
def index():
    results = []
    error_msg = None
    
    if request.method == 'POST':
        action = request.form.get('action', 'screen')
        
        current_uploaded_files = request.files.getlist('files')
        
        # 檢查是否有新檔案上傳
        if current_uploaded_files and current_uploaded_files[0].filename:
            # 如果有新檔案上傳，先清除舊的臨時檔案
            if 'temp_file_paths' in session:
                cleanup_temp_files(session['temp_file_paths'])
                session.pop('temp_file_paths', None)
            
            temp_file_paths = []
            for file in current_uploaded_files:
                if file.filename.endswith('.torrent'):
                    # 將上傳的檔案儲存到臨時目錄
                    temp_path = os.path.join(UPLOAD_FOLDER, file.filename)
                    file.save(temp_path)
                    temp_file_paths.append(temp_path)
            session['temp_file_paths'] = temp_file_paths
        elif 'temp_file_paths' in session:
            # 如果沒有新檔案上傳，但 session 中有舊的臨時檔案，則使用這些檔案
            temp_file_paths = session['temp_file_paths']
        else:
            # 既沒有新檔案上傳，session 中也沒有舊檔案，則顯示錯誤
            error_msg = "請先選擇要上傳的 .torrent 檔案。"
            return render_template_string(HTML_TEMPLATE, error=error_msg)

        if not temp_file_paths:
            error_msg = "沒有有效的 .torrent 檔案可供處理。"
            return render_template_string(HTML_TEMPLATE, error=error_msg)
        
        # 如果是匯出 CSV 模式
        if action == 'csv':
            si = io.StringIO()
            si.write('\ufeff') # 加入 BOM 確保 Excel 讀取正常
            writer = csv.writer(si)
            writer.writerow(['內部檔案路徑', '檔案大小']) # 調整欄位順序
            
            for tmp_path in temp_file_paths:
                parsed_info = parse_torrent_logic(tmp_path)
                if parsed_info:
                    for f in parsed_info['files']:
                        writer.writerow([f['path'], f['size']]) # 調整寫入順序
            
            output = make_response(si.getvalue())
            output.headers["Content-Disposition"] = "attachment; filename=torrents_list.csv"
            output.headers["Content-type"] = "text/csv; charset=utf-8-sig"
            return output

        # 如果是螢幕顯示模式
        for tmp_path in temp_file_paths:
            parsed_info = parse_torrent_logic(tmp_path)
            if parsed_info:
                results.append(parsed_info)
    
    return render_template_string(HTML_TEMPLATE, results=results, error=error_msg)

if __name__ == "__main__":
    print("="*50)
    print("網頁伺服器啟動成功！")
    port = int(os.environ.get('PORT', 5000))
    print(f"請使用瀏覽器打開： http://127.0.0.1:{port}")
    print("="*50)
    # 啟動 Flask，監聽指定端口
    app.run(host='0.0.0.0', port=port, debug=True)