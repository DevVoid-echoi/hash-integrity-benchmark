#!/usr/bin/env bash
# Chạy lại toàn bộ thực nghiệm của đề tài theo đúng thứ tự.
#
#   bash scripts/run_all.sh              # đầy đủ: 10 lần đo mỗi cấu hình (khoảng 5–10 phút)
#   bash scripts/run_all.sh --quick      # nhanh: 3 lần đo, dùng khi demo
#   bash scripts/run_all.sh --with-cold  # thêm đo cache lạnh (cần mật khẩu sudo)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python}
QUICK=0
COLD=0
for a in "$@"; do
  case "$a" in
    --quick) QUICK=1 ;;
    --with-cold) COLD=1 ;;
    *) echo "Tham so khong hop le: $a (dung --quick, --with-cold)"; exit 2 ;;
  esac
done
REPEATS=10
[ "$QUICK" = 1 ] && REPEATS=3

step() { echo; echo "==================== $* ===================="; }

if ls results/*.csv >/dev/null 2>&1; then
  BK="results_backup_$(date +%Y%m%d_%H%M%S)"
  cp -r results "$BK"
  echo "Da sao luu results/ sang $BK/"
fi

step "1. Sinh du lieu thu nghiem";        $PY scripts/gen_files.py
step "2. Build CRC32 bang C";             make -C c
step "3. Kiem thu tinh dung dan";         $PY -m pytest -q
step "4. Cau hinh may";                   $PY scripts/system_info.py
step "5. Doi chieu gia tri kiem tra";     $PY scripts/verify_files.py
step "6. Do hieu nang ($REPEATS lan)";    $PY src/benchmark.py --repeats "$REPEATS"
step "7. Tong hop so lieu";               $PY scripts/summarize.py
step "8. Sua du lieu va phat hien";       $PY scripts/tamper_experiment.py
step "9. Hieu ung thac, tinh tuyen tinh"; $PY scripts/avalanche.py
step "10. Gia mao CRC32";                 $PY scripts/crc_forgery.py
step "11. Va cham MD5";                   $PY scripts/md5_collision.py
step "12. CRC32 bang C so voi Python, zlib"
./c/crc32bench --repeats "$REPEATS" --out results/benchmark_c.csv data/random_*MB.bin
$PY scripts/compare_c.py
step "13. SHA-256 thuong so voi HMAC-SHA256"; $PY scripts/hmac_demo.py

if [ "$(uname -m)" = "arm64" ] || [ "$(uname -m)" = "aarch64" ]; then
  step "14. Tat tang toc phan cung (OPENSSL_armcap=0)"
  OPENSSL_armcap=0 $PY src/benchmark.py --methods md5 sha256 --repeats "$REPEATS" \
    --out results/benchmark_armcap0.csv
  $PY scripts/compare_hw.py
fi

if [ "$COLD" = 1 ]; then
  step "15. Cache lanh / cache am (sudo)"
  $PY scripts/cold_cache.py
  $PY scripts/summarize.py --cold results/cold_cache_v2.csv
fi

step "XONG – ket qua trong results/"