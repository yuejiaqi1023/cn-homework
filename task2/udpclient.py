import socket
import sys
import time
import random
from config import *
WIN_PKT_MIN = 5
WIN_PKT_MAX = 10

def main():
    if len(sys.argv) != 3:
        print("用法: python udpclient.py <服务端IP> <端口>")
        print("示例: python udpclient.py 172.18.223.206 8888")
        return

    server_ip = sys.argv[1]
    server_port = int(sys.argv[2])
    server_addr = (server_ip, server_port)

    # 清空日志
    with open(LOG_NAME, "w", encoding="utf-8") as f:
        f.write("")

    # 创建UDP套接字 + 设置超时
    client_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_sock.settimeout(TIMEOUT)
    write_log("客户端启动，准备发起连接")

    # ===================== 第一步：应用层模拟TCP连接建立 =====================
    conn_pkt = struct.pack(HEADER_FORMAT, STU_FIELD, 0, FLAG_CONN_REQ, 0, 0, b"")#连接请求报文
    client_sock.sendto(conn_pkt, server_addr)
    write_log("发送连接请求报文")

    try:
        resp, _ = client_sock.recvfrom(4096)
        _, _, flag, _, _, _ = struct.unpack(HEADER_FORMAT, resp[:HEADER_LEN])
        if flag == FLAG_ACK:
            print("[连接成功] 应用层连接建立完成")
            write_log("收到连接ACK，连接建立完成")
    except socket.timeout:
        print("[失败] 连接请求超时，程序退出")
        write_log("连接请求超时")
        client_sock.close()
        return

    # ===================== 第二步：GBN滑动窗口 + 循环发送数据 =====================
    send_seq = 1
    total_send = 0          # 实际发送总包数（含重传）
    succ_recv = 0           # 服务端成功接收包数
    rtt_list = []           # 存储所有有效RTT
    win_used_byte = 0       # 当前窗口已占用字节
    total_data_byte = 0     # 累计发送总字节
    win_pkt_count = 0       # 窗口内未确认包数量
    packet_byte_map = {}    # 缓存每个包的字节区间，解决重传错乱

    while succ_recv < TOTAL_TARGET_PACK:
        # 窗口包数上限判断：超过10个则等待
        while win_pkt_count >= WIN_PKT_MAX:
            time.sleep(0.01)

        # 随机生成单包数据长度 40~80
        data_len = random.randint(DATA_MIN_LEN, DATA_MAX_LEN)
        # 窗口字节上限判断
        if win_used_byte + data_len > WINDOW_MAX_BYTE:
            time.sleep(0.01)
            continue

        # 生成测试数据
        payload = b"A" * data_len
        # 封装完整报文，数据报文
        header = struct.pack(HEADER_FORMAT, STU_FIELD, send_seq, FLAG_DATA, data_len, 0, b"")
        send_pkt = header + payload

        # 处理字节区间：首次发送计算，重传读取缓存
        if send_seq not in packet_byte_map:
            byte_start = total_data_byte + 1
            byte_end = total_data_byte + data_len
            packet_byte_map[send_seq] = (byte_start, byte_end)
            total_data_byte += data_len
        else:
            byte_start, byte_end = packet_byte_map[send_seq]

        # 发送数据包
        send_time = time.time()
        client_sock.sendto(send_pkt, server_addr)
        total_send += 1
        win_used_byte += data_len
        win_pkt_count += 1

        print(f"第 {send_seq} 个(第{byte_start}~{byte_end}字节) client端已经发送")
        write_log("发送数据报文", send_seq)

        # 等待ACK响应
        try:
            ack_data, _ = client_sock.recvfrom(4096)#接受缓存区的最大容量
            recv_time = time.time()
            # 计算RTT(ms)
            rtt = (recv_time - send_time) * 1000
            rtt_list.append(rtt)

            _, ack_seq, flag, _, _, _ = struct.unpack(HEADER_FORMAT, ack_data[:HEADER_LEN])
            if flag == FLAG_ACK:
                succ_recv = ack_seq - 1
                print(f"第 {send_seq} 个({byte_start}~{byte_end}字节) server端已经收到, RTT={rtt:.2f} ms")
                write_log("收到ACK响应", send_seq, rtt)
                # 释放窗口空间
                win_used_byte -= data_len
                win_pkt_count = win_pkt_count - (ack_seq - send_seq)
                send_seq = ack_seq

        except socket.timeout:
            # 超时重传
            print(f"重传第 {send_seq} 个({byte_start}~{byte_end}字节) 数据包")
            write_log("超时，执行重传", send_seq)
            continue

    # ===================== 第三步：发送传输结束报文 =====================
    #结束报文
    fin_pkt = struct.pack(HEADER_FORMAT, STU_FIELD, send_seq, FLAG_FIN, 0, 0, b"")
    client_sock.sendto(fin_pkt, server_addr)
    write_log("发送传输结束报文")
    # 结束ACK增加超时保护
    try:
        client_sock.recvfrom(4096)
        write_log("收到结束ACK")
    except socket.timeout:
        write_log("结束报文ACK超时")

    # ===================== 第四步：统计汇总（pandas计算指标）=====================
    print("\n========== 传输汇总信息 ==========")
    # 丢包率 = (实际发送数 - 成功接收数) / 实际发送数 * 100%
    loss_rate = (total_send - succ_recv) / total_send * 100
    print(f"丢包率: {loss_rate:.2f} %")

    # RTT统计：最大、最小、平均、标准差
    df = pd.DataFrame(rtt_list, columns=["RTT(ms)"])
    max_rtt = df["RTT(ms)"].max()
    min_rtt = df["RTT(ms)"].min()
    avg_rtt = df["RTT(ms)"].mean()
    std_rtt = df["RTT(ms)"].std()

    print(f"最大RTT: {max_rtt:.2f} ms")
    print(f"最小RTT: {min_rtt:.2f} ms")
    print(f"平均RTT: {avg_rtt:.2f} ms")
    print(f"RTT标准差: {std_rtt:.2f} ms")

    client_sock.close()

if __name__ == "__main__":
    main()