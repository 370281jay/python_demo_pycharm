"""
" @File   model_tf.py
" @Author Home
" @Date   2022-02-07
" @Brief
"
"                 Copyright (c) 2022, Andar Technologies Inc.
"                           www.andartechs.com
"
"""
import binascii
import serial  # 导入 pyserial 库
import time
import struct
from datetime import datetime


class TinyFrame:
    """
    # ----------------------------- FRAME FORMAT ---------------------------------
    #  The format can be adjusted to fit your particular application needs
    # ,-----+-----+-----+------+------------+- - - -+-------------,
    # | SOF | ID  | LEN | TYPE | HEAD_CKSUM | DATA  | DATA_CKSUM  |
    # | 1   | 2   | 2   | 2    |      1     | ...   |      1      | <- size (bytes)
    # '-----+-----+-----+------+------------+- - - -+-------------'
    #
    # SOF ......... start of frame, usually 0x01 (optional, configurable)
    # ID  ......... the frame ID (MSb is the peer bit)
    # LEN ......... number of data bytes in the frame
    # TYPE ........ message type (used to run Type Listeners, pick any values you like)
    # HEAD_CKSUM .. use XOR to calculate the checksum of the header
    #
    # DATA ........ LEN bytes of data (can be 0, in which case DATA_CKSUM is omitted as well)
    # DATA_CKSUM .. use XOR to calculate the checksum of datas

    #  !!! BOTH SIDES MUST USE THE SAME SETTINGS !!!
    # Settings can be adjusted by setting the properties after init
    """

    def __init__(self, peer: int = 1):
        super().__init__()
        self.write = None  # the writer function should be attached here

        self.id_listeners = {}
        self.type_listeners = {}
        self.fallback_listener = None
        self.peer = peer  # the peer bit

        self.fifo_data = bytes()

        #  Adjust sizes as desired (1,2,2,2)
        #  Value of the SOF byte (if TF_USE_SOF_BYTE == 1)
        self.SOF_BYTE = 0x01
        self.ID_BYTES = 0x02
        self.LEN_BYTES = 0x02
        self.TYPE_BYTES = 0x02

        #  Checksum type
        self.CKSUM_TYPE = 'xor'

        #  Use a SOF byte to mark the start of a frame
        self.USE_SOF_BYTE = True

        self.complete = False

        self.next_frame_id = 0

        self.reset_parser()

        self._CKSUM_BYTES = None  # will be updated on first compose / accept

    def reset_parser(self):
        # parser state: SOF, ID, LEN, TYPE, HCK, PLD, PCK
        self.ps = 'SOF'
        # buffer for receiving bytes
        self.rbuf = None
        # expected number of bytes to receive
        self.rlen = 0
        # buffer for payload or checksum
        self.rpayload = None

        self.complete = False

        # received frame
        self.rf = TFMsg()

    def tf_reflect(self, num, width):
        """
        Reverts bit order of the given number

        Args:
            num (int): Number that should be reflected
            width (int): Size of the number in bits
        """
        reflected = 0

        for i in range(width):
            if (num >> i) & 1 != 0:
                reflected |= 1 << (width - 1 - i)

        return reflected

    def tf_crc16(self, data: bytes):
        xor_in = 0x0000  # initial value
        xor_out = 0x0000  # final XOR value
        poly = 0x8005  # generator polinom (normal form)

        reg = xor_in
        for byte in data:
            cur_byte = self.tf_reflect(byte, 8)
            for i in range(8):
                topbit = reg & 0x8000
                if cur_byte & (0x80 >> i):
                    topbit ^= 0x8000
                reg <<= 1
                if topbit:
                    reg ^= poly
            reg &= 0xFFFF
        return self.tf_reflect(reg ^ xor_out, 16)

    def tf_calc_cksum_bytes(self):
        if self.CKSUM_TYPE == 'none' or self.CKSUM_TYPE is None:
            return 0
        elif self.CKSUM_TYPE == 'xor':
            return 1
        else:
            raise Exception("Bad cksum type!")

    def tf_cksum(self, buffer) -> int:
        if self.CKSUM_TYPE == 'none' or self.CKSUM_TYPE is None:
            return 0

        elif self.CKSUM_TYPE == 'xor':
            acc = 0
            for b in buffer:
                acc ^= b
            return (~acc) & ((1 << (self._CKSUM_BYTES * 8)) - 1)

        else:
            raise Exception("Bad cksum type!")

    def tf_gen_frame_id(self) -> int:
        """
        Get a new frame ID
        """

        frame_id = self.next_frame_id

        self.next_frame_id += 1
        if self.next_frame_id > ((1 << (8 * self.ID_BYTES - 1)) - 1):
            self.next_frame_id = 0

        if self.peer == 1:
            frame_id |= 1 << (8 * self.ID_BYTES - 1)

        return frame_id

    def tf_pack(self, num: int, bytes: int) -> bytes:
        """ Pack a number for a TF field """
        return num.to_bytes(bytes, byteorder='big', signed=False)

    def tf_unpack(self, buf) -> int:
        """ Unpack a number from a TF field """
        return int.from_bytes(buf, byteorder='big', signed=False)

    def tf_compose(self, type: int, pld=None, id: int = None) -> tuple:
        """
        Compose a frame.

        frame_id can be an ID of an existing session, None for a new session.
        """
        if self._CKSUM_BYTES is None:
            self._CKSUM_BYTES = self.tf_calc_cksum_bytes()

        if pld is None:
            pld = bytearray()

        if id is None:
            id = self.tf_gen_frame_id()

        buf = bytearray()
        if self.USE_SOF_BYTE:
            buf.extend(self.tf_pack(self.SOF_BYTE, 1))

        buf.extend(self.tf_pack(id, self.ID_BYTES))
        buf.extend(self.tf_pack(len(pld), self.LEN_BYTES))
        buf.extend(self.tf_pack(type, self.TYPE_BYTES))

        if self._CKSUM_BYTES > 0:
            buf.extend(self.tf_pack(self.tf_cksum(buf), self._CKSUM_BYTES))

        if len(pld) > 0:
            buf.extend(pld)
            buf.extend(self.tf_pack(self.tf_cksum(pld), self._CKSUM_BYTES))

        return id, buf

    def accept(self, bytes):
        """
        Parse bytes received on the serial port
        """
        for b in bytes:
            self.accept_byte(b)

    def accept_byte(self, b: int):
        """
        Parsing TF frame format data by byte
        """
        if self._CKSUM_BYTES is None:
            self._CKSUM_BYTES = self.tf_calc_cksum_bytes()

        if self.ps == 'SOF':
            if self.USE_SOF_BYTE:
                if b != self.SOF_BYTE:
                    return

                self.rpayload = bytearray()
                self.rpayload.append(b)

            self.ps = 'ID'
            self.rlen = self.ID_BYTES
            self.rbuf = bytearray()

            if self.USE_SOF_BYTE:
                return
        if self.ps == 'ID':
            self.rpayload.append(b)
            self.rbuf.append(b)

            if len(self.rbuf) == self.rlen:
                self.rf.id = self.tf_unpack(self.rbuf)

                self.ps = 'LEN'
                self.rlen = self.LEN_BYTES
                self.rbuf = bytearray()
            return
        if self.ps == 'LEN':
            self.rpayload.append(b)
            self.rbuf.append(b)

            if len(self.rbuf) == self.rlen:
                self.rf.len = self.tf_unpack(self.rbuf)

                self.ps = 'TYPE'
                self.rlen = self.TYPE_BYTES
                self.rbuf = bytearray()
            return
        if self.ps == 'TYPE':
            self.rpayload.append(b)
            self.rbuf.append(b)

            if len(self.rbuf) == self.rlen:
                self.rf.type = self.tf_unpack(self.rbuf)

                if self._CKSUM_BYTES > 0:
                    self.ps = 'HCK'
                    self.rlen = self._CKSUM_BYTES
                    self.rbuf = bytearray()
                else:
                    self.ps = 'PLD'
                    self.rlen = self.rf.len
                    self.rbuf = bytearray()
                    self.rpayload = bytearray()
            return

        if self.ps == 'HCK':
            self.rbuf.append(b)

            if len(self.rbuf) == self.rlen:
                hck = self.tf_unpack(self.rbuf)
                actual = self.tf_cksum(self.rpayload)

                if hck != actual:
                    self.reset_parser()
                else:
                    if self.rf.len == 0:
                        self.reset_parser()
                    else:
                        self.ps = 'PLD'
                        self.rlen = self.rf.len
                        self.rbuf = bytearray()
                        self.rpayload = bytearray()
            return
        if self.ps == 'PLD':
            self.rpayload.append(b)
            self.rbuf.append(b)

            if len(self.rbuf) == self.rlen:
                self.rf.data = self.rpayload

                if self._CKSUM_BYTES > 0:
                    self.ps = 'PCK'
                    self.rlen = self._CKSUM_BYTES
                    self.rbuf = bytearray()
                else:
                    self.complete = True
                    # self.reset_parser()
            return

        if self.ps == 'PCK':
            self.rbuf.append(b)

            if len(self.rbuf) == self.rlen:
                pck = self.tf_unpack(self.rbuf)
                actual = self.tf_cksum(self.rpayload)

                if pck != actual:
                    self.reset_parser()
                else:
                    self.complete = True
                    # self.reset_parser()
            return


class TFMsg:
    """ A TF message object """

    def __init__(self):
        self.data = bytearray()
        self.len = 0
        self.type = 0
        self.id = 0

    def __str__(self):
        return f"ID {self.id:X}h, type {self.type:X}h, len {self.len:d}, body: {self.data}"


def parse_vitals_frame(frame: bytes) -> dict:
    """
    解析 60G 生命体征模块 15 字节数据帧
    帧格式: AA55 P R H D M MvHi MvLo Res4B(00000000) 0D0A
    """
    if len(frame) != 15:
        raise ValueError("长度错误")
    if frame[0:2] != b'\xAA\x55':
        raise ValueError("头错误")
    if frame[-2:] != b'\x0D\x0A':
        raise ValueError("尾错误")

    presence = frame[2]
    resp = frame[3]              # 呼吸率 (bpm)
    heart = frame[4]             # 心率 (bpm)
    dist_code = frame[5]         # 距离段编码 * 15 cm
    motion_flag = frame[6]       # 0/1
    motion_amp = (frame[7] << 8) | frame[8]  # 体动幅度（大端）
    reserved = frame[9:13]

    data = {
        "presence": presence,                 # 0 无人 / 1 有人
        "respiration_bpm": resp,
        "heart_bpm": heart,
        "distance_segment_code": dist_code,
        "distance_range_cm": (dist_code * 15, (dist_code + 1) * 15),
        "motion_flag": motion_flag,
        "motion_amplitude": motion_amp,
        "reserved_raw": reserved.hex()
    }
    return data


def find_and_read_frame(ser) -> bytes | None:
    """
    从串口流中同步并读取一帧（阻塞直到超时返回 None）
    """
    # 先找头 AA55
    head = b''
    start_time = time.time()
    while True:
        b = ser.read(1)
        if not b:
            if time.time() - start_time > ser.timeout:
                return None
            continue
        head += b
        if len(head) == 1 and head != b'\xAA':
            head = b''  # 重新同步
            continue
        if head == b'\xAA':
            continue
        if head == b'\xAA\x55':
            break

    # 头已找到，再读剩余 13 字节
    rest = ser.read(13)
    if len(rest) != 13:
        return None
    frame = head + rest
    if frame[-2:] != b'\x0D\x0A':
        return None
    return frame


def read_ascii_hex_frame(ser) -> bytes | None:
    """
    读取一行 ASCII 十六进制，例如:
    AA550000000000000000000000000000000000000D0A
    转换为真实二进制帧: b'\xAA\x55 ... \x0D\x0A'
    """
    line = ser.readline()
    if not line:
        return None
    line = line.strip().upper()  # 去掉 \r \n
    if len(line) < 8:
        return None
    # 只接受纯 0-9A-F
    if any(c not in b"0123456789ABCDEF" for c in line):
        return None
    if not line.startswith(b"AA55"):
        return None
    # 长度应为 15 字节 => 30 个十六进制字符
    if len(line) != 30:
        # 也许带 0D0A(=4 hex) 共 34；兼容末尾包含 0D0A 字样
        if line.endswith(b"0D0A") and len(line) == 34:
            line = line[:-4]
        else:
            return None
    try:
        frame = bytes.fromhex(line.decode())
    except ValueError:
        return None
    # 末尾应为 ...0D0A
    if frame[-2:] != b"\x0D\x0A":
        return None
    return frame


def send_report_interval(ser, seconds: int):
    """
    发送上报频率配置命令
    seconds=2 -> AA5502
    seconds=5 -> AA5505
    """
    if seconds not in (2, 5):
        raise ValueError("仅支持 2 或 5 秒")
    cmd = bytes.fromhex(f"AA55{seconds:02X}")
    ser.write(cmd)
    ser.flush()
    print(f"发送频率命令: {cmd.hex().upper()}")
def now_ts():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

if __name__ == '__main__':
    # 不再用 TinyFrame 协议解析真实模块数据，只保留示例
    # tinyFrame = TinyFrame()

    try:
        ser = serial.Serial('COM16',
                            115200,
                            bytesize=serial.EIGHTBITS,
                            parity=serial.PARITY_NONE,
                            stopbits=serial.STOPBITS_ONE,
                            timeout=2.0)
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        print("串口打开成功")
    except serial.SerialException as e:
        print(f"串口打开失败: {e}")
        exit(1)

    # 可选：配置成 2 秒（上电默认 2 秒，可跳过）
    time.sleep(1.2)
    send_report_interval(ser, 2)

    print("开始接收生命体征数据帧...")

    while True:
        # # 先尝试二进制方式
        # frame = find_and_read_frame(ser)
        # if frame is None:
            # 回退尝试 ASCII 十六进制模式
        frame = read_ascii_hex_frame(ser)

        if frame is None:
            print("等待数据 ...")
            continue

        try:
            vitals = parse_vitals_frame(frame)
            print(f"[{now_ts()}] 原始帧(HEX): {frame.hex().upper()}")
            print(
                f"有人:{vitals['presence']}  呼吸:{vitals['respiration_bpm']} bpm  "
                f"心率:{vitals['heart_bpm']} bpm  距离:{vitals['distance_range_cm'][0]}~{vitals['distance_range_cm'][1]} cm  "
                f"体动:{vitals['motion_flag']}  幅度:{vitals['motion_amplitude']}  预留:{vitals['reserved_raw']}"
            )
        except Exception as ex:
            print(f"解析失败: {ex}")
