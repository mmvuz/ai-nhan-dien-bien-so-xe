# database.py
import pyodbc
from datetime import datetime

SERVER   = r"DESKTOP-GGT6QNU\CSDLPTNHOM5"
DATABASE = "bai_xe"

CONNECTION_STRING = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
    f"TrustServerCertificate=yes;"
)

def get_connection():
    return pyodbc.connect(CONNECTION_STRING)

# =============================================
# XE VÀO BÃI
# =============================================
def xe_vao(bien_so, loai_xe=1):
    conn = get_connection()
    cursor = conn.cursor()

    # Kiểm tra xe đã trong bãi chưa
    cursor.execute("""
        SELECT id FROM lich_su_vao_ra
        WHERE bien_so = ? AND trang_thai = 'trong_bai'
    """, bien_so)
    if cursor.fetchone():
        conn.close()
        return False, "Xe đang trong bãi rồi!"

    # Lấy loại xe từ bảng đăng ký nếu có
    cursor.execute("SELECT loai_xe FROM xe_dang_ky WHERE bien_so = ?", bien_so)
    row = cursor.fetchone()
    if row:
        loai_xe = row[0]

    thoi_gian_vao = datetime.now()
    cursor.execute("""
        INSERT INTO lich_su_vao_ra (bien_so, thoi_gian_vao, loai_xe)
        VALUES (?, ?, ?)
    """, bien_so, thoi_gian_vao, loai_xe)

    conn.commit()
    conn.close()
    return True, f"Xe {bien_so} vào lúc {thoi_gian_vao.strftime('%H:%M:%S')}"

# =============================================
# XE RA BÃI
# =============================================
def xe_ra(bien_so):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT l.id, l.thoi_gian_vao, p.phi_moi_gio
        FROM lich_su_vao_ra l
        JOIN phi_gui_xe p ON l.loai_xe = p.id_loai
        WHERE l.bien_so = ? AND l.trang_thai = 'trong_bai'
        ORDER BY l.id DESC
    """, bien_so)
    row = cursor.fetchone()

    if not row:
        conn.close()
        return False, "Không tìm thấy xe trong bãi!", 0

    thoi_gian_ra = datetime.now()
    so_gio = (thoi_gian_ra - row[1]).total_seconds() / 3600
    so_gio = max(so_gio, 0.5)  # tối thiểu 30 phút
    phi    = round(so_gio * row[2], 1)

    cursor.execute("""
        UPDATE lich_su_vao_ra
        SET thoi_gian_ra = ?, phi_thu = ?, trang_thai = 'da_ra'
        WHERE id = ?
    """, thoi_gian_ra, phi, row[0])

    conn.commit()
    conn.close()
    return True, f"Xe {bien_so} ra — phí: {phi}k", phi

# =============================================
# TRA CỨU XE
# =============================================
def tra_cuu_bien_so(bien_so):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT l.bien_so, l.thoi_gian_vao, p.ten_loai,
               p.phi_moi_gio, x.ten_chu, x.so_dien_thoai
        FROM lich_su_vao_ra l
        LEFT JOIN phi_gui_xe p ON l.loai_xe = p.id_loai
        LEFT JOIN xe_dang_ky x ON l.bien_so = x.bien_so
        WHERE l.bien_so = ? AND l.trang_thai = 'trong_bai'
    """, bien_so)
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "bien_so"      : row[0],
        "thoi_gian_vao": row[1],
        "ten_loai"     : row[2],
        "phi_moi_gio"  : row[3],
        "ten_chu"      : row[4],
        "so_dien_thoai": row[5],
    }

# =============================================
# DANH SÁCH XE TRONG BÃI
# =============================================
def lay_xe_trong_bai():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT l.bien_so, l.thoi_gian_vao, p.ten_loai,
               p.phi_moi_gio, x.ten_chu,
               ROUND(DATEDIFF(MINUTE, l.thoi_gian_vao, GETDATE()) / 60.0, 1) AS so_gio,
               ROUND(DATEDIFF(MINUTE, l.thoi_gian_vao, GETDATE()) / 60.0
                     * p.phi_moi_gio, 1) AS phi_tam_tinh
        FROM lich_su_vao_ra l
        LEFT JOIN phi_gui_xe p ON l.loai_xe = p.id_loai
        LEFT JOIN xe_dang_ky x ON l.bien_so = x.bien_so
        WHERE l.trang_thai = 'trong_bai'
        ORDER BY l.thoi_gian_vao DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "bien_so"      : r[0],
            "thoi_gian_vao": r[1],
            "ten_loai"     : r[2],
            "phi_moi_gio"  : r[3],
            "ten_chu"      : r[4],
            "so_gio"       : r[5],
            "phi_tam_tinh" : r[6],
        }
        for r in rows
    ]

# =============================================
# LỊCH SỬ VÀO/RA
# =============================================
def lay_lich_su(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT TOP (?) l.bien_so, l.thoi_gian_vao, l.thoi_gian_ra,
               l.phi_thu, l.trang_thai, p.ten_loai, x.ten_chu
        FROM lich_su_vao_ra l
        LEFT JOIN phi_gui_xe p ON l.loai_xe = p.id_loai
        LEFT JOIN xe_dang_ky x ON l.bien_so = x.bien_so
        ORDER BY l.id DESC
    """, limit)
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "bien_so"      : r[0],
            "thoi_gian_vao": r[1],
            "thoi_gian_ra" : r[2],
            "phi_thu"      : r[3],
            "trang_thai"   : r[4],
            "ten_loai"     : r[5],
            "ten_chu"      : r[6],
        }
        for r in rows
    ]

# =============================================
# DOANH THU HÔM NAY
# =============================================
def tong_doanh_thu_hom_nay():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT COALESCE(SUM(phi_thu), 0)
        FROM lich_su_vao_ra
        WHERE CAST(thoi_gian_ra AS DATE) = CAST(GETDATE() AS DATE)
        AND trang_thai = 'da_ra'
    """)
    row = cursor.fetchone()
    conn.close()
    return row[0]

# =============================================
# CHẠY THỬ
# =============================================
if __name__ == "__main__":
    print("=== TEST DATABASE ===\n")

    ok, msg = xe_vao("51A-12345", loai_xe=1)
    print(msg)

    info = tra_cuu_bien_so("51A-12345")
    print(f"Tra cứu: {info}")

    xe_trong_bai = lay_xe_trong_bai()
    print(f"Xe trong bãi: {len(xe_trong_bai)} xe")

    ok, msg, phi = xe_ra("51A-12345")
    print(msg)

    print(f"Doanh thu hôm nay: {tong_doanh_thu_hom_nay()}k")