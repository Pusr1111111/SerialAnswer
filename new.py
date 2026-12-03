import serial
#导入pyserial库，使用串口操作相关功能
import time 
#时间库,延时等待time.sleep，见后
import struct
#struct库，用于把人类数字，即角度转换成机器理解的十六进制

def _crc(data_bytes):
#定义函数 data-bytes是传入的字节数据
        crc = 0xFFFF
        for byte in data_bytes:
#一个一个字节遍历
                crc = crc^(byte << 8)
#左移，再与余数亦或
                for _ in range(8):
#因为一字节八比特，所以内部循环八次。_在python中指变量用不到，占位置。
#range（8）指生成01234567这八个数，相当于重复执行八次
                        if crc & 0x8000:
#判断最高位是不是1，0x8000表示1000000000000000,&按位于。
#如果最高位是1,则结果非零，判断为真。
                                crc = (crc << 1)^0x1021
                        else:
                                crc = crc << 1
                        crc &= 0xFFFF
#按位于强制截断在16位之内，高位被清零了
        return crc


def a(type,seq,length=b''):
#length是具体数据，也就是请求载荷
        header = bytes([0xA5,0x5A,0x03,type,seq,len(length)])
#拼装数据头，bytes（）可以转换为字节流，‘’是字符串，b‘’是字节流，16进制
#A5 5A type seq 长度
        data_to_send = header + length
#+数据
        crc_result = _crc(data_to_send[2:])
#字头不参与运算
        crc_low = crc_result & 0xFF
#校验玛低字节
        crc_high = (crc_result >> 8) & 0xFF
        return data_to_send + bytes([crc_low,crc_high])
#返回可发送的完整指令，+校验玛

PORT = '/dev/pts/1'
#定义串口路径
BAUD = 115200

try:
#尝试执行，若报错则跳到except处理
        ser = serial.Serial(PORT,BAUD,timeout=1)
#打开串口，timeout=1,表示读数据最多等1秒

        print (f"成功连接")
#f表示格式化字符串，加f后可以用{}把变量或筭式直接括起来填充
except Exception as e:
#捕捉异常并命名为e
        print (f"连接失败：{e}")
        exit()
# 尝试从本地文件读取上次保存的序号
try:
    with open("seq.txt", "r") as f:
#"r"指读取模式，with。。。as f是上下文管理器，with执行完毕则关掉文件
        seq_num = int(f.read().strip())
#f.read().strip()指读取并清理，。strip（）去掉字符串首尾的换行符，空格等空白字符
except FileNotFoundError:
    seq_num = 0  # 如果第一次运行，没有文件，就从 0 开始
#初始化请求序号
with open("log.txt", "a", encoding="utf-8") as log_file:
#以追加模式（a)打开叫做log.txt的文件。with可以在用完后自动关闭文件。
#utf8表示解码（？）环境，保证中文不乱码
    log_file.write("\n\n========== 新的测试会话开始 ==========\n")
#在日志文件log-file中写入分割线,.write()是python中文件写入方法，无回显
    while True:
#死循环，用于交互
        print("\n--- 星门仪交互控制台 ---")
        # 把多余的空行去掉了，不然菜单排版会炸开
        print("1. 织仪铭牌 (0x01)（查星图号，粗侧方位及轴速，最低光强）")
        print("2. 测头取样 (0x02)（测当前角度光强）")
        print("3. 星图底账 (0x03) - 查历史最高光强")
        print("4. 刻盘定向 (0x20) - 让针转到指定角度")
        print("5. 观测底片 (0x30) - 提交入库认证")
        print("6. 确认合相 (0x40) - 开门(极度危险!)")
        print("q. 退出")

        choice = input("请选择要发送的指令: ")

        if choice == 'q':
            log_file.write("========== 会话结束 ==========\n")
            break

        if choice == '1':
            frame = a(type=0x01, seq=seq_num, length=b'')
        elif choice == '2':
            frame = a(type=0x02, seq=seq_num, length=b'')
        elif choice == '3':
            frame = a(type=0x03, seq=seq_num, length=b'') # 空载荷

        elif choice == '4':
            # 0x20 需要 4 字节浮点数（目标角度
            angle_str = input("请输入目标角度 (例如 90.0): ")
            angle = float(angle_str)
# 转成浮点数
            payload = struct.pack('<f', angle) # <f 代表小端 4 字节浮点
            frame = a(type=0x20, seq=seq_num, length=payload)

        elif choice == '5':

            print("\n--- 准备交底片入库 (每次交 1 笔) ---")
            sample_num = int(input("请输入样本号 (例如 2): "))
            channel = int(input("请输入达标通道 (1/2/3): "))
            angle = float(input("请输入该通道实测角 (例如 43.8): "))
            light = int(input("请输入该通道实测光强 (例如 610): "))

            n = 1 # 严格遵循手册，每次只交 1 笔
            sample_bytes = struct.pack('<H', sample_num)
#<表示字节序，小端模式，即低字节在前
#H表示无符号短整形
#B无符号字符型
#f单精度浮点数
            channel_bytes = struct.pack('<B', channel)
            angle_bytes = struct.pack('<f', angle)
            light_bytes = struct.pack('<H', light)

                # 拼装载荷
            payload = struct.pack('<B', n) + sample_bytes + channel_bytes + angle_bytes + light_bytes
            frame = a(type=0x30, seq=seq_num, length=payload)


        elif choice == '6':
                # 【原理】0x40 空载荷，直接开门
            confirm = input("⚠️ 警告：光强没达标会扣血，确定开门吗？(y/n): ")
            if confirm.lower() != 'y':
                    continue # 不按 y 就重新选
            frame = a(type=0x40, seq=seq_num, length=b'')
        else:
            print("输入无效，请重新输入！")
            continue
#跳出这一次循环，重新打印菜单
        # 发送指令
        send_hex = frame.hex(' ').upper()
#frame指字节串对象，.hex()把字节转换为十六进制字符串，‘ ’用于在两个十六进制数
#之间插入空格，.upper（）强制变大写
#转换为十六进制字符串是为了给人类看并且确认，所以后面ser.write()括号内是frame

        print(f"发送: {send_hex}")
        log_file.write(f"发送: {send_hex}\n")
        log_file.flush() # 立刻写入硬盘，防止数据丢失
        #括号是执行这个函数的标志，否则表示属性或动作说明书
        ser.write(frame)
        #见上
        # 序号递增（0~255循环），防止冲突
        seq_num = (seq_num + 1) % 256
        #序号数加一，除以256是因为如果序号数是255（FF）（一个字节最多存255）
#，加一则重新变为零
        # 将新的序号保存到本地文件，这样下次运行就不会冲突了
        with open("seq.txt", "w") as f:
#“w”指覆盖模式，文件只能存字符串，所以需要用str()zhuanhuan
            f.write(str(seq_num))
        # 接收回复
        time.sleep(0.3)
        if ser.in_waiting:
#ser是连接好的串口，一旦有数据传来，in_waiting大于零，非零表示为真，if成立 
            response = ser.read(ser.in_waiting)
            recv_hex = response.hex(' ').upper()
            print(f"收到: {recv_hex}")
            log_file.write(f"收到: {recv_hex}\n")
            log_file.flush()
        else:
            print("没收到回复")
            log_file.write("没收到回复\n")
            log_file.flush()

# 退出循环后关闭串口
ser.close()
print("串口已安全关闭。聊天记录已保存至 log.txt")
