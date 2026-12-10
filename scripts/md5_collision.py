import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from hashing import bytes_digest

BLOCK_A = bytes.fromhex(
    "d131dd02c5e6eec4693d9a0698aff95c2fcab58712467eab4004583eb8fb7f89"
    "55ad340609f4b30283e488832571415a085125e8f7cdc99fd91dbdf280373c5b"
    "d8823e3156348f5bae6dacd436c919c6dd53e2b487da03fd02396306d248cda0"
    "e99f33420f577ee8ce54b67080a80d1ec69821bcb6a8839396f9652b6ff72a70")

BLOCK_B = bytes.fromhex(
    "d131dd02c5e6eec4693d9a0698aff95c2fcab50712467eab4004583eb8fb7f89"
    "55ad340609f4b30283e4888325f1415a085125e8f7cdc99fd91dbd7280373c5b"
    "d8823e3156348f5bae6dacd436c919c6dd53e23487da03fd02396306d248cda0"
    "e99f33420f577ee8ce54b67080280d1ec69821bcb6a8839396f965ab6ff72a70")
METHODS = ["crc32_zlib", "md5", "sha256"]


def compare(label, a, b, rows):
    da = {m: bytes_digest(a, m) for m in METHODS}
    db = {m: bytes_digest(b, m) for m in METHODS}
    diff = [i for i, (x,y) in enumerate(zip(a, b)) if x != y]
    print(f"{label}: {len(a):,} byte, khac nhau o {len(diff)} byte {diff[:6]}")
    for m in METHODS:
        same = da[m] == db[m]
        print(f"  {m:<11} A={da[m][:32]}  B={db[m][:32]}  {'TRUNG' if same else 'khac'}")
    rows.append({"case": label, "size_bytes": len(a), "bytes_diff": len(diff),
                 **{f"{m}_same": da[m] == db[m] for m in METHODS}})

def main():
    os.makedirs("data", exist_ok=True)
    os.makedirs("results", exist_ok=True)
    for name, block in (("a", BLOCK_A), ("b", BLOCK_B)):
        with open(f"data/md5_collision_{name}.bin", "wb") as f:
            f.write(block)
    rows = []
    compare("Cap khoi 128 byte", BLOCK_A, BLOCK_B, rows)
    with open("data/random_1MB.bin", "rb") as f:
        suffix = f.read()
    print()
    compare("Noi them cung duoi 1 MB", BLOCK_A + suffix, BLOCK_B + suffix, rows)
    with open("results/md5_collision.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames = rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print("\nDa ghi data/md5_collision_a.bin, data/md5_collision_b.bin, results/md5_collision.csv")
    print("Kiem tra bang cong cu he thong: md5 data/md5_collision_*.bin ; shasum -a 256 data/md5_collision_*.bin")

if __name__ == "__main__":
    main()