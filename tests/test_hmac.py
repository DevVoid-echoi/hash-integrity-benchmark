import random

import pytest

from hmac_check import hmac_sha256_hex, sha256_hex, verify_hash, verify_hmac

RFC4231 = [
    (b"\x0b" * 20, b"Hi There",
     "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"),
    (b"Jefe", b"what do ya want for nothing?",
     "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"),
]
KEY = bytes(range(32))
OTHER_KEY = bytes(range(1, 33))
DATA = random.Random(21).randbytes(50000)
FORGED = b"X" * 64 + DATA[64:]


@pytest.mark.parametrize("key, msg, expected", RFC4231, ids=["tc1", "tc2"])
def test_rfc4231_vectors(key, msg, expected):
    assert hmac_sha256_hex(key, msg) == expected

def test_hash_only_accepts_replaced_file_and_hash():
    assert not verify_hash(FORGED, sha256_hex(DATA))
    assert verify_hash(FORGED, sha256_hex(FORGED))

def test_hmac_accepts_original():
    assert verify_hmac(KEY, DATA, hmac_sha256_hex(KEY, DATA))

@pytest.mark.parametrize("tag_for_forged", [
    lambda: hmac_sha256_hex(KEY, DATA),
    lambda: hmac_sha256_hex(OTHER_KEY, FORGED),
    lambda: sha256_hex(FORGED),
], ids=["the_cu", "khoa_khac", "sha256_thuong"])
def test_hmac_rejects_forged(tag_for_forged):
    assert not verify_hmac(KEY, FORGED, tag_for_forged())

def test_hmac_rejects_wrong_key():
    assert not verify_hmac(OTHER_KEY, DATA, hmac_sha256_hex(KEY, DATA))

def test_hmac_rejects_one_bit_tag_change():
    tag = hmac_sha256_hex(KEY, DATA)
    bad = format(int(tag, 16) ^ 1, "064x")
    assert not verify_hmac(KEY, DATA, bad)