import serial
ser = serial.Serial('/dev/pts/0',115200,timeout=1)
print("连接成功")
ser.close()


