import argparse

import pandas as pd

MIB = 2**20
SIZES = ["random_1MB.bin", "random_10MB.bin", "random_50MB.bin", "random_100MB.bin"]
ORDER = ["crc32_custom","c_bytewise", "c_slice8", "c_hw", "crc32_zlib", "read_only"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--py", default="results/benchmark.csv")
    ap.add_argument("--c", default="results/benchmark_c.csv")
    args = ap.parse_args()

    df = pd.concat([pd.read_csv(args.py), pd.read_csv(args.c)])
    df = df[df["method"].isin(ORDER)]
    g = df.groupby(["method", "file"]).agg(mean_s=("seconds", "mean"), std_s=("seconds", "std"),
                                           size=("size_bytes", "first")).reset_index()
    g["mib_s"] = g["size"] / MIB / g["mean_s"]
    g["cv_pct"]= g["std_s"] / g["mean_s"] * 100
    g.to_csv("results/c_compare.csv", index=False)

    def pivot(col):
        p = g.pivot(index="method", columns="file", values=col)
        p = p.reindex([m for m in ORDER if m in p.index])[[f for f in SIZES if f in p.columns]]
        p.columns = [c.replace("random_", "").replace(".bin", "") for c in p.columns]
        return p

    t = pivot("mib_s")
    print("== Thong luong (MiB/s) ==")
    print(t.to_string(float_format="{:,.1f}".format))
    print("\n== He so bien thien CV (%) ==")
    print(pivot("cv_pct").to_string(float_format="{:.1f}".format))
    print("\n== Nhanh hon crc32_custom (Python) bao nhieu lan ==")
    print((t / t.loc["crc32_custom"]).drop(index=["crc32_custom", "read_only"], errors="ignore")
          .to_string(float_format="{:,.1f}".format))
    print("\n== So voi crc32_zlib (lan, <1 la cham hon zlib) ==")
    print((t / t.loc["crc32_zlib"]).drop(index=["crc32_zlib", "read_only"], errors="ignore")
          .to_string(float_format="{:,.3f}".format))
    print("\nDa ghi results/c_compare.csv")


if __name__ == "__main__":
    main()