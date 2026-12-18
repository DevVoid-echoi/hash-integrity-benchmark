# Hash Integrity Benchmark

So sánh các phương pháp kiểm tra tính toàn vẹn dữ liệu: **CRC32**, **MD5** và **SHA-256**: tính đúng đắn, tốc độ, khả năng phát hiện thay đổi và giới hạn bảo mật.

> Đề tài 10, Nhóm 2 (Xử lý chuỗi, tập tin và dữ liệu)
> Học phần Project 1 (IT3150), Trường Công nghệ Thông tin và Truyền thông, Đại học Bách khoa Hà Nội
> Sinh viên: Nguyễn Việt Dũng

## Kết quả chính

Đo trên Apple M5, macOS 27.2.1, Python 3.14, file 100 MB, cache ấm, trung bình 10 lần:

| Phương pháp | Thông lượng (MiB/s) |
|---|---:|
| CRC32 tự cài bằng Python (bảng tra) | 18,5 |
| CRC32 bằng C, bảng tra từng byte | 574,7 |
| CRC32 bằng C, slicing-by-8 | 2 002,3 |
| CRC32 bằng C, lệnh phần cứng ARMv8 `crc32` | 8 765,2 |
| CRC32, `zlib` | 17 403,0 |
| MD5 (`hashlib`, OpenSSL) | 930,1 |
| SHA-256 (`hashlib`, OpenSSL) | 3 006,9 |
| SHA-256 khi tắt tăng tốc phần cứng (`OPENSSL_armcap=0`) | 623,7 |

1. **SHA-256 nhanh hơn MD5 3,2–3,3 lần trên máy này** nhờ lệnh SHA-256 của ARMv8. Khi tắt tăng tốc phần cứng, SHA-256 chậm đi khoảng 5 lần và chậm hơn MD5.
2. **Khoảng cách khoảng 940 lần giữa CRC32 bằng Python và zlib** tách được thành: Python → C (31 lần), từng byte → slicing-by-8 (3,5 lần), phần mềm → lệnh phần cứng (4,4 lần), zlib so với vòng lặp phần cứng đơn luồng (2 lần).
3. **Cả ba phương pháp phát hiện 168/168 trường hợp sửa dữ liệu ngẫu nhiên** (từ 1 bit đến 1000 byte rải rác), và đều có hiệu ứng thác khoảng 50% bit đầu ra.
4. **CRC32 là hàm tuyến tính**: lật cùng một bit ở hai dữ liệu khác nhau làm CRC thay đổi giống hệt nhau (100/100). Dựa vào đó có thể sửa dữ liệu tùy ý mà giữ nguyên CRC32 bằng cách giải hệ 32×32 trên GF(2), mất 1,6–130 ms cho file 1–100 MB.
5. **MD5 không còn chống va chạm**: cặp khối đã công bố của Wang và cộng sự (2004) có cùng MD5, khác SHA-256, và vẫn va chạm khi nối thêm cùng một phần đuôi bất kỳ.
6. **Giá trị băm không xác thực được nguồn gốc**: nếu kẻ tấn công thay được cả file lẫn giá trị SHA-256 công bố kèm theo thì kiểm tra vẫn thành công. HMAC-SHA256 với khóa bí mật từ chối bản giả.

## Cấu trúc thư mục

```
hash-integrity-benchmark/
├── src/        # crc32.py (CRC32 tự cài), hashing.py (tính giá trị cho file), benchmark.py,
│               # tamper.py (sửa dữ liệu), forge.py (giả mạo CRC32), hmac_check.py
├── c/          # crc32bench.c: CRC32 bằng C (từng byte, slicing-by-8, phần cứng ARMv8), Makefile
├── scripts/    # các thực nghiệm và tổng hợp (xem bảng bên dưới), run_all.sh
├── tests/      # kiểm thử bằng pytest (109 trường hợp)
├── results/    # file CSV kết quả của từng thực nghiệm
├── reports/    # báo cáo tiến độ hằng tuần
├── data/       # file thử nghiệm, sinh bằng script (không đưa lên Git)
├── pytest.ini
├── requirements.txt
└── README.md
```

## Cài đặt

Yêu cầu Python 3.9 trở lên (dùng `random.randbytes`) và trình biên dịch C (`cc`/`clang`/`gcc`) cùng `make`. Dự án được phát triển trên Python 3.14.

```bash
git clone https://github.com/DevVoid-echoi/hash-integrity-benchmark.git
cd hash-integrity-benchmark
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # pandas, pytest
python scripts/gen_files.py      # 4 file ngẫu nhiên 1, 10, 50, 100 MB (seed cố định)
make -C c                        # build bản C
python -m pytest -q              # 109 passed
```

Nếu chưa build bản C thì kết quả kiểm thử là `108 passed, 1 skipped`.

## Chạy lại toàn bộ thực nghiệm

```bash
bash scripts/run_all.sh                # đầy đủ, 10 lần đo (khoảng 5–10 phút)
bash scripts/run_all.sh --quick        # 3 lần đo, dùng khi demo (khoảng 1 phút)
bash scripts/run_all.sh --with-cold    # thêm đo cache lạnh (cần mật khẩu sudo)
```

Trước mỗi lần chạy, thư mục `results/` hiện có được sao lưu sang `results_backup_<thời gian>/`.

## Từng thực nghiệm

Chạy từ thư mục gốc của repo. Kết quả ghi vào `results/`.

| Script | Nội dung | Kết quả |
|---|---|---|
| `scripts/verify_files.py` | CRC32 tự cài so với zlib; MD5, SHA-256 của 4 file | `week2_digests.csv` |
| `src/benchmark.py` | Thời gian, thông lượng, độ dài đầu ra; làm nóng + N lần đo | `benchmark.csv` |
| `scripts/summarize.py` | Trung bình, độ lệch chuẩn, CV, thông lượng, tỉ lệ | `summary.csv` |
| `scripts/system_info.py` | CPU, RAM, phiên bản thư viện, hỗ trợ CRC/SHA phần cứng | `system_info.json` |
| `scripts/cold_cache.py` | Lần đọc đầu sau `purge` so với cache ấm | `cold_cache_v2.csv` |
| `scripts/compare_hw.py` | MD5/SHA-256 khi bật và tắt `OPENSSL_armcap=0` | `hw_compare.csv` |
| `scripts/tamper_experiment.py` | 14 kiểu sửa × 4 file × 3 phương pháp | `tamper_detection.csv` |
| `scripts/avalanche.py` | Hiệu ứng thác; tính tuyến tính của CRC32 | `avalanche.csv`, `linearity.csv` |
| `scripts/crc_forgery.py` | Sửa dữ liệu mà giữ nguyên CRC32 | `crc_forgery.csv` |
| `scripts/md5_collision.py` | Cặp va chạm MD5 đã công bố | `md5_collision.csv` |
| `c/crc32bench` + `scripts/compare_c.py` | CRC32 bằng C so với Python và zlib | `benchmark_c.csv`, `c_compare.csv` |
| `scripts/hmac_demo.py` | SHA-256 thường so với HMAC-SHA256 khi thay cả file và giá trị băm | `hmac_demo.csv` |

## Dữ liệu thử nghiệm và giá trị mong đợi

`scripts/gen_files.py` dùng seed cố định nên lần chạy nào cũng cho ra đúng cùng nội dung:

| File | Kích thước (byte) | CRC32 | SHA-256 |
|---|---:|---|---|
| `random_1MB.bin` | 1,048,576 | `0b5398da` | `e894549bc7f7e90258d3e7693797286f60b2f4f6bc0110188f069bd857a39e6a` |
| `random_10MB.bin` | 10,485,760 | `0c0101e8` | `b9fb25de3c38acb68e12eefe8ceb46ea8a9a021522d20cad05f91f7700092f85` |
| `random_50MB.bin` | 52,428,800 | `fe2ecb25` | `8111ebd50f447a44425b2521072a871ee3e15fb2b8fd79f938973e00d294b0d2` |
| `random_100MB.bin` | 104,857,600 | `f7bf269e` | `8891b6d9ee4d4be896101814e7250815a9735bd4395a288535d54009dd4374c1` |

Đối chiếu với công cụ hệ thống: `md5 -r data/*.bin`, `shasum -a 256 data/*.bin` (Linux: `md5sum`, `sha256sum`).

Test vector chuẩn dùng trong kiểm thử:

| Thuật toán | Đầu vào | Kết quả chuẩn |
|---|---|---|
| CRC32 | `"123456789"` | `cbf43926` |
| MD5 | `""` (chuỗi rỗng) | `d41d8cd98f00b204e9800998ecf8427e` |
| SHA-256 | `"abc"` | `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` |
| HMAC-SHA256 | khóa `"Jefe"`, `"what do ya want for nothing?"` | `5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843` |

## Lưu ý về tính tái lập

- File thử nghiệm và vị trí sửa dữ liệu dùng seed cố định, nên giá trị băm và kết quả phát hiện giống nhau trên mọi máy; thời gian đo thì không.
- Khi đo, đóng các ứng dụng khác và cắm sạc; kiểm tra cột CV trong kết quả.
- Kết quả phụ thuộc mạnh vào phần cứng: trên CPU không có lệnh SHA-256, MD5 sẽ nhanh hơn SHA-256.
- `c_hw` chỉ được build trên CPU ARMv8 có phần mở rộng CRC32; slicing-by-8 giả định máy little-endian.
- Khóa HMAC trong `hmac_demo.py` được sinh ngẫu nhiên mỗi lần chạy, nên chỉ kết quả chấp nhận / từ chối là cố định.

## Tiến độ

- [x] Tuần 1: phân tích đề, tìm hiểu lý thuyết, thiết lập môi trường, sinh dữ liệu thử nghiệm
- [x] Tuần 2: tự cài đặt CRC32, viết mô-đun MD5/SHA-256, viết bộ kiểm thử tự động
- [x] Tuần 3: đo thời gian và thông lượng, cấu hình máy, cache lạnh
- [x] Tuần 4: thực nghiệm sửa dữ liệu, hiệu ứng thác, tính tuyến tính, tắt tăng tốc phần cứng
- [x] Tuần 5: giả mạo CRC32, va chạm MD5, CRC32 bằng C
- [x] Tuần 6: HMAC-SHA256, script chạy toàn bộ, hoàn thiện phân tích
- [ ] Tuần 7: báo cáo cuối kỳ, chuẩn bị bảo vệ

## Tài liệu tham khảo

1. R. Rivest, *RFC 1321: The MD5 Message-Digest Algorithm*, 1992.
2. NIST, *FIPS 180-4: Secure Hash Standard*, 2015.
3. D. Sarwate, "Computation of Cyclic Redundancy Checks via Table Look-Up", *Comm. ACM*, 1988.
4. P. Deutsch, *RFC 1952: GZIP File Format Specification*, 1996.
5. X. Wang, H. Yu, "How to Break MD5 and Other Hash Functions", *EUROCRYPT 2005*.
6. S. Turner, L. Chen, *RFC 6151: Updated Security Considerations for MD5*, 2011.
7. H. Krawczyk, M. Bellare, R. Canetti, *RFC 2104: HMAC: Keyed-Hashing for Message Authentication*, 1997.
8. M. Nystrom, *RFC 4231: Identifiers and Test Vectors for HMAC-SHA-224, -256, -384, -512*, 2005.

## Lưu ý sử dụng

Mã giả mạo CRC32 và va chạm MD5 chỉ dùng cho mục đích học tập: minh họa vì sao không được dùng CRC32 và MD5 ở nơi dữ liệu có thể bị sửa có chủ đích.
