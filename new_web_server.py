import json
from concurrent.futures import ThreadPoolExecutor
import socket
# import threading
import os
from datetime import datetime
from urllib.parse import parse_qs # 1.Respond to POST requests and receive data
import mimetypes # 2.Compatible with various files - css, js, jpg, png, etc...

file_cache = {}

HOST = '0.0.0.0' # Localhost or 127.0.0.1
PORT = 8000 # Arbitrary non-privileged port

def handle_client(conn, addr):
    with conn:
        print('Connected by', addr)
        # Receive enough requests (browser requests can exceed 1024 bytes)
        data = conn.recv(4096)
        if not data:
            return
        
        request = data.decode('utf-8', errors='ignore')
        print("Request:")
        print(request)
        lines = request.split('\r\n')
        
        if len(lines) > 0:
            request_line = lines[0]
            try:
                method, path, version = request_line.split()

                # ★★★★★ 最高点更新プロセス ★★★★★
                if path == '/api/score':
                    # 【GETリクエスト】最高点を問い合わせられた時の処理
                    if method == 'GET':
                        highscore = 0
                        try:
                            with open('highscore.txt', 'r') as f:
                                highscore = int(f.read())
                        except (FileNotFoundError, ValueError):
                            pass # ファイルがないか中身が数字でなければ0のまま
                        
                        response_body = json.dumps({'highscore': highscore})
                        response_headers = [
                            "HTTP/1.1 200 OK",
                            "Content-Type: application/json",
                            f"Content-Length: {len(response_body.encode('utf-8'))}"
                        ]
                        response = "\r\n".join(response_headers) + "\r\n\r\n" + response_body
                        conn.sendall(response.encode('utf-8'))

                    # 【POSTリクエスト】ゲームオーバーの点数を報告された時の処理
                    elif method == 'POST':
                        # リクエストボディからJSONデータを読み取る
                        content_length = 0
                        for line in lines:
                            if line.startswith('Content-Length:'):
                                content_length = int(line.split(':')[1].strip())
                                break
                        post_data_raw = request.split('\r\n\r\n', 1)[1]
                        data = json.loads(post_data_raw)
                        score = data.get('score', 0)

                        # 1. 全スコアをscores.txtに追記
                        with open('scores.txt', 'a', encoding='utf-8') as f:
                            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            f.write(f"[{timestamp}] Score: {score}\n")
                        
                        # 2. 最高点かチェックし、必要ならhighscore.txtを更新
                        current_highscore = 0
                        try:
                            with open('highscore.txt', 'r') as f:
                                current_highscore = int(f.read())
                        except (FileNotFoundError, ValueError):
                            pass
                        
                        if score > current_highscore:
                            with open('highscore.txt', 'w') as f:
                                f.write(str(score))

                        # 簡単な成功レスポンスを返す
                        response_body = json.dumps({'status': 'success'})
                        response_headers = [ "HTTP/1.1 200 OK", "Content-Type: application/json" ]
                        response = "\r\n".join(response_headers) + "\r\n\r\n" + response_body
                        conn.sendall(response.encode('utf-8'))
                    return # API処理が終わったら、以降のファイル配信処理はしない

                # --- Rooting Process ---
                # 1.Process POST requests
                                # --- Rooting Process ---
                if method == 'POST' and path == '/submit':
                    # Get Content-Length from the header
                    content_length = 0
                    for line in lines:
                        if line.startswith('Content-Length:'):
                            content_length = int(line.split(':')[1].strip())
                            break
                    
                    # Read and parse the body part
                    post_data_raw = request.split('\r\n\r\n', 1)[1]
                    post_data = parse_qs(post_data_raw)
                    
                    # Get username and message
                    username = post_data.get('username', [''])[0]
                    message = post_data.get('message', [''])[0]
                    timestamp = datetime.now()

                    # --- Save to TXT file in 'data' directory ---
                    try:
                        DATA_DIR = 'data'   # Define the destination directory
                        os.makedirs(DATA_DIR, exist_ok=True) # Create directory if it doesn't exist
                        txt_file_path = os.path.join(DATA_DIR, 'submissions.txt')   # Assembling the correct file path with os.path.join
                        
                        # Open a file using the constructed path
                        with open(txt_file_path, 'a', encoding='utf-8') as f:
                            f.write(f"[{timestamp.strftime('%Y-%m-%d %H:%M:%S')}] User: {username}, Message: {message}\n")
                        print(f"Submission saved to {txt_file_path}")
                    except Exception as e:
                        print(f"Error saving to TXT file: {e}")

                    # --- Save to JSON file in 'data_json' directory ---
                    try:
                        JSON_DIR = 'data_json'  
                        os.makedirs(JSON_DIR, exist_ok=True) # Create directory if it doesn't exist
                        
                        # Create a dictionary to save as JSON
                        submission_data = {
                            'timestamp': timestamp.isoformat(),
                            'username': username,
                            'message': message,
                            'source_ip': addr[0]
                        }
                        
                        # Create a unique filename from the timestamp
                        json_filename = f"{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"
                        json_file_path = os.path.join(JSON_DIR, json_filename)
                        
                        with open(json_file_path, 'w', encoding='utf-8') as f:
                            json.dump(submission_data, f, ensure_ascii=False, indent=4)
                        print(f"Submission saved to {json_file_path}")
                    except Exception as e:
                        print(f"Error saving to JSON file: {e}")

                    # Send a thank you message to the user (with charset fix)
                    response_body = f"""<!DOCTYPE html>
                        <html lang="ja">
                        <head>
                            <meta charset="UTF-8">
                            <title>Thank You</title>
                        </head>
                        <body>
                            <h1>Thanks for posting, {username}!!</h1>
                            <p>message: {message}</p>
                        </body>
                        </html>"""
                    # シンプルなHTMLの場合 → response_body = f"<html><body><h1>Thanks for posting, {username}!!</h1><p>message: {message}</p></body></html>"
                    
                    response_headers = [
                        "HTTP/1.1 200 OK",
                        "Content-Type: text/html; charset=utf-8",   # Add "charset=utf-8" 
                        f"Content-Length: {len(response_body.encode('utf-8'))}" # Also specified in encode()
                    ]
                    response = "\r\n".join(response_headers) + "\r\n\r\n" + response_body
                    conn.sendall(response.encode('utf-8'))

                # 2.Process GET requests (file delivery)
                elif method == 'GET':
                    if path == '/time':
                        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        response_body = f"<html><body><h1>Current Time: {now}</h1></body></html>"
                        response = f"HTTP/1.1 200 OK\r\n" \
                            f"Content-Type: text/html\r\n" \
                            f"Content-Length: {len(response_body.encode())}\r\n" \
                            f"\r\n" \
                            f"{response_body}"
                        conn.sendall(response.encode())
                    else:
                        if path == '/':
                            file_path = './index.html'
                        else:
                            file_path = '.' + path # Example: /static/style.css -> ./static/style.css

                        if os.path.exists(file_path):
                            # 1. まずキャッシュを確認
                            if file_path in file_cache:
                                response_body = file_cache[file_path]
                                print(f"Cache HIT for {file_path}")
                            else:
                                with open(file_path, 'rb') as f:
                                    response_body = f.read()
                                file_cache[file_path] = response_body
                                print(f"Cache MISS for {file_path}")
                            
                            # Determine MIME type
                            content_type, _ = mimetypes.guess_type(file_path)
                            if content_type is None:
                                content_type = 'application/octet-stream'
                            
                            response_headers = [
                                "HTTP/1.1 200 OK",
                                f"Content-Type: {content_type}", # Set the correct Content-Type
                                f"Content-Length: {len(response_body)}"
                            ]
                            response = "\r\n".join(response_headers).encode() + b"\r\n\r\n" + response_body
                            conn.sendall(response)
                        else:
                            # 404 Not Found
                            response_body = b"<h1>404 Not Found</h1>"
                            response_headers = [
                                "HTTP/1.1 404 Not Found",
                                "Content-Type: text/html",
                                f"Content-Length: {len(response_body)}"
                            ]
                            response = "\r\n".join(response_headers).encode() + b"\r\n\r\n" + response_body
                            conn.sendall(response)

            except ValueError:
                # 400 Bad Request
                response_body = "<h1>400 Bad Request</h1>"
                response = f"HTTP/1.1 400 Bad Request\r\n" \
                        f"Content-Length: {len(response_body.encode())}\r\n" \
                        f"Content-Type: text/html\r\n" \
                        f"\r\n" \
                        f"{response_body}"
                conn.sendall(response.encode())

# with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
#     # ポートが塞がっている場合、REUSE可能なら使用する
#     s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
#     s.bind((HOST, PORT))
#     s.listen()
#     print(f"Server started at {HOST}:{PORT}")
#     while True:
#         conn, addr = s.accept()
#         threading.Thread(target=handle_client, args=(conn, addr)).start()

if __name__ == '__main__':
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        print(f"Server started at {HOST}:{PORT}")
        
        # 最大10個のスレッドを持つスレッドプールを作成
        with ThreadPoolExecutor(max_workers=10) as executor:
            while True:
                conn, addr = s.accept()
                # 新しいリクエストをスレッドプールに投入
                executor.submit(handle_client, conn, addr)
