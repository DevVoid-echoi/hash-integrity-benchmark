import zlib


def _crc_with_patch(prefix_crc, x, suffix):
    return zlib.crc32(suffix, zlib.crc32(x, prefix_crc))

def _solve_gf2(columns, rhs):
    rows = []
    for i in range(32):
        coeff = 0
        for k, col in enumerate(columns):
            if (col >> i) & 1:
                coeff |= 1 << k
        rows.append([coeff, (rhs >> i) & 1])
    pivot_row = 0
    pivots = []
    for k in range(32):
        r = next((j for j in range(pivot_row, 32) if (rows[j][0] >> k) & 1), None)
        if r is None:
            continue
        rows[pivot_row], rows[r] = rows[r], rows[pivot_row]
        for j in range(32):
            if j!= pivot_row and (rows[j][0] >> k) & 1:
                rows[j][0] ^= rows[pivot_row][0]
                rows[j][1] ^= rows[pivot_row][1]
        pivots.append(k)
        pivot_row += 1
    if pivot_row < 32:
        raise ValueError("Hệ phương trình suy biến, không giải được")
    x = 0
    for row, k in zip(rows, pivots):
        if row[1]:
            x |= 1 << k
    return x

def forge_patch(data: bytes, pos: int, target_crc: int) -> bytes:
    if not 0 <= pos <= len(data) - 4:
        raise ValueError("Cần 4 byte nằm hoàn toàn trong dữ liệu")
    prefix_crc = zlib.crc32(data[:pos])
    suffix = data[pos+4:]
    base = _crc_with_patch(prefix_crc, b"\0\0\0\0", suffix)
    columns = []
    for k in range(32):
        e = (1 << k).to_bytes(4, "little")
        columns.append(_crc_with_patch(prefix_crc, e, suffix) ^ base)
    x = _solve_gf2(columns, (target_crc ^ base) & 0xFFFFFFFF)
    return data[:pos] + x.to_bytes(4, "little") + suffix

def forge_append(data: bytes, target_crc: int) -> bytes:
    return forge_patch(data + b"\0\0\0\0", len(data), target_crc)