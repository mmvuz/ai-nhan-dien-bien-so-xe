import re

# =============================================
# BẢNG SỬA LỖI OCR
# =============================================
SAI_KY_TU_SO = {          # chữ bị đọc thành số
    'O': '0', 'I': '1', 'l': '1',
    'T': '1', 'Z': '2', 'S': '5', 'B': '8',
}

SO_SANG_CHU = {           # số bị đọc thành chữ (dùng cho vị trí PHẢI là chữ)
    '0': 'O', '1': 'I', '2': 'Z',
    '4': 'A', '5': 'S', '6': 'G',
    '8': 'B',
}

# =============================================
# TRÍCH XUẤT BIỂN SỐ KHỎI CHUỖI RÁC
# =============================================
def trich_bien_so(text_raw):
    text = text_raw.upper()
    patterns = [
        r'\d{2}[\s:\-][A-Z0-9]\d[\s\-]\d{3}[\.\-]\d{2}',  # 59:P1-664.80 / 60-B6-888.88
        r'\d{2}-[A-Z]{2}[\s-]\d{3}[\.\-]\d{2}',            # 18-AA 169.91
        r'\d{2}-[A-Z]\d[\s-]\d{3}[\.\-]\d{2}',             # 18-H3-333.43
        r'\d{2}[A-Z]{2}[\s-]\d{3}[\.\-]\d{2}',             # 18AA 169.91
        r'\d{2}[A-Z]-\d{3}\.\d{2}',                        # 30F-256.58
        r'\d{2}[A-Z]-\d{4,5}',                             # 51A-12345
        r'\d{2}-[A-Z0-9]{2}-\d{4,5}',                      # 18-H3-2726
        r'\d{2}[A-Z]\d{4,5}',                              # 51A12345
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            found = m.group(0).strip()
            print(f"  [Trích xuất]: '{found}'")
            return found
    return text_raw

# =============================================
# CHUẨN HÓA KÝ TỰ
# =============================================
def chuan_hoa_bien_so(text_raw):
    text = text_raw.strip().upper()
    text = re.sub(r'[\s:]+', '-', text)    # chỉ đổi space và : → không đổi .
    text = re.sub(r'-{2,}', '-', text)
    text = re.sub(r'[^A-Z0-9.\-]', '', text)
    return text

def sua_loi_so(s):
    """Sửa chữ→số cho chuỗi thuần số"""
    return ''.join(SAI_KY_TU_SO.get(c, c) for c in s)

def so_sang_chu(c):
    """Sửa số→chữ cho vị trí PHẢI là chữ cái"""
    return SO_SANG_CHU.get(c, c)

# =============================================
# PHỤC HỒI THEO VỊ TRÍ
# =============================================
def phuc_hoi_vi_tri(text):
    parts = text.split('-')

    if len(parts) == 1:
        # Không có dấu - → ô tô thiếu dấu: 67A15825
        p0 = parts[0]
        if len(p0) >= 3:
            so2  = sua_loi_so(p0[:2])
            chu  = so_sang_chu(p0[2])
            phau = p0[3:]
            # Thêm dấu . nếu đủ 5 số
            if len(phau) == 5:
                phau = phau[:3] + '.' + phau[3:]
            text = so2 + chu + '-' + phau

    elif len(parts) == 2:
        # Ô tô: [ddC] - [số.số] hoặc [ddC] - [số]
        p0 = parts[0]
        if len(p0) >= 3:
            so2  = sua_loi_so(p0[:2])
            chu  = so_sang_chu(p0[2])
            phau = sua_loi_so(p0[3:]) if len(p0) > 3 else ''
            p0   = so2 + chu + phau

        # Giữ nguyên dấu . trong phần số
        p1_sub = parts[1].split('.')
        p1 = '.'.join(sua_loi_so(x) for x in p1_sub)
        text = p0 + '-' + p1

    elif len(parts) == 3:
        # Xe máy: [dd] - [Cd/CC] - [số.số]
        p0 = sua_loi_so(parts[0])

        p1 = parts[1]
        if len(p1) >= 1:
            chu1 = so_sang_chu(p1[0])
            rest = p1[1:]
            p1   = chu1 + rest

        p2_sub = parts[2].split('.')
        p2 = '.'.join(sua_loi_so(x) for x in p2_sub)
        text = p0 + '-' + p1 + '-' + p2

    print(f"  [Phục hồi vị trí]: '{text}'")
    return text
# =============================================
# CHUẨN HÓA VỀ ĐÚNG FORMAT
# =============================================
def chuan_hoa_ve_dang_chuan(text):
    # Giữ nguyên dấu . trước khi xử lý
    has_dot = '.' in text
    clean = re.sub(r'[.\-]', '', text)

    # ── Ô TÔ TRƯỚC nếu có dấu . (ô tô 2 dòng rõ ràng) ──
    if has_dot:
        # Ô tô 2 dòng: 30F25658 hoặc 67A15825
        m = re.match(r'^(\d{2})([A-Z])(\d{5})$', clean)
        if m:
            so, chu, so_sau = m.groups()
            return f"{sua_loi_so(so)}{chu}-{so_sau[:3]}.{so_sau[3:]}", "ô tô 2 dòng"

    # ── XE MÁY (không có dấu . hoặc có dấu . ở dòng 2) ──

    # Xe máy 2 chữ 5 số
    m = re.match(r'^(\d{2})([A-Z]{2})(\d{5})$', clean)
    if m:
        so, chu, so_sau = m.groups()
        return f"{sua_loi_so(so)}-{chu}-{so_sau[:3]}.{so_sau[3:]}", "xe máy 2 chữ 5 số"

    # Xe máy 2 chữ 4 số
    m = re.match(r'^(\d{2})([A-Z]{2})(\d{4})$', clean)
    if m:
        so, chu, so_sau = m.groups()
        return f"{sua_loi_so(so)}-{chu}-{so_sau}", "xe máy 2 chữ 4 số"

    # Xe máy chữ+số 5 số
    m = re.match(r'^(\d{2})([A-Z])([A-Z0-9])(\d{5})$', clean)
    if m:
        so, chu, seri, so_sau = m.groups()
        # Chỉ nhận là xe máy nếu KHÔNG có dấu . trong text gốc
        # hoặc dấu . nằm ở phần cuối (dòng 2)
        if not has_dot or text.index('.') > 5:
            seri_sua = SAI_KY_TU_SO.get(seri, seri)
            return f"{sua_loi_so(so)}-{chu}{seri_sua}-{so_sau[:3]}.{so_sau[3:]}", "xe máy chữ+số 5 số"

    # Xe máy chữ+số 4 số
    m = re.match(r'^(\d{2})([A-Z])([A-Z0-9])(\d{4})$', clean)
    if m:
        so, chu, seri, so_sau = m.groups()
        if not has_dot:
            seri_sua = SAI_KY_TU_SO.get(seri, seri)
            return f"{sua_loi_so(so)}-{chu}{seri_sua}-{so_sau}", "xe máy chữ+số 4 số"

    # ── Ô TÔ (fallback) ──

    # Ô tô 5 số
    m = re.match(r'^(\d{2})([A-Z])(\d{5})$', clean)
    if m:
        so, chu, so_sau = m.groups()
        return f"{sua_loi_so(so)}{chu}-{so_sau[:3]}.{so_sau[3:]}", "ô tô 2 dòng"

    # Ô tô 4 số
    m = re.match(r'^(\d{2})([A-Z])(\d{4})$', clean)
    if m:
        so, chu, so_sau = m.groups()
        return f"{sua_loi_so(so)}{chu}-{so_sau}", "ô tô 1 dòng"

    return None, None
# =============================================
# HÀM TỔNG HỢP
# =============================================
def xu_ly_bien_so(text_raw):
    print(f"  OCR thô      : {text_raw}")

    # Bước 1: Trích biển số thật khỏi chuỗi rác
    text = trich_bien_so(text_raw)
    print(f"  Sau trích xuất: {text}")

    # Bước 2: Chuẩn hóa ký tự
    text = chuan_hoa_bien_so(text)
    print(f"  Sau chuẩn hóa: {text}")

    # Bước 3: Sửa 2 số đầu
    if len(text) >= 2:
        text = sua_loi_so(text[:2]) + text[2:]
    print(f"  Sau sửa số   : {text}")

    # Bước 4: Phục hồi chữ/số theo vị trí quy luật
    text = phuc_hoi_vi_tri(text)

    # Bước 5: Format về dạng chuẩn
    text_final, loai = chuan_hoa_ve_dang_chuan(text)

    if text_final:
        print(f"  Kết quả      : {text_final} ({loai}) ✓")
        return text_final, True
    else:
        print(f"  Kết quả      : Không hợp lệ ✗")
        return text, False

# =============================================
# TEST
# =============================================
if __name__ == "__main__":
    test_cases = [
        "30F-25658",              # ô tô 2 dòng
        "51A-1234",               # ô tô 1 dòng 4 số
        "18A12345",               # ô tô thiếu dấu
        "29AB22658",              # xe máy 2 chữ 5 số
        "88G133343",              # xe máy chữ+số 5 số
        "88GT33343",              # xe máy OCR nhầm T→1
        "18-H3-2726",             # xe máy 4 số
        "Vo Xt 18-AA 169.91",     # có chữ rác
        "59:P1-664.80",           # dấu : thay vì -
        "514138.83",              # OCR nhầm A→4 (51A-138.83)
        "60-86-888.88",           # OCR nhầm B→8 (60-B6-888.88)
        "XYZABC",                 # sai hoàn toàn
    ]

    print("=== TEST VALIDATE BIỂN SỐ ===\n")
    for test in test_cases:
        print(f"Input: {test}")
        ket_qua, hop_le = xu_ly_bien_so(test)
        print()