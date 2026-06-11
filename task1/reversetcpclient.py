import socket
import struct
import random
from datetime import datetime
import sys
import os

# 严格按任务书：统一日志文件 run_log.txt
LOG_FILE = "run_log.txt"

def recv_exact(sock, size):
    """ 循环接收指定字节，解决TCP粘包 """
    buffer = b""
    while len(buffer) < size:
        data = sock.recv(size - len(buffer))
        if not data:
            return b""
        buffer += data
    return buffer

def log_event(role, msg_type, event):
    """ 客户端日志函数，和服务端共用一套格式 """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    line = f"[{timestamp}] {role} | {event} | Type={msg_type}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line)

def main():
    if len(sys.argv) != 7:
        print("用法: python reversetcpclient.py <serverIP> <serverPort> <inputFile> <Lmin> <Lmax> <chunk_seed>")
        sys.exit(1)

    try:
        serverIP = sys.argv[1]
        serverPort = int(sys.argv[2])
        inputFile = sys.argv[3]
        Lmin = int(sys.argv[4])
        Lmax = int(sys.argv[5])
        chunk_seed = int(sys.argv[6])
    except ValueError:
        print("参数错误：端口、Lmin、Lmax、种子必须为数字")
        sys.exit(1)

    if not os.path.exists(inputFile):
        print(f"错误：文件 {inputFile} 不存在")
        sys.exit(1)
    if Lmin <= 0 or Lmax < Lmin:
        print("错误：Lmin>0 且 Lmax >= Lmin")
        sys.exit(1)

    # 读取文件
    with open(inputFile, "rb") as f:
        data = f.read()
    total_len = len(data)
    print(f"[*] 文件总长度: {total_len} 字节")

    # 分块逻辑（完全保留原题要求）
    random.seed(chunk_seed)
    chunks = []
    pos = 0
    while pos < total_len:
        remain = total_len - pos
        if remain <= Lmax:
            chunks.append(data[pos:])
            break
        length = random.randint(Lmin, Lmax)
        chunks.append(data[pos:pos+length])
        pos += length

    N = len(chunks)
    print(f"[*] 分块数 N={N}")

    # 连接服务端
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((serverIP, serverPort))
    except Exception:
        print("连接服务端失败")
        sys.exit(1)

    # ===== 报文交互（严格按4种协议报文）=====
    # 1. 发送 Initialization Type=1
    init_pkt = struct.pack("!HI", 1, N)
    sock.sendall(init_pkt)
    log_event("Client", 1, "send Initialization")

    # 2. 接收 agree Type=2
    agree_header = recv_exact(sock, 2)
    if not agree_header:
        sock.close()
        return
    type_, = struct.unpack("!H", agree_header)
    log_event("Client", 2, "recv agree")
    if type_ != 2:
        print("服务端应答异常")
        sock.close()
        return

    # 3. 循环收发数据块
    reversed_all = b""
    for i, chunk in enumerate(chunks, 1):
        # 发送 reverseRequest Type=3
        req_header = struct.pack("!HI", 3, len(chunk))
        sock.sendall(req_header + chunk)
        log_event("Client", 3, f"send reverseRequest len={len(chunk)}")

        # 接收 reverseAnswer Type=4
        ans_header = recv_exact(sock, 6)
        if not ans_header:
            break
        type_, ans_len = struct.unpack("!HI", ans_header)
        reversed_chunk = recv_exact(sock, ans_len)
        log_event("Client", 4, f"recv reverseAnswer len={ans_len}")

        text = reversed_chunk.decode("ascii", errors="replace")
        print(f"{i}: {text}")
        reversed_all += reversed_chunk

    # 输出最终反转文件
    outFile = inputFile + ".reversed"
    with open(outFile, "wb") as f:
        f.write(reversed_all)
    print(f"[+] 反转结果已保存到: {outFile}")

    sock.close()

if __name__ == "__main__":
    main()