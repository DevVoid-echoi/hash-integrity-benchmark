import hashlib
import hmac


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def hmac_sha256_hex(key: bytes, data: bytes) -> str:
    return hmac.new(key, data, hashlib.sha256).hexdigest()

def verify_hash(data: bytes, published_hex: str) -> bool:
    return hmac.compare_digest(sha256_hex(data), published_hex)

def verify_hmac(key: bytes, data: bytes, tag_hex: str) -> bool:
    return hmac.compare_digest(hmac_sha256_hex(key, data), tag_hex)