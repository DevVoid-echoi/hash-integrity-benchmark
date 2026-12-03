import argparse
import csv
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from hashing import bytes_digest, output_bits
from tamper import flip_bit, hamming

METHODS = ["crc32_zlib", "md5", "sha256"]
FILE = "data/random_1MB.bin"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--linearity-trials", type=int, default=100)
    args = ap.parse_args()
    os.makedirs("results", exist_ok=True)

    with open(FILE, "rb") as f:
        a = f.read()
    nbits = len(a) * 8
    rng = random.Random(2026)

    # (a) Hiệu ứng thác
    positions = rng.sample(range(nbits), args.trials)
    orig = {m: bytes_digest(a, m) for m in METHODS}
    dist = {m: [] for m in METHODS}
    with open("results/avalanche.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bit_pos", "method", "bits_changed", "pct_bits"])
        for pos in positions:
            mod = flip_bit(a, pos)
            for m in METHODS:
                d = hamming(orig[m], bytes_digest(mod, m))
                dist[m].append(d)
                w.writerow([pos, m, d, round(d / output_bits(m) * 100, 2)])

    print(f"(a) Hieu ung thac: lat 1 bit tai {args.trials} vi tri ngau nhien ({FILE})")
    print(f"{'method':<11} {'bits':>5} {'TB':>7} {'%TB':>7} {'do lech':>8} {'min':>4} {'max':>4} {'khong doi':>9}")
    for m in METHODS:
        x = dist[m]
        n = output_bits(m)
        print(f"{m:<11} {n:>5} {statistics.mean(x):7.2f} {statistics.mean(x) / n * 100:6.2f}% "
              f"{statistics.stdev(x):8.2f} {min(x):4d} {max(x):4d} {x.count(0):9d}")

    # (b) Tính tuyến tính
    b = random.Random(99).randbytes(len(a))
    orig_b = {m: bytes_digest(b, m) for m in METHODS}
    lin_pos = rng.sample(range(nbits), args.linearity_trials)
    same = {m: 0 for m in METHODS}
    with open("results/linearity.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bit_pos", "method", "delta_A", "delta_B", "equal"])
        for pos in lin_pos:
            ma, mb = flip_bit(a, pos), flip_bit(b, pos)
            for m in METHODS:
                da = format(int(orig[m], 16) ^ int(bytes_digest(ma, m), 16), f"0{len(orig[m])}x")
                db = format(int(orig_b[m], 16) ^ int(bytes_digest(mb, m), 16), f"0{len(orig[m])}x")
                same[m] += da == db
                w.writerow([pos, m, da, db, da==db])

    print(f"\n(b) Tinh tuyen tinh: lat cung 1 bit trong 2 du lieu khac nhau, {args.linearity_trials} vi tri")
    for m in METHODS:
        print(f"{m:<11} do thay doi giong nhau: {same[m]}/{args.linearity_trials}")
    ex = lin_pos[0]
    print(f"\nVi du bit {ex}:")
    with open("results/linearity.csv") as f:
        for r in csv.DictReader(f):
            if int(r["bit_pos"]) == ex:
                print(f"  {r['method']:<11} delta_A={r['delta_A'][:16]}  delta_B={r['delta_B'][:16]}  {r['equal']}")
    print("\nDa ghi results/avalanche.csv, results/linearity.csv")

if __name__ == "__main__":
    main()