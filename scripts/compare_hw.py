import argparse 

import pandas as pd

MIB = 2**20
SIZES = ["random_1MB.bin", "random_10MB.bin", "random_50MB.bin", "random_100MB.bin"]


def throughput(path):
    df = pd.read_csv(path)
    df = df[df["method"].isin(["md5", "sha256"])]
    g = df.groupby(["method", "file"]).agg(mean_s=("seconds", "mean"), size=("size_bytes", "first"))
    return (g["size"] / MIB / g["mean_s"]).rename("mib_s")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", default="results/benchmark.csv")
    ap.add_argument("--off", default="results/benchmark_armcap0.csv")
    args = ap.parse_args()

    t = pd.concat({"bat": throughput(args.on), "tat": throughput(args.off)}, axis=1).reset_index()
    t["bat / tat (lan)"] = t["bat"] / t["tat"]
    t["file"] = pd.Categorical(t["file"], SIZES, ordered=True)
    t = t.sort_values(["method", "file"])
    t.to_csv("results/hw_compare.csv", index=False)
    print("Thong luong (MiB/s): tang toc phan cung BAT so voi TAT (OPENSSL_armcap=0)")
    print(t.to_string(index=False, float_format="{:,.1f}".format))

    for state in ("bat", "tat"):
        p = t.pivot(index="file", columns="method", values=state)
        r = (p["sha256"] / p["md5"]).round(2).tolist()
        print(f"sha256 / md5 (toc do) khi {state.upper()}: {r}")
    print("\nDa ghi results/hw_compare.csv")

if __name__ == "__main__":
    main()