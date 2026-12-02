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


def a(type,seq,lens=b''):
	header = bytes([0xA5,0x5A,0x03,type,seq,len(lens)])
	data_to_send = header +lens
	crc_result = _crc(data_to_send)
	crc_low = crc_result & 0xFF
	crc_high = (crc_result >> 8) & 0xFF
	return data_to_send +bytes([crc_low,crc_high])


PORT = '/dev/pts/1'
BAUD = 115200
try:
	ser = serial.Serial(PORT,BAUD,timeout=1)
	print (f"成功连接"）
except Exception as e:
	print (f"连接失败：{e}")
	exit()




