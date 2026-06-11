===== UDP 可靠传输实验 使用说明 =====
1. 运行环境
   Python 3.x
   依赖库：pandas
   安装命令：pip install pandas

2. 文件列表
   config.py     全局常量、自定义协议头部、日志、学号配置
   udpserver.py  UDP服务端（运行在 WSL Ubuntu）
   udpclient.py  UDP客户端（运行在 Windows）
   run_log.txt   自动生成运行日志，记录发包、收包、超时、重传

3. 运行顺序
   1) WSL Ubuntu 进入代码目录，执行：
      python3 udpserver.py 0.0.0.0 8888
   2) Windows CMD 进入代码目录，执行：
      python udpclient.py 172.18.223.206 8888

4. 实验参数
   学号后四位：2923
   学号校验字段：2923 ^ 0x5A3C = 20255
   超时时间：300ms
   单包数据长度：40 ~ 80 字节
   发送窗口上限：400 字节
   服务端丢包率：30%
   目标成功传输包数：30 个

5. 功能说明
   1. UDP基础上应用层模拟TCP连接建立，学号字段合法性校验；
   2. 服务端随机模拟丢包，客户端超时重传；
   3. 实现GBN滑动窗口、累积确认机制；
   4. 实时计算RTT，传输完成后统计丢包率、RTT最值、均值、标准差；
   5. 全程生成日志，时间戳可与Wireshark抓包对应。