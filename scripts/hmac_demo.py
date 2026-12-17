import argparse
import csv
import os
import secrets
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from hmac_check import hmac_sha256_hex, sha256_hex, verify_hash, verify_hmac


def timed(fn, repeats = 5):
    fn()
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t0)
    return statistics.mean(ts)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default = "data/random_10MB.bin")
    args = ap.parse_args()
    os.makedirs("results", exist_ok=True)

    with open(args.file, "rb") as f:
        original = f.read()
    key = secrets.token_bytes(32)
    attacker_key = secrets.token_bytes(32)
    forged = b"FILE DA BI THAY THE BOI KE TAN CONG !!!!!!!!!!!!!!!!!!!!!!!!!!!!" + original[64:]

    pub_hash = sha256_hex(original)
    pub_tag = hmac_sha256_hex(key, original)
    forged_hash = sha256_hex(forged)

    cases = [
        ("SHA-256", "File gốc + SHA-256 gốc", True, verify_hash(original, pub_hash)),
        ("SHA-256", "File giả + SHA-256 gốc (chỉ thay file)", False, verify_hash(forged, pub_hash)),
        ("SHA-256", "File giả + SHA-256 giả (thay cả 2)", False, verify_hash(forged, forged_hash)),
        ("HMAC-SHA256", "File gốc + thẻ gốc, khoá đúng", True, verify_hmac(key, original, pub_tag)),
        ("HMAC-SHA256", "File giả + thẻ gốc", False, verify_hmac(key, forged, pub_tag)),
        ("HMAC-SHA256", "File giả + thẻ tạo bằng khoá đoán", False, 
            verify_hmac(key, forged, hmac_sha256_hex(attacker_key, forged))),
        ("HMAC-SHA256", "File giả + SHA-256 của file giả làm thẻ", False, verify_hmac(key, forged, forged_hash)),
        ("HMAC-SHA256", "File gốc + thẻ gốc, người xác minh không có đúng khoá", False,
             verify_hmac(attacker_key, original, pub_tag)),
    ]
    print(f"File: {args.file} ({len(original):,} byte); khoa bi mat {key.hex()[:16]}… (ngau nhien moi lan chay)\n")
    print(f"{'Phuong phap':<12} {'Truong hop':<56} {'Ket qua':<10} {'Mong muon':<10} Dat?")
    rows = []
    for method, case, should_accept, accepted in cases:
        ok = accepted == should_accept
        print(f"{method:<12} {case:<56} {'CHAP NHAN' if accepted else 'TU CHOI':<10} "
              f"{'chap nhan' if should_accept else 'tu choi':<10} {'dung' if ok else 'LO HONG'}")
        rows.append({"method": method, "case": case, "accepted": accepted,
                     "should_accept": should_accept, "correct": ok})

    t_sha = timed(lambda: sha256_hex(original))
    t_hmac = timed(lambda: hmac_sha256_hex(key, original))
    print(f"\nThoi gian: SHA-256 {t_sha * 1000:.3f} ms, HMAC-SHA256 {t_hmac * 1000:.3f} ms "
        f"(chenh {(t_hmac / t_sha - 1) * 100:+.1f}%)")

    with open("results/hmac_demo.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
        f.write(f"# sha256_ms={t_sha * 1000:.3f},hmac_ms={t_hmac * 1000:.3f},size={len(original)}\n")
    print("Da ghi results/hmac_demo.csv")

if __name__ == "__main__":
    main()