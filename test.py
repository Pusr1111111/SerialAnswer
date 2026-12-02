import serial
import time 

def _crc(data_bytes):
	crc = 0xFFFF
	for byte in data_bytes:
		crc = crc^(byte << 8)
		for _ in range(8):
			if crc & 0x8000:
				crc = (crc << 1)^0x1021
			else:
				crc = crc << 1
			crc &= 0xFFFF
	return crc

ser = serial.Serial('/dev/pts/1',115200,timeout=1)
print("连接成功")
ser.close()


