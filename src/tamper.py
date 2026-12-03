import random


def _check_pos(data, pos):
    if not 0 <= pos < len(data):
        raise IndexError(f"Vị trí {pos} nằm ngoài dữ liệu dài {len(data)} byte")

def flip_bit(data: bytes, bit_pos:int) -> bytes:
    byte_pos, bit = divmod(bit_pos, 8)
    _check_pos(data, byte_pos)
    b = bytearray(data)
    b[byte_pos] ^= 1 << bit
    return bytes(b)

def modify_byte(data: bytes, pos: int, xor: int = 0xFF) -> bytes:
    _check_pos(data, pos)
    if not 1 <= xor <= 0xFF:
        raise ValueError("xor phải nằm trong khoảng 1-255")
    b = bytearray(data)
    b[pos] ^= xor
    return bytes(b)

def burst(data: bytes, start: int, length: int, seed: int = 0) -> bytes:
    if length < 1:
        raise ValueError("Length phải >= 1")
    _check_pos(data, start)
    _check_pos(data, start + length -1)
    rng = random.Random(seed)
    b = bytearray(data)
    for i in range (start, start+length):
        b[i] ^= rng.randint(1, 255)
    return bytes(b)

def scatter(data: bytes, n: int, seed: int = 0) -> bytes:
    if not 1 <= n <= len(data):
        raise ValueError(f"n phải nằm trong khoảng 1-{len(data)}")
    rng = random.Random(seed)
    b = bytearray(data)
    for pos in rng.sample(range(len(data)), n):
        b[pos] ^= rng.randint(1, 255)
    return bytes(b)

def swap_blocks(data: bytes, a:int, b: int, length: int) -> bytes:
    if a>b:
        a, b = b, a
    if length <1 or a + length > b:
        raise ValueError("Hai khối phải có độ dài >= 1 và không chồng lên nhau")
    _check_pos(data, b + length -1)
    if data[a:a + length] == data[b:b + length]:
        raise ValueError("Hai khối giống nhau, hoán đổi không làm thay đổi dữ liệu")
    buf = bytearray(data)
    buf[a:a + length], buf[b:b + length] = data[b:b + length], data[a:a + length]
    return bytes(buf)

def hamming(hex_a: str, hex_b: str) -> int:
    if len(hex_a) != len(hex_b):
        raise ValueError("Hai giá trị phải cùng độ dài")
    return bin(int(hex_a, 16) ^ int(hex_b, 16)).count("1")