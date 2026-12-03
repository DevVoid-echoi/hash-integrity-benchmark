import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from hashing import bytes_digest, output_bits
import tamper

FILES = [f"data/random_{mb}MB.bin" for mb in (1, 10, 50, 100)]
METHODS = ["crc32_zlib", "md5", "sha256"]


def cases(n):
    mid = n//2
    return [
        ("1. Lật 1 bit", "đầu", lambda d: tamper.flip_bit(d, 0)),
        ("1. Lật 1 bit", "giữa", lambda d: tamper.flip_bit(d, mid * 8)),
        ("1. Lật 1 bit", "cuối", lambda d: tamper.flip_bit(d, n * 8 - 1)),
        ("2. Sửa 1 byte", "đầu", lambda d: tamper.modify_byte(d, 0)),
        ("2. Sửa 1 byte", "giữa", lambda d: tamper.modify_byte(d, mid)),
        ("2. Sửa 1 byte", "cuối", lambda d: tamper.modify_byte(d, n - 1)),
        ("3. Lỗi chùm", "4 byte", lambda d: tamper.burst(d, mid, 4, seed=1)),
        ("3. Lỗi chùm", "32 byte", lambda d: tamper.burst(d, mid, 32, seed=2)),
        ("3. Lỗi chùm", "1024 byte", lambda d: tamper.burst(d, mid, 1024, seed=3)),
        ("4. Rải rác", "10 vị trí", lambda d: tamper.scatter(d, 10, seed=4)),
        ("4. Rải rác", "100 vị trí", lambda d: tamper.scatter(d, 100, seed=5)),
        ("4. Rải rác", "1000 vị trí", lambda d: tamper.scatter(d, 1000, seed=6)),
        ("5. Hoán đổi", "2 byte liền kề", lambda d: tamper.swap_blocks(d, mid, mid + 1, 1)),
        ("5. Hoán đổi", "2 khối 4 KiB đầu-cuối", lambda d: tamper.swap_blocks(d, 0, n - 4096, 4096)),
    ]

def main():
    os.makedirs("results", exist_ok=True)
    rows = []
    for path in FILES:
        with open(path, "rb") as f:
            data = f.read()
        orig = {m: bytes_digest(data, m) for m in METHODS}
        name = os.path.basename(path)
        for scen, case, fn in cases(len(data)):
            mod = fn(data)
            assert mod != data and len(mod) == len(data)
            line = []
            for m in METHODS:
                new = bytes_digest(mod, m)
                dist = tamper.hamming(orig[m], new)
                rows.append({"file": name, "scenario": scen, "case": case, "method": m,
                             "detected": new != orig[m], "bits_changed": dist,
                             "pct_bits": round(dist / output_bits(m) * 100, 2)})
                line.append(f"{m}:{'PHAT HIEN' if new != orig[m] else 'KHONG'}({dist})")
            print(f"{name:<17} {scen:<14} {case:<22} " + "  ".join(line))
    with open("results/tamper_detection.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    total = len(rows)
    det = sum(r["detected"] for r in rows)
    print(f"\nPhat hien {det}/{total} truong hop. Da ghi results/tamper_detection.csv")

if __name__ == "__main__":
    main()