import socket
import struct
import threading
from datetime import datetime

# 严格按任务书：统一日志文件名 run_log.txt
LOG_FILE = "run_log.txt"
# 多线程写文件锁，防止日志乱行、错乱
LOG_LOCK = threading.Lock()

def recv_exact(sock, size):
    """ 循环接收指定字节，解决TCP粘包/拆包 """
    buffer = b""
    while len(buffer) < size:
        data = sock.recv(size - len(buffer))
        if not data:
            return b""
        buffer += data
    return buffer

def log_event(role, msg_type, event, addr=""):
    """
    统一日志函数
    role: 角色 Server / Client
    msg_type: 报文类型(1/2/3/4)，非协议报文填0
    event: 事件描述
    addr: 客户端地址
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    if addr:
        line = f"[{timestamp}] {role} {addr} | {event} | Type={msg_type}\n"
    else:
        line = f"[{timestamp}] {role} | {event} | Type={msg_type}\n"
    # 加锁保证线程安全
    with LOG_LOCK:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)

def handle_client(conn, addr):
    print(f"[+] 新连接来自 {addr}")
    try:
        # 1. 接收 Initialization Type=1
        header = recv_exact(conn, 6)
        if not header:
            return
        type_, N = struct.unpack("!HI", header)
        log_event("Server", type_, "recv Initialization", addr)
        print(f"[{addr}] 收到初始化: 块数 N={N}")

        # 2. 回复 agree Type=2
        agree_pkt = struct.pack("!H", 2)
        conn.sendall(agree_pkt)
        log_event("Server", 2, "send agree", addr)

        # 3. 循环处理数据块
        for i in range(N):
            # 接收 reverseRequest Type=3
            req_header = recv_exact(conn, 6)
            if not req_header:
                break
            type_, length = struct.unpack("!HI", req_header)
            data = recv_exact(conn, length)
            log_event("Server", 3, f"recv reverseRequest len={length}", addr)
            print(f"[{addr}] 收到第 {i+1} 块, 长度={length}")

            # 文本反转
            reversed_data = data[::-1]

            # 发送 reverseAnswer Type=4
            ans_header = struct.pack("!HI", 4, len(reversed_data))
            conn.sendall(ans_header + reversed_data)
            log_event("Server", 4, f"send reverseAnswer len={len(reversed_data)}", addr)

    except Exception as e:
        print(f"[{addr}] 异常: {e}")
    finally:
        conn.close()
        log_event("Server", 0, "client disconnected", addr)
        print(f"[-] 连接关闭 {addr}")

def main(host="0.0.0.0", port=12345):
    # 程序启动清空日志（题目要求自动生成）
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    sock.listen(5)
    print(f"[*] 服务端监听 {host}:{port}")

    while True:
        conn, addr = sock.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        t.start()

if __name__ == "__main__":
    import sys
    host = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 12345
    main(host, port)