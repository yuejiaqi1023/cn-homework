运行环境：Python 3.6+
依赖：无额外第三方库，使用标准库 socket/struct/threading/random

服务端运行：
python reversetcpserver.py [host] [port]
默认监听 0.0.0.0:12345

客户端运行：
python reversetcpclient.py <serverIP> <serverPort> <inputFile> <Lmin> <Lmax> <chunk_seed>
示例：
python reversetcpclient.py 192.168.1.100 12345 test.txt 50 100 42

说明：
- 客户端每次发送的块长度在 [Lmin, Lmax] 之间随机，最后一块除外
- chunk_seed 用于控制随机分块的序列，保证可复现
- 运行日志记录在 run_log.txt，包含时间戳和报文类型
- 最终反转文件保存为 <inputFile>.reversed