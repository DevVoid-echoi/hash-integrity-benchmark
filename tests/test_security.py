import hashlib
import os
import random
import subprocess
import sys
import zlib

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from forge import forge_append, forge_patch
from md5_collision import BLOCK_A, BLOCK_B

DATA = random.Random(11).randbytes(5000)
TARGETS = [0x00000000, 0xFFFFFFFF, 0xDEADBEEF, zlib.crc32(DATA)]


@pytest.mark.parametrize("target", TARGETS, ids=["0", "ffffffff", "deadbeef", "crc32_zlib"])
def test_forge_append(target):
    out = forge_append(DATA, target)
    assert len(out) == len(DATA) + 4 and out[:-4] == DATA
    assert zlib.crc32(out) == target

@pytest.mark.parametrize("pos", [0, 1, 2500, 4996], ids=["dau", "lech_1", "giua", "cuoi"])
def test_forge_patch_keeps_crc(pos):
    tampered = bytearray(DATA)
    tampered[(pos + 100) % len(DATA)] ^= 0x55
    out = forge_patch(bytes(tampered), pos, zlib.crc32(DATA))
    assert len(out) == len(DATA) and out != DATA
    assert zlib.crc32(out) == zlib.crc32(DATA)
    assert hashlib.md5(out).digest() != hashlib.md5(DATA).digest()
    assert hashlib.sha256(out).digest() != hashlib.sha256(DATA).digest()

def test_forge_unique_solution():
    assert forge_patch(DATA, 1234, zlib.crc32(DATA)) == DATA

@pytest.mark.parametrize("pos", [-1, len(DATA) - 3], ids=["am", "vuot_cuoi"])
def test_forge_invalid_pos(pos):
    with pytest.raises(ValueError):
        forge_patch(DATA, pos, 0)

@pytest.mark.parametrize("suffix", [b"", b"x", random.Random(12).randbytes(10_000)],
                         ids=["khong_duoi", "1_byte", "10000_byte"])
def test_md5_collision(suffix):
    a, b = BLOCK_A + suffix, BLOCK_B + suffix
    assert a != b
    assert hashlib.md5(a).digest() == hashlib.md5(b).digest()
    assert hashlib.sha256(a).digest() != hashlib.sha256(b).digest()
    assert zlib.crc32(a) != zlib.crc32(b)


BIN = os.path.join(ROOT, "c", "crc32bench")


@pytest.mark.skipif(not os.path.exists(BIN), reason="chưa build: make -C c")
def test_c_matches_zlib(tmp_path):
    p = tmp_path / "x.bin"
    data = random.Random(13).randbytes(3 * 1024 * 1024  + 7)
    p.write_bytes(data)
    out = subprocess.run([BIN, "--crc", str(p)], capture_output=True, text=True, check=True).stdout
    values = [line.split()[-1] for line in out.splitlines() if line.startswith("x.bin")]
    assert values and all(v == format(zlib.crc32(data), "08x") for v in values)
