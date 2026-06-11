import struct
import random
from datetime import datetime
import pandas as pd

# 学号后四位 2923
STU_LAST4 = 2923
XOR_VAL = 0x5A3C
STU_FIELD = STU_LAST4 ^ XOR_VAL  # 0x731F，固定不变

# 报文头部格式
HEADER_FORMAT = "!HHBHH5s"
HEADER_LEN = struct.calcsize(HEADER_FORMAT)

# 标志位定义
FLAG_CONN_REQ = 0x01
FLAG_DATA     = 0x02
FLAG_ACK      = 0x04
FLAG_FIN      = 0x08

# 全局参数（丢包率先调低方便测试）
TIMEOUT = 0.5
DATA_MIN_LEN = 40
DATA_MAX_LEN = 80
WINDOW_MAX_BYTE = 400
LOSS_RATE = 0.1
TOTAL_TARGET_PACK = 30
LOG_NAME = "run_log.txt"

# 日志函数
def write_log(event, seq=0, rtt=0.0):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    if rtt > 0:
        log_str = f"[{timestamp}] {event} | 包序号:{seq} | RTT:{rtt:.3f} ms\n"
    else:
        log_str = f"[{timestamp}] {event} | 包序号:{seq}\n"
    with open(LOG_NAME, "a", encoding="utf-8") as f:
        f.write(log_str)