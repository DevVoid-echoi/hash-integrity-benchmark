#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#if defined(__aarch64__) && defined(__ARM_FEATURE_CRC32)
#include <arm_acle.h>
#define HAVE_HW 1
#else
#define HAVE_HW 0
#endif

#define CHUNK (1u << 20)
static uint32_t T[8][256];

static void make_tables(void) {
    for (uint32_t n = 0; n < 256; n++) {
        uint32_t c = n;
        for (int k = 0; k < 8; k++) c = (c & 1) ? (c >> 1) ^ 0xEDB88320u : c >> 1;
        T[0][n] = c;
    }
    for (int k = 1; k < 8; k++)
        for (int n = 0; n < 256; n++)
            T[k][n] = (T[k - 1][n] >> 8) ^ T[0][T[k - 1][n] & 0xFF];
}

/* Mọi hàm nhận và trả về thanh ghi CRC (chưa đảo bit). */
static uint32_t crc_bytewise(uint32_t crc, const uint8_t *p, size_t n) {
    while (n--) crc = T[0][(crc ^ *p++) & 0xFF] ^ (crc >> 8);
    return crc;
}

static uint32_t crc_slice8(uint32_t crc, const uint8_t *p, size_t n) {
    while (n >= 8) {
        uint32_t one, two;
        memcpy(&one, p, 4);
        memcpy(&two, p + 4, 4); /* giả định máy little-endian (x86, Apple Silicon) */
        one ^= crc;
        crc = T[7][one & 0xFF] ^ T[6][(one >> 8) & 0xFF] ^ T[5][(one >> 16) & 0xFF] ^ T[4][one >> 24] ^
              T[3][two & 0xFF] ^ T[2][(two >> 8) & 0xFF] ^ T[1][(two >> 16) & 0xFF] ^ T[0][two >> 24];
        p += 8;
        n -= 8;
    }
    return crc_bytewise(crc, p, n);
}

#if HAVE_HW
static uint32_t crc_hw(uint32_t crc, const uint8_t *p, size_t n) {
    while (n >= 8) {
        uint64_t w;
        memcpy(&w, p, 8);
        crc = __crc32d(crc, w);
        p += 8;
        n -= 8;
    }
    while (n--) crc = __crc32b(crc, *p++);
    return crc;
}
#endif

typedef uint32_t (*crc_fn)(uint32_t, const uint8_t *, size_t);
struct variant { const char *name; crc_fn fn; };
static struct variant VARIANTS[] = {
    {"c_bytewise", crc_bytewise},
    {"c_slice8", crc_slice8},
#if HAVE_HW
    {"c_hw", crc_hw},
#endif
};
#define NV (sizeof(VARIANTS) / sizeof(VARIANTS[0]))

static uint32_t crc_buf(crc_fn fn, const void *buf, size_t n) {
    return fn(0xFFFFFFFFu, buf, n) ^ 0xFFFFFFFFu;
}

static int crc_file(crc_fn fn, const char *path, uint8_t *buf, uint32_t *out, long *size) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    uint32_t crc = 0xFFFFFFFFu;
    size_t got;
    long total = 0;
    while ((got = fread(buf, 1, CHUNK, f)) > 0) {
        crc = fn(crc, buf, got);
        total += (long)got;
    }
    fclose(f);
    *out = crc ^ 0xFFFFFFFFu;
    *size = total;
    return 0;
}

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static int self_test(void) {
    const char *v = "123456789";
    for (size_t i = 0; i < NV; i++) {
        uint32_t c = crc_buf(VARIANTS[i].fn, v, 9);
        if (c != 0xCBF43926u) {
            fprintf(stderr, "LOI: %s cho %08x, can cbf43926\n", VARIANTS[i].name, c);
            return 0;
        }
    }
    /* đối chiếu các biến thể với nhau trên dữ liệu có độ dài lẻ */
    static uint8_t data[100003];
    for (size_t i = 0; i < sizeof data; i++) data[i] = (uint8_t)(i * 2654435761u >> 13);
    uint32_t ref = crc_buf(crc_bytewise, data, sizeof data);
    for (size_t i = 1; i < NV; i++)
        if (crc_buf(VARIANTS[i].fn, data, sizeof data) != ref) {
            fprintf(stderr, "LOI: %s khac c_bytewise\n", VARIANTS[i].name);
            return 0;
        }
    return 1;
}

static const char *base(const char *p) {
    const char *s = strrchr(p, '/');
    return s ? s + 1 : p;
}

int main(int argc, char **argv) {
    int repeats = 10, warmup = 1, crc_only = 0;
    const char *out = "results/benchmark_c.csv";
    int first = 1;
    for (; first < argc && argv[first][0] == '-'; first++) {
        if (!strcmp(argv[first], "--repeats") && first + 1 < argc) repeats = atoi(argv[++first]);
        else if (!strcmp(argv[first], "--out") && first + 1 < argc) out = argv[++first];
        else if (!strcmp(argv[first], "--crc")) crc_only = 1;
        else { fprintf(stderr, "tham so khong hop le: %s\n", argv[first]); return 2; }
    }
    if (first >= argc) {
        fprintf(stderr, "dung: %s [--repeats N] [--out FILE.csv] [--crc] FILE...\n", argv[0]);
        return 2;
    }
    make_tables();
    if (!self_test()) return 1;
    printf("Tu kiem tra: OK (%zu bien the%s)\n", NV, HAVE_HW ? ", co lenh CRC32 phan cung" : ", khong co c_hw");

    uint8_t *buf = malloc(CHUNK);
    if (!buf) return 1;
    FILE *csv = NULL;
    if (!crc_only) {
        csv = fopen(out, "w");
        if (!csv) { perror(out); return 1; }
        fprintf(csv, "method,file,size_bytes,run,seconds,throughput_mib_s,output_bits\n");
    }
    for (int a = first; a < argc; a++) {
        for (size_t i = 0; i < NV; i++) {
            uint32_t c;
            long size;
            if (crc_file(VARIANTS[i].fn, argv[a], buf, &c, &size) != 0) { perror(argv[a]); return 1; }
            if (crc_only) { printf("%-18s %-11s %08x\n", base(argv[a]), VARIANTS[i].name, c); continue; }
            /* lần gọi crc_file ở trên chính là lần làm nóng (không tính) */
            for (int w = 1; w < warmup; w++) crc_file(VARIANTS[i].fn, argv[a], buf, &c, &size);
            double sum = 0, sum2 = 0;
            for (int r = 1; r <= repeats; r++) {
                double t0 = now();
                crc_file(VARIANTS[i].fn, argv[a], buf, &c, &size);
                double t = now() - t0;
                sum += t;
                sum2 += t * t;
                fprintf(csv, "%s,%s,%ld,%d,%.9f,%.2f,32\n", VARIANTS[i].name, base(argv[a]), size, r, t,
                        size / 1048576.0 / t);
            }
            double mean = sum / repeats;
            double var = repeats > 1 ? (sum2 - repeats * mean * mean) / (repeats - 1) : 0;
            double sd = var > 0 ? sqrt(var) : 0;
            printf("%-18s %-11s %08x %10.3f ms  (CV %4.1f%%) %10.1f MiB/s\n", base(argv[a]), VARIANTS[i].name, c,
                   mean * 1000, mean > 0 ? sd / mean * 100 : 0, size / 1048576.0 / mean);
        }
    }
    if (csv) { fclose(csv); printf("Da ghi %s\n", out); }
    free(buf);
    return 0;
}