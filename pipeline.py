import cv2
import easyocr
import numpy as np
from ultralytics import YOLO
from bien_so_utils import xu_ly_bien_so
from database import xe_vao, tra_cuu_bien_so

# =============================================
# KHỞI TẠO
# =============================================
model  = YOLO("best_bien_so_vn.pt")
reader = easyocr.Reader(['en'], gpu=False)

# =============================================
# HÀM TIỀN XỬ LÝ — MULTI STRATEGY
# =============================================
def tien_xu_ly_anh(img):
    """Thử 3 chiến lược xử lý, trả về list ảnh"""
    h, w = img.shape[:2]

    # Đảm bảo ảnh đủ lớn để OCR đọc
    if w < 400:
        scale = 400 / w
        img = cv2.resize(img, None, fx=scale, fy=scale,
                         interpolation=cv2.INTER_CUBIC)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    results = []

    # Chiến lược 1: CLAHE + Bilateral + Otsu (chuẩn)
    clahe1 = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    g1 = clahe1.apply(gray)
    g1 = cv2.bilateralFilter(g1, 11, 17, 17)
    _, t1 = cv2.threshold(g1, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if np.sum(t1 == 255) / t1.size < 0.5:
        t1 = cv2.bitwise_not(t1)
    results.append(t1)

    # Chiến lược 2: Adaptive threshold (tốt cho ảnh không đều sáng)
    g2 = cv2.bilateralFilter(gray, 11, 17, 17)
    t2 = cv2.adaptiveThreshold(g2, 255,
                                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY, 31, 10)
    if np.sum(t2 == 255) / t2.size < 0.5:
        t2 = cv2.bitwise_not(t2)
    results.append(t2)

    # Chiến lược 3: Tăng sáng mạnh + CLAHE mạnh (tốt cho ảnh tối)
    g3 = cv2.convertScaleAbs(gray, alpha=1.8, beta=40)
    clahe2 = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
    g3 = clahe2.apply(g3)
    _, t3 = cv2.threshold(g3, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if np.sum(t3 == 255) / t3.size < 0.5:
        t3 = cv2.bitwise_not(t3)
    results.append(t3)

    return results

def ocr_tot_nhat(anh_list):
    from bien_so_utils import trich_bien_so, chuan_hoa_bien_so, \
                               sua_loi_so, phuc_hoi_vi_tri, \
                               chuan_hoa_ve_dang_chuan

    candidates = []

    for idx, anh in enumerate(anh_list):
        ocr_results = reader.readtext(anh)
        if not ocr_results:
            continue
        conf  = max([c for (_, _, c) in ocr_results], default=0)
        texts = [t for (_, t, _) in ocr_results]
        text  = "-".join(texts) if len(texts) == 2 else " ".join(texts)
        print(f"  [Strategy {idx+1}] text={text} conf={conf:.1%}")
        candidates.append((text, conf, ocr_results))

    if not candidates:
        return [], "", 0

    best_text    = ""
    best_conf    = 0
    best_results = []
    best_score   = -1

    for text, conf, ocr_results in candidates:
        # Thử validate từng candidate
        trich = trich_bien_so(text)
        chuan = chuan_hoa_bien_so(trich)
        if len(chuan) >= 2:
            chuan = sua_loi_so(chuan[:2]) + chuan[2:]
        chuan = phuc_hoi_vi_tri(chuan)
        final, loai = chuan_hoa_ve_dang_chuan(chuan)

        hop_le = 1 if final else 0
        # Ưu tiên: hợp lệ (1000) > conf (0-100) > độ dài chuỗi trích
        score  = (hop_le * 1000) + (conf * 100) + len(trich)

        if score > best_score:
            best_score   = score
            best_conf    = conf
            best_text    = text
            best_results = ocr_results

    return best_results, best_text, best_conf

# =============================================
# XÁC ĐỊNH LOẠI XE TỪ BIỂN SỐ
# =============================================
def xac_dinh_loai_xe(bien_so):
    parts = bien_so.split('-')
    if len(parts) == 3 and len(parts[0]) == 2:
        return 1  # xe máy
    return 2      # ô tô

# =============================================
# HÀM PIPELINE CHÍNH
# =============================================
def nhan_dien_bien_so(img_path, conf_threshold=0.25, ghi_db=True):
    img = cv2.imread(img_path)
    if img is None:
        print(f"Không đọc được ảnh: {img_path}")
        return []

    ket_qua    = []
    detections = model(img, conf=conf_threshold, verbose=False)
    boxes      = detections[0].boxes

    print(f"YOLO phát hiện: {len(boxes)} biển số")
    if len(boxes) == 0:
        print("Không tìm thấy biển số trong ảnh")
        return []

    img_show = img.copy()

    for i, box in enumerate(boxes):
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        yolo_conf = float(box.conf[0])

        crop = img[y1:y2, x1:x2]
        if crop.size == 0:
            continue

        print(f"\n[Biển số #{i+1}] crop size: {crop.shape}")

        # Thử 3 chiến lược xử lý
        anh_list = tien_xu_ly_anh(crop)
        ocr_results, bien_so_raw, ocr_conf = ocr_tot_nhat(anh_list)

        if not ocr_results:
            print(f"  OCR không đọc được gì")
            continue

        bien_so_final, hop_le = xu_ly_bien_so(bien_so_raw)

        print(f"  YOLO conf    : {yolo_conf:.1%}")
        print(f"  OCR conf     : {ocr_conf:.1%}")
        print(f"  Biển số final: {bien_so_final}")
        print(f"  Hợp lệ       : {'Có' if hop_le else 'Không'}")

        db_msg  = ""
        db_info = None
        if hop_le and ghi_db:
            db_info = tra_cuu_bien_so(bien_so_final)
            if db_info:
                db_msg = f"Xe đang trong bãi từ {db_info['thoi_gian_vao'].strftime('%H:%M:%S')}"
                print(f"  DB           : {db_msg}")
            else:
                loai_xe    = xac_dinh_loai_xe(bien_so_final)
                ok, db_msg = xe_vao(bien_so_final, loai_xe=loai_xe)
                print(f"  DB           : {db_msg}")

        mau = (0, 255, 0) if hop_le else (0, 0, 255)
        cv2.rectangle(img_show, (x1, y1), (x2, y2), mau, 2)
        cv2.putText(img_show, bien_so_final,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, mau, 2)

        ket_qua.append({
            "bien_so_raw"  : bien_so_raw,
            "bien_so_final": bien_so_final,
            "hop_le"       : hop_le,
            "yolo_conf"    : yolo_conf,
            "ocr_conf"     : ocr_conf,
            "box"          : (x1, y1, x2, y2),
            "db_msg"       : db_msg,
            "db_info"      : db_info,
        })

    cv2.imwrite("pipeline_result.jpg", img_show)
    print("\nĐã lưu: pipeline_result.jpg")
    return ket_qua

# =============================================
# XỬ LÝ LỖI
# =============================================
def xu_ly_truong_hop_loi(ket_qua, img_path):
    if not ket_qua:
        print(f"[LỖI] Không detect được biển số: {img_path}")
        print(f"[GỢI Ý] Chụp lại ảnh rõ hơn hoặc nhập biển số thủ công")
        return None
    for item in ket_qua:
        if not item['hop_le']:
            print(f"[LỖI] OCR đọc sai: {item['bien_so_raw']}")
            print(f"[GỢI Ý] Kiểm tra lại ảnh hoặc nhập tay")
            return None
        if item['ocr_conf'] < 0.5:
            print(f"[CẢNH BÁO] Độ tin cậy thấp: {item['ocr_conf']:.1%}")
            print(f"[GỢI Ý] Xác nhận lại: {item['bien_so_final']}")
    return ket_qua

# =============================================
# CHẠY THỬ
# =============================================
if __name__ == "__main__":
    ket_qua = nhan_dien_bien_so("bien_so.jpg", ghi_db=True)
    ket_qua = xu_ly_truong_hop_loi(ket_qua, "bien_so.jpg")

    if ket_qua:
        print("\n=== TÓM TẮT ===")
        for item in ket_qua:
            print(f"Biển số      : {item['bien_so_final']}")
            print(f"Hợp lệ       : {'Có' if item['hop_le'] else 'Không'}")
            print(f"YOLO conf    : {item['yolo_conf']:.1%}")
            print(f"OCR conf     : {item['ocr_conf']:.1%}")
            print(f"Database     : {item['db_msg']}")