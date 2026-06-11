import socket
import sys
import random
from config import *

def main():
    if len(sys.argv) != 3:
        print("用法: python3 udpserver.py <监听IP> <端口>")
        print("示例: python3 udpserver.py 0.0.0.0 8888")#监听本机所有可用的网络接口
        return

    listen_ip = sys.argv[1]
    listen_port = int(sys.argv[2])

    # 清空日志文件
    with open(LOG_NAME, "w", encoding="utf-8") as f:
        f.write("")

    # 创建UDP套接字
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)#造一个udp通信工具
    udp_sock.bind((listen_ip, listen_port))#把改工具绑定到服务器端口
    print(f"[UDP服务端] 已启动，监听 {listen_ip}:{listen_port}")
    write_log("UDP服务端启动完成")

    exp_seq = 1          # GBN：期望接收的下一个数据包序号
    recv_success = 0     # 累计成功接收包数

    while True:
        try:#raw_pkt是从 recvfrom 收到的完整 UDP 包
            raw_pkt, addr = udp_sock.recvfrom(4096)#最大接受缓存区 4KB
            if len(raw_pkt) < HEADER_LEN:
                continue

            # 解包6个字段 HEADER_FORMAT = "!HHBHH5s" 相当于一个格式说明书
            #struct 模块就是 Python 里的「二进制打包 / 解包工具」。这里解包
            stu_id, pkt_seq, flag, data_len, _, reserve = struct.unpack(HEADER_FORMAT, raw_pkt[:HEADER_LEN])

            # 1. 校验学号字段
            check_num = stu_id ^ XOR_VAL
            if not (0 <= check_num <= 9999):
                print(f"[警告] {addr} 学号校验失败，拒绝连接")
                write_log("收到非法报文，学号校验失败")
                continue

            # 2. 处理应用层连接请求
            if flag == FLAG_CONN_REQ:
                print(f"[连接] 收到客户端 {addr} 连接请求，校验通过")
                write_log("收到连接请求，学号校验合法")
                # 回复连接ACK
                ack_pkt = struct.pack(HEADER_FORMAT, stu_id, 0, FLAG_ACK, 0, 0, b"")
                udp_sock.sendto(ack_pkt, addr)
                write_log("发送连接确认ACK")
                continue

            # 3. 处理传输结束报文
            if flag == FLAG_FIN:
                print(f"[结束] 传输完成，共成功接收 {recv_success} 个数据包")
                write_log("收到传输结束报文")
                fin_ack = struct.pack(HEADER_FORMAT, stu_id, 0, FLAG_ACK, 0, 0, b"")
                udp_sock.sendto(fin_ack, addr)
                break

            # 4. 处理数据报文 + 模拟丢包
            if flag == FLAG_DATA:
                # 随机丢包
                if random.random() < LOSS_RATE:
                    print(f"[丢包] 主动丢弃第 {pkt_seq} 号数据包")
                    write_log("模拟丢包，丢弃数据包", pkt_seq)
                    continue

                # GBN协议：只接收期望序号，乱序包直接丢弃
                if pkt_seq == exp_seq:
                    recv_success += 1
                    print(f"[接收] 成功收到第 {pkt_seq} 号包，累计接收：{recv_success}")
                    write_log("成功接收数据报文", pkt_seq)
                    exp_seq += 1
                    # 累积确认：ACK携带下一个期望序号
                    ack_pkt = struct.pack(HEADER_FORMAT, stu_id, exp_seq, FLAG_ACK, 0, 0, b"")
                    udp_sock.sendto(ack_pkt, addr)
                    write_log(f"发送累积ACK，确认至 {exp_seq - 1}", pkt_seq)
                else:
                    print(f"[乱序] 丢弃序号 {pkt_seq}，当前期望 {exp_seq}")
                    write_log("丢弃乱序数据包", pkt_seq)

        except Exception as e:
            print(f"[异常] 服务端错误: {e}")

    udp_sock.close()
    print("[UDP服务端] 已退出")

if __name__ == "__main__":
    main()