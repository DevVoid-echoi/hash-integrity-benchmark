import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from forge import forge_append, forge_patch
from hashing import bytes_digest

METHODS = ["crc32_zlib", "md5", "sha256"]
FILES = [f"data/random_{mb}MB.bin" for mb in (1, 10, 50, 100)]


def show(label, data):
    d = {m: bytes_digest(data, m) for m in METHODS}
    print(f"  {label:<10} {len(data):>11,} B  crc32={d['crc32_zlib']}  "
          f"md5={d['md5'][:12]}…  sha256={d['sha256'][:12]}…")
    return d

def main():
    os.makedirs("results", exist_ok=True)
    rows = []

    print("(A) Van ban")
    orig = "Lenh chuyen tien: 100.000 VND den tai khoan 0123456789.".encode()
    fake = "Lenh chuyen tien: 900.000 VND den tai khoan 9876543210.".encode()
    t0 = time.perf_counter()
    forged = forge_append(fake, int(bytes_digest(orig, "crc32_zlib"), 16))
    dt = time.perf_counter() - t0
    print(f"  goc:      {orig.decode()}")
    print(f"  gia mao:  {fake.decode()} + 4 byte {forged[-4:].hex()}")
    a, b = show("goc", orig), show("gia mao", forged)
    rows.append({"case": "van ban", "size_bytes": len(orig), "bytes_changed": "",
                 "forge_ms": round(dt * 1000, 3),
                 **{f"{m}_same": a[m] == b[m] for m in METHODS}})

    print("\n(B) File thu nghiem: ghi de 64 byte dau, va 4 byte tai vi tri 64")
    payload = b"FILE NAY DA BI SUA DOI CO CHU DICH - CRC32 VAN KHONG DOI !!!!!!!"
    assert len(payload) == 64
    for path in FILES:
        with open(path, "rb") as f:
            data = f.read()
        target = int(bytes_digest(data, "crc32_zlib"), 16)
        t0 = time.perf_counter()
        forged = forge_patch(payload + data[64:], 64, target)
        dt = time.perf_counter() - t0
        changed = sum(x != y for x, y in zip(data[:68], forged[:68]))
        print(f"{os.path.basename(path)} (gia mao mat {dt * 1000:.1f} ms, {changed} byte khac):")
        a, b = show("goc", data), show("gia mao", forged)
        rows.append({"case": os.path.basename(path), "size_bytes": len(data),
                     "bytes_changed": changed, "forge_ms": round(dt * 1000, 3),
                     **{f"{m}_same": a[m] == b[m] for m in METHODS}})

    with open("results/crc_forgery.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    ok = all(r["crc32_zlib_same"] and not r["md5_same"] and not r["sha256_same"] for r in rows)
    print(f"\nCRC32 giu nguyen, MD5 va SHA-256 thay doi o ca {len(rows)} truong hop: {ok}")
    print("Da ghi results/crc_forgery.csv")

if __name__ == "__main__":
    main()