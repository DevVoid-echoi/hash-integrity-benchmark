import random
import zlib

import pytest

import tamper
from crc32 import crc32

DATA = random.Random(7).randbytes(10_000)


def diff_positions(a, b):
    return [i for i, (x, y) in enumerate(zip(a, b)) if x!=y]


def bit_diff(a, b):
    return sum(bin(x^y).count("1") for x, y in zip(a, b))

@pytest.mark.parametrize("bit", [0, 7, 8, 40_000, 79_999])
def test_flip_bit(bit):
    out = tamper.flip_bit(DATA, bit)
    assert len(out) == len(DATA)
    assert bit_diff(DATA, out) == 1
    assert diff_positions(DATA, out) == [bit // 8]

@pytest.mark.parametrize("pos", [0, 5000, 9999])
def test_modify_byte(pos):
    out = tamper.modify_byte(DATA, pos)
    assert diff_positions(DATA, out) == [pos]

@pytest.mark.parametrize("length", [1, 4, 32, 1024])
def test_burst(length):
    out = tamper.burst(DATA, 100, length, seed=length)
    assert diff_positions(DATA, out) == list(range(100, 100+length))

@pytest.mark.parametrize("n", [1, 10, 100, 1000])
def test_scatter(n):
    out = tamper.scatter(DATA, n, seed=n)
    assert len(diff_positions(DATA, out)) == n

@pytest.mark.parametrize("a, b, length", [(0, 1, 1), (0, 5000, 64), (0, 10_000 - 4096, 4096)])
def test_swap_blocks(a, b, length):
    out = tamper.swap_blocks(DATA, a, b, length)
    assert out != DATA and sorted(out) == sorted(DATA)
    assert out[a:a + length] == DATA[b: b + length]
    assert out[b:b + length] == DATA[a: a + length]

def test_original_unchanged():
    copy = bytes(DATA)
    tamper.flip_bit(DATA, 3)
    tamper.burst(DATA, 0, 10)
    tamper.swap_blocks(DATA, 0, 100, 10)
    assert DATA == copy

@pytest.mark.parametrize("call", [
    lambda: tamper.flip_bit(DATA, len(DATA) * 8),
    lambda: tamper.modify_byte(DATA, -1),
    lambda: tamper.modify_byte(DATA, 0, xor=0),
    lambda: tamper.burst(DATA, len(DATA) - 2, 4),
    lambda: tamper.scatter(DATA, 0),
    lambda: tamper.swap_blocks(DATA, 0, 2, 4),
    lambda: tamper.swap_blocks(b"\x00" * 8, 0, 4, 4),
], ids=["bit_ngoai_pham_vi", "byte_am", "xor_bang_0", "chum_vuot_cuoi",
        "scatter_0", "khoi_chong_nhau", "khoi_giong_nhau"])
def test_invalid_input(call):
    with pytest.raises((ValueError, IndexError)):
        call()

@pytest.mark.parametrize("a, b, expected", [("00", "ff", 8), ("0f", "0f", 0), ("8000", "0001", 2)])
def test_hamming(a, b, expected):
    assert tamper.hamming(a, b) == expected

@pytest.mark.parametrize("impl", [crc32, zlib.crc32], ids=["custom", "zlib"])
@pytest.mark.parametrize("bit", [0, 12_345, 79_999])
def test_crc32_linearity(impl, bit):
    other = random.Random(8).randbytes(len(DATA))
    delta_a = impl(DATA) ^ impl(tamper.flip_bit(DATA, bit))
    delta_b = impl(other) ^ impl(tamper.flip_bit(other, bit))
    assert delta_a == delta_b