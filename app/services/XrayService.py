import math
import os
import posixpath
import threading
import uuid
from datetime import datetime
from urllib.parse import urlparse

import cloudinary.uploader
import cv2
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import requests
import torch
import torchvision
import torchxrayvision as xrv
from skimage.io import imread
from skimage.measure import find_contours
from werkzeug.utils import secure_filename

from app.models.BodyTarget import BodyTargetModel, get_pspnet
from app.models.Disease import DiseaseModel
from app.models.MedicalRecord import MedicalRecordModel
from app.models.Patient import PatientModel
from my_screener import my_screener
from my_yolo26 import my_yolo26
from my_yolov6 import my_yolov6

matplotlib.use('Agg')  # Sử dụng backend 'Agg' cho matplotlib

# Tiền xử lý chuẩn của torchxrayvision trước khi đưa ảnh vào PSPNet
SEG_TRANSFORM = torchvision.transforms.Compose([
    xrv.datasets.XRayCenterCrop(),
    xrv.datasets.XRayResizer(512)
])

# Màu đường viền cho từng bộ phận khi vẽ phân đoạn
CONTOUR_COLORS = ['red', 'red', 'blue', 'cyan', 'magenta', 'yellow', 'black', 'black',
                  'orange', 'purple', 'green', 'brown', 'gray', 'lime']

# /xray/proxy-image chỉ được tải ảnh từ các host này (ngoài ảnh tĩnh của chính server)
PROXY_ALLOWED_HOSTS = {'res.cloudinary.com'}

DEFAULT_PATIENT_IMG = 'https://res.cloudinary.com/dervs0fx5/image/upload/v1709054146/cl0hmsqdjl1lwnahek0i.png'

# Mỗi request tạo một service mới, nên model được nạp một lần cho cả tiến trình và dùng chung.
# Trọng số và danh sách lớp vẫn nằm trong app/controllers/ (weights/, data/vinbigdata.yaml).
_MODEL_LOCK = threading.Lock()
_MODELS = {}
_ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'controllers')
_CLASS_YAML = os.path.join(_ASSET_DIR, "data", "vinbigdata.yaml")


def xray_config():
    """Cấu hình luồng nhận diện, đọc từ .env mỗi lần gọi (mặc định = kiến trúc trên slide: B2 -> YOLO26).

    XRAY_DETECTOR          yolo26 | yolov6   bộ khoanh vùng (yolov6 = checkpoint cũ, giữ làm dự phòng)
    XRAY_SCREENER          on | off          bật/tắt bước sàng lọc EfficientNet-B2
    XRAY_SCREEN_THRESHOLD  0.5               ảnh có P(Finding) > ngưỡng mới đi tiếp vào bộ khoanh vùng
    XRAY_CONF              0.3               ngưỡng confidence mặc định khi upload (thanh trượt vẫn chỉnh được)
    """
    detector = os.getenv('XRAY_DETECTOR', 'yolo26').strip().lower()
    if detector not in ('yolo26', 'yolov6'):
        _warn_once(f"[xray] XRAY_DETECTOR={detector!r} không hợp lệ (yolo26 | yolov6), dùng yolo26")
        detector = 'yolo26'
    return {
        'detector': detector,
        'screener': _env_switch('XRAY_SCREENER', True),
        'screen_threshold': _env_fraction('XRAY_SCREEN_THRESHOLD', 0.5),
        'conf': _env_fraction('XRAY_CONF', 0.3),
    }


_WARNED = set()


def _warn_once(message):
    """In cảnh báo cấu hình một lần cho mỗi nội dung, tránh lặp ở mỗi request."""
    if message not in _WARNED:
        _WARNED.add(message)
        print(message)


def _env_switch(name, default):
    """Đọc công tắc on/off từ .env; giá trị lạ thì dùng mặc định và cảnh báo (không lặng lẽ bật/tắt)."""
    raw = os.getenv(name, '').strip().lower()
    if not raw:
        return default
    if raw in ('on', '1', 'true', 'yes'):
        return True
    if raw in ('off', '0', 'false', 'no'):
        return False
    _warn_once(f"[xray] {name}={raw!r} không hợp lệ (on | off), dùng mặc định {'on' if default else 'off'}")
    return default


def _env_fraction(name, default):
    """Đọc một ngưỡng trong khoảng (0, 1) từ .env; thiếu, sai định dạng, NaN hay ngoài khoảng thì dùng mặc định.

    Nhận cả dấu phẩy thập phân ("0,3"). Giá trị sai không được làm hỏng mọi request của /xray.
    """
    raw = os.getenv(name, '').strip()
    if not raw:
        return default
    try:
        value = float(raw.replace(',', '.'))
    except ValueError:
        value = float('nan')
    if not 0.0 < value < 1.0:   # NaN cũng không thoả điều kiện này
        _warn_once(f"[xray] {name}={raw!r} không hợp lệ (cần số trong khoảng 0–1), dùng mặc định {default}")
        return default
    return value


def _shared_model(key, build):
    """Nạp model một lần theo khoá rồi dùng chung cho mọi request."""
    with _MODEL_LOCK:
        if key not in _MODELS:
            _MODELS[key] = build()
            print(f"[xray] đã nạp model: {key}")
    return _MODELS[key]


def _log_config():
    """Ghi cấu hình luồng nhận diện lúc khởi động app (model được nạp ở request /xray đầu tiên)."""
    cfg = xray_config()
    print(f"[xray] cấu hình: detector={cfg['detector']}, screener={'on' if cfg['screener'] else 'off'}, "
          f"ngưỡng B2={cfg['screen_threshold']}, conf={cfg['conf']}")


def get_detector():
    """Bộ khoanh vùng (mô-đun 2) theo XRAY_DETECTOR: YOLO26-S (mặc định) hoặc YOLOv6-S cũ."""
    if xray_config()['detector'] == 'yolov6':
        return _shared_model('yolov6', lambda: my_yolov6(os.path.join(_ASSET_DIR, "weights", "best_ckpt.pt"), "cpu",
                                                         _CLASS_YAML, 640, True))
    return _shared_model('yolo26', lambda: my_yolo26(os.path.join(_ASSET_DIR, "weights", "yolo26s_best.pt"),
                                                     _CLASS_YAML, 640, "cpu"))


def get_screener():
    """Bộ sàng lọc EfficientNet-B2 (mô-đun 1), hoặc None khi XRAY_SCREENER=off."""
    if not xray_config()['screener']:
        return None
    return _shared_model('efficientnet_b2', lambda: my_screener(os.path.join(_ASSET_DIR, "weights", "efficientnet_b2.pt"),
                                                                "cpu"))


_log_config()


def safe_upload_name(filename):
    """Tên file an toàn cho ảnh upload: bỏ ký tự đường dẫn và thêm tiền tố ngẫu nhiên để không ghi đè nhau."""
    name = secure_filename(filename or '') or 'upload.png'
    return f"{uuid.uuid4().hex[:12]}_{name}"


def _save_result_thumbnail(path, frame):
    """Ghi ảnh có chú thích rồi thu nhỏ còn 330x330 tại cùng đường dẫn."""
    cv2.imwrite(path, frame)
    image_re = cv2.imread(path)
    cv2.imwrite(path, cv2.resize(image_re, (330, 330)))


def _detections(detection):
    """Gói kết quả infer() (7 phần tử) thành dict cho controller."""
    _, ndet, label_name, percentage, sick_name, sick_name_eng, colors = detection
    real_percentage = [round(float(p) * 100, 2) for p in percentage]
    return {
        'ndet': ndet,
        'label': label_name,
        'percentage': percentage,
        'sick_name': sick_name,
        'real_percentage': real_percentage,
        'zip_data': list(zip(sick_name, real_percentage, sick_name_eng, colors)),
    }


class XrayService:
    """Nghiệp vụ X-quang: sàng lọc B2 -> khoanh vùng, lưu hồ sơ, phân đoạn PSPNet. Không phụ thuộc request/session."""

    def __init__(self):
        self.disease = DiseaseModel()
        self.patient = PatientModel()
        self.medicalRecord = MedicalRecordModel()
        self.body_target = BodyTargetModel()
        self.PROCESSED_FOLDER = os.path.join('static', 'img', 'body_target')
        self.UPLOAD_FOLDER = os.path.join('static', 'img', 'ratio')
        self.PROCESSED_FOLDER_CONTOURS = os.path.join('static', 'img', 'contours')
        self.UPLOAD_FOLDER_CONTOURS = os.path.join('static', 'img', 'upload_contours')
        self.NEW_BODY_TARGET_FOLDER = os.path.join('static', 'img', 'new_body_target')
        # Các thư mục output bị gitignore (chỉ giữ .gitkeep): tự tạo nếu thiếu
        for folder in (self.PROCESSED_FOLDER, self.UPLOAD_FOLDER, self.PROCESSED_FOLDER_CONTOURS,
                       self.UPLOAD_FOLDER_CONTOURS, self.NEW_BODY_TARGET_FOLDER, self.body_target.PROCESSED_FOLDER):
            os.makedirs(folder, exist_ok=True)
        self.model = get_pspnet()

    def body_targets(self):
        return self.body_target.getAllBodyTarget()

    # ---------- Sàng lọc + khoanh vùng ----------

    @staticmethod
    def upload_paths(root_path, original_filename):
        """Tên file an toàn và hai đường dẫn lưu ảnh: ảnh gốc (static/img/) và ảnh kết quả (static/img/data/)."""
        filename = safe_upload_name(original_filename)
        static_folder_path = os.path.join(root_path, 'static')
        return {
            'filename': filename,
            'path_to_save': os.path.join(static_folder_path, 'img', filename),
            'path_to_save_local': os.path.join(static_folder_path, 'img', 'data', filename),
        }

    def analyze_upload(self, image, paths, progress):
        """Lưu ảnh upload, chạy B2 rồi (nếu B2 cho qua) chạy bộ khoanh vùng và đẩy ảnh kết quả lên Cloudinary.

        `progress` nhận các khoá phiên ngay khi chúng có giá trị (screen_prob, screen_pass, path_to_save_local,
        path_predict). Controller chép nó vào session kể cả khi bước sau ném lỗi, để thanh trượt và saveRecord
        thấy đúng trạng thái của lần upload dở dang.

        Trả về dict có 'status' là 'screened_normal' | 'detected' | 'flagged_no_box' | 'normal'.
        """
        image.save(paths['path_to_save'])

        frame = cv2.imread(paths['path_to_save'])
        if frame is None:
            raise ValueError('không đọc được ảnh')
        cfg = xray_config()
        result = {'conf': cfg['conf'], 'screen_threshold': cfg['screen_threshold'], 'screen_prob': None, 'ndet': 0}

        # Model nạp ở đây: thiếu file trọng số thì chỉ request này báo lỗi, các route khác không bị ảnh hưởng.
        screener = get_screener()
        detector = get_detector()

        # Mô-đun 1: sàng lọc. Ảnh No finding dừng ở đây, không chạy bộ khoanh vùng.
        if screener is not None:
            screen_prob = screener.predict_proba(frame)
            result['screen_prob'] = progress['screen_prob'] = screen_prob
            progress['screen_pass'] = screen_prob > cfg['screen_threshold']
            if not progress['screen_pass']:
                result['status'] = 'screened_normal'
                return result

        # Mô-đun 2: khoanh vùng
        detection = detector.infer(frame, conf_thres=cfg['conf'], iou_thres=0.4)
        frame, result['ndet'] = detection[0], detection[1]
        if result['ndet'] == 0:
            # Có B2: B2 nghi bất thường nhưng không có vùng nào vượt ngưỡng. Không có B2: như trước.
            result['status'] = 'flagged_no_box' if result['screen_prob'] is not None else 'normal'
            return result

        result.update(_detections(detection))
        result['disease_list'] = self.disease.getAllDisease()
        _save_result_thumbnail(paths['path_to_save_local'], frame)
        result['img_local'] = progress['path_to_save_local'] = '/static/img/data/' + paths['filename']

        res = cloudinary.uploader.upload(cv2.imencode('.png', frame)[1].tobytes())
        result['user_image'] = progress['path_predict'] = res['secure_url']
        result['status'] = 'detected'
        return result

    @staticmethod
    def parse_conf(raw):
        """Ngưỡng từ thanh trượt: phải là số hữu hạn, kẹp vào [0,01; 1] (conf = 0 làm detector trả tới 300 box)."""
        conf = float(raw)
        if not math.isfinite(conf):
            raise ValueError('ngưỡng không hợp lệ')
        return min(max(conf, 0.01), 1.0)

    def rerun_detection(self, conf, upload):
        """Chạy lại bộ khoanh vùng trên ảnh của lần upload trước với ngưỡng mới, dùng lại kết luận B2 của lần đó.

        `upload` là trạng thái phiên của lần upload: path_to_save, relative_path_to_save_local, image_name,
        screen_prob, screen_pass. Trả về dict có 'status'; nhánh có ảnh mới thì kèm 'img_local'.
        """
        cfg = xray_config()
        result = {'conf': conf, 'screen_threshold': cfg['screen_threshold'],
                  'screen_prob': upload.get('screen_prob') if cfg['screener'] else None, 'ndet': 0}
        if cfg['screener'] and not isinstance(upload.get('screen_pass'), bool):
            # Ảnh chưa có kết luận B2 (lần upload lỗi giữa chừng, hoặc session cũ): không được chạy
            # detector rồi báo "không phát hiện bất thường" cho một ảnh chưa sàng lọc.
            raise ValueError('ảnh chưa được sàng lọc, cần upload lại')
        if cfg['screener'] and upload.get('screen_pass') is False:
            # B2 đã kết luận No finding cho ảnh này: đổi ngưỡng của bộ khoanh vùng không đổi kết luận đó.
            result['status'] = 'screened_normal'
            return result

        path_to_save = upload.get('path_to_save')
        frame = cv2.imread(path_to_save) if path_to_save else None
        if frame is None:
            raise ValueError('không đọc được ảnh của lần upload')
        detection = get_detector().infer(frame, conf_thres=conf, iou_thres=0.4)
        frame, result['ndet'] = detection[0], detection[1]

        path_to_save_local = upload.get('relative_path_to_save_local')
        if result['ndet'] != 0:
            _save_result_thumbnail(path_to_save_local, frame)
            result.update(_detections(detection))
            result['status'] = 'detected'
        else:
            # Không còn box nào: ghi lại ảnh hiện tại (không có box) để giao diện không giữ
            # ảnh kết quả cũ của ngưỡng thấp hơn, gây mâu thuẫn với thông báo.
            cv2.imwrite(path_to_save_local, cv2.resize(frame, (330, 330)))
            result['status'] = 'flagged_no_box' if result['screen_prob'] is not None else 'normal'
        random_string = self.medicalRecord.generate_random_string(8)
        result['img_local'] = '/static/img/data/' + upload.get('image_name') + "?random_string=" + random_string
        return result

    # ---------- Ảnh cho nút Download ----------

    @staticmethod
    def resolve_proxy_image(url, request_host):
        """Quyết định nguồn ảnh cho /xray/proxy-image (chống SSRF).

        Trả về ('static', đường dẫn trong static/) | ('remote', bytes, mimetype) | ('error', thông điệp, mã HTTP).
        """
        parsed = urlparse(url)

        # Ảnh kết quả nằm trên chính server (/static/img/...): đọc thẳng từ đĩa, không gọi HTTP.
        # Chuẩn hóa đường dẫn để "img/../.." không thoát ra khỏi static/img.
        if parsed.netloc in ('', request_host) and parsed.path.startswith('/static/'):
            relative = posixpath.normpath(parsed.path[len('/static/'):])
            if not relative.startswith('img/'):
                return 'error', 'URL ảnh không được phép.', 400
            return 'static', relative

        if parsed.scheme == 'https' and parsed.hostname in PROXY_ALLOWED_HOSTS:
            try:
                response = requests.get(parsed.geturl(), timeout=10)
            except requests.RequestException:
                return 'error', 'Không tải được ảnh.', 502
            if response.status_code != 200:
                return 'error', 'Không tải được ảnh.', 502
            return 'remote', response.content, response.headers.get('Content-Type', 'image/jpeg')

        return 'error', 'URL ảnh không được phép.', 400

    # ---------- Lưu hồ sơ ----------

    def save_record(self, data, user_id, img_before, img_last):
        """Tạo bệnh nhân (nếu PID chưa có) và hồ sơ khám từ ảnh của lần upload. Trả về thông điệp cho client."""
        patient_id = self.patient.AUTO_PAT_ID()
        patient_name = data.get('name')
        patient_PID = data.get('PID')
        patient_age = data.get('age')
        patient_phone = data.get('phone')
        patient_gender = data.get('gender')
        patient_address = data.get('address')
        patient_dob = data.get('dob')
        patient_email = data.get('email')
        date_created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        medical_record_id = self.medicalRecord.AUTO_MDR_ID()
        medical_predict = data.get('predict')

        if not all([patient_name, patient_PID, patient_age, patient_phone, patient_gender, patient_address, patient_dob,
                    patient_email, medical_predict, img_before, img_last]):
            return 'Please fill out all fields !'

        patient = {
            'patient_id': patient_id,
            'name': patient_name,
            'age': patient_age,
            'img': DEFAULT_PATIENT_IMG,
            'phone': patient_phone,
            'PID': patient_PID,
            'gender': patient_gender,
            'address': patient_address,
            'date_created': date_created,
            'dob': patient_dob,
            'email': patient_email
        }

        medical_record = {
            'm_rec_id': medical_record_id,
            'patient_id': patient_id,
            'img_before': img_before,
            'img_last': img_last,
            'medical_predict': medical_predict,
            'percentage': '',
            'date_created': date_created,
            'doctor_predict': '',
            'user_id': user_id
        }

        if not self.patient.checkPatientIsContainByPID(patient_PID):
            if not self.patient.addPatient(patient):
                return 'Add Failed !'
        else:
            medical_record['patient_id'] = self.patient.getPatientByPID(patient_PID)['patient_id']

        if not self.medicalRecord.addMedicalRecord(medical_record):
            return 'Add Failed !'
        return 'Add Successfully !'

    # ---------- Phân đoạn cơ quan (torchxrayvision PSPNet) ----------

    def _segment(self, source):
        """Đọc ảnh (đường dẫn hoặc file upload), tiền xử lý và chạy PSPNet.

        Trả về (img, pred): img là tensor (1, 1, 512, 512) đã tiền xử lý,
        pred là mặt nạ 0/1 dạng numpy (1, 14, 512, 512).
        """
        img = imread(source)
        img = xrv.datasets.normalize(img, 255)
        if img.ndim == 2:          # ảnh xám -> (H, W, 1)
            img = img[:, :, None]
        if img.shape[2] == 4:      # bỏ kênh alpha
            img = img[:, :, :3]
        img = img.transpose((2, 0, 1))
        img = torch.from_numpy(SEG_TRANSFORM(img)).unsqueeze(0)

        with torch.no_grad():
            pred = torch.sigmoid(self.model(img)).numpy()
        pred[pred < 0.5] = 0
        pred[pred > 0.5] = 1
        return img, pred

    def _draw_body_target(self, source, selected_indices):
        """Vẽ đường viền các bộ phận được chọn, lưu PNG và trả về (filename, filepath)."""
        img, pred = self._segment(source)

        fig, ax = plt.subplots()
        ax.imshow(img[0, 0], cmap='gray')
        combined_mask = np.zeros_like(img[0, 0], dtype=np.uint8)

        for idx, i in enumerate(selected_indices[:len(CONTOUR_COLORS)]):
            combined_mask[pred[0, i] > 0] = idx + 1
            for contour in find_contours(combined_mask, level=idx + 0.1):
                ax.plot(contour[:, 1], contour[:, 0], linestyle='--', linewidth=1, color=CONTOUR_COLORS[idx])

        ax.axis('off')

        # Tạo tên file duy nhất bằng timestamp
        filename = f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}.png"
        filepath = os.path.join(self.PROCESSED_FOLDER, filename)
        plt.savefig(filepath)
        plt.close()
        return filename, filepath

    def _plot_costophrenic_angles(self, pred, draw_both_sides):
        """Vẽ góc sườn hoành hai bên phổi (mặt nạ 4 = phổi trái, 5 = phổi phải)."""
        combined_mask = np.zeros_like(pred[0, 0], dtype=np.uint8)
        for idx, i in enumerate([4, 5]):
            combined_mask[pred[0, i] > 0] = idx + 1
            for contour in find_contours(combined_mask, level=idx + 0.1):
                if i == 4:
                    corner = np.argmax(contour[:, 1] + contour[:, 0])  # góc dưới phải
                    text_dx, text_dy = -10, -10
                else:
                    corner = np.argmin(contour[:, 1] - contour[:, 0])  # góc dưới trái
                    text_dx, text_dy = 15, -12
                p1 = contour[corner]
                p2 = contour[(corner - 25) % len(contour)]
                p3 = contour[(corner + 25) % len(contour)]
                angle = self.body_target.calculate_angle(p1, p2, p3)
                if draw_both_sides:
                    plt.plot([p1[1], p2[1]], [p1[0], p2[0]], 'r-', linewidth=1)
                plt.plot([p1[1], p3[1]], [p1[0], p3[0]], 'r-', linewidth=1)
                mid_x, mid_y = (p1[1] + p3[1]) / 2, (p1[0] + p3[0]) / 2
                plt.text(mid_x + text_dx, mid_y + text_dy, f'{angle:.1f}°', color='r', fontsize=8, ha='center', va='center')

    def show_body_target(self, file, checkbox):
        """Vẽ các bộ phận được chọn (checkbox[0] = "0,4,5") và trả về tên file trong static/img/body_target/."""
        selected_indices = []
        if checkbox:
            selected_indices = [int(num_str) for num_str in checkbox[0].split(',') if num_str.isdigit()]
        filename, _ = self._draw_body_target(file, selected_indices)
        return filename

    def upload_ratio(self, file):
        """Lưu ảnh và tính tỉ lệ tim-lồng ngực; trả về đường dẫn ảnh kết quả."""
        file_path = os.path.join(self.UPLOAD_FOLDER, safe_upload_name(file.filename))
        file.save(file_path)
        return self.body_target.process_image(file_path)

    def upload_contours(self, file):
        """Lưu ảnh, vẽ góc sườn hoành; trả về URL ảnh kết quả."""
        filename = safe_upload_name(file.filename)
        filepath = os.path.join(self.UPLOAD_FOLDER_CONTOURS, filename)
        file.save(filepath)

        img, pred = self._segment(filepath)

        plt.figure(figsize=(12, 6))
        plt.subplot(1, 2, 2)
        plt.imshow(img[0, 0], cmap='gray')
        plt.axis('off')
        self._plot_costophrenic_angles(pred, draw_both_sides=False)

        plt.tight_layout()
        contour_filename = f'contour_{filename}'
        contour_filepath = os.path.join(self.PROCESSED_FOLDER_CONTOURS, contour_filename)
        plt.savefig(contour_filepath)
        plt.close()
        return f'/static/img/contours/{contour_filename}'

    def save_combine_upload(self, file):
        file.save(os.path.join(self.NEW_BODY_TARGET_FOLDER, safe_upload_name(file.filename)))

    def combine_body_target(self, file, raw_body_options, body_options, function_options):
        """Vẽ lần lượt: bộ phận được chọn, góc sườn hoành ('angle'), đường đo tim/cơ hoành ('ratio') và
        động mạch chủ/trung thất ('mediastinum'). Trả về đường dẫn ảnh cuối cùng ('' nếu không vẽ gì)."""
        choice = 0
        img_link_final = ''
        if raw_body_options:
            selected_indices = [int(num_str) for num_str in body_options if num_str.isdigit()]
            _, img_link_final = self._draw_body_target(file, selected_indices)

        if function_options:
            if 'angle' in function_options:
                img_link_final = self._draw_contours(img_link_final)
            if 'ratio' in function_options:
                choice = 1
            if 'mediastinum' in function_options:
                choice = 3 if choice == 1 else 2
            if choice != 0:
                img_link_final = self._draw_ratio(img_link_final, choice)
        return img_link_final

    def _draw_ratio(self, filepath, choice):
        img, pred = self._segment(filepath)
        img = img[0]  # (1, 512, 512): kênh 0 để vẽ

        # Đường kính lớn nhất (pixel) của mỗi vùng
        def measure_maximum_diameter(mask):
            max_diameter = 0
            for contour in find_contours(mask, level=0.5):
                diameter = contour[:, 0].max() - contour[:, 0].min()
                max_diameter = max(max_diameter, diameter)
            return max_diameter

        heart_mask = pred[0, 8]
        aorta_mask = pred[0, 9]
        diaphramatica_mask = pred[0, 10]
        media_mask = pred[0, 11]

        heart_max_diameter = measure_maximum_diameter(heart_mask)
        diaphramatica_max_diameter = measure_maximum_diameter(diaphramatica_mask)
        media_max_diameter = measure_maximum_diameter(media_mask)
        aorta_max_diameter = measure_maximum_diameter(aorta_mask)

        heart_contours = find_contours(heart_mask, level=0.5)
        diaphramatica_contours = find_contours(diaphramatica_mask, level=0.5)
        aorta_contours = find_contours(aorta_mask, level=0.5)
        media_contours = find_contours(media_mask, level=0.5)

        def y_center(contours):
            return (contours[0][:, 0].min() + contours[0][:, 0].max()) // 2

        plt.figure(figsize=(6, 6))
        plt.imshow(img[0], cmap='gray')

        # Vẽ đường đo ngang qua tâm của mỗi vùng
        def plot_contour_and_line(contours, max_diameter, color):
            y_c = y_center(contours)
            for contour in contours:
                intersection_points = np.array([point for point in contour if point[0] == y_c])
                if intersection_points.size > 0:
                    x_start = max(0, int(np.min(intersection_points[:, 1])))
                    x_end = min(img.shape[2], int(np.max(intersection_points[:, 1])))
                    plt.axhline(y=y_c, color=color, linestyle='--', linewidth=1, xmin=x_start / img.shape[2],
                                xmax=x_end / img.shape[2])
                    plt.plot([x_start, x_start], [y_c - 5, y_c + 5], color=color, linestyle='--', linewidth=1)
                    plt.plot([x_end, x_end], [y_c - 5, y_c + 5], color=color, linestyle='--', linewidth=1)
                    plt.text(x_start + (x_end - x_start) / 2, y_c - 10, f"{max_diameter} px", color=color,
                             fontsize=8, ha='center')

        if choice in (1, 3):  # tim và cơ hoành
            plot_contour_and_line(heart_contours, heart_max_diameter, 'r')
            plot_contour_and_line(diaphramatica_contours, diaphramatica_max_diameter, 'blue')
        if choice in (2, 3):  # động mạch chủ và trung thất
            plot_contour_and_line(aorta_contours, aorta_max_diameter, 'green')
            plot_contour_and_line(media_contours, media_max_diameter, 'purple')
        plt.axis('off')

        current_time = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        image_path = os.path.join(self.UPLOAD_FOLDER, f'{current_time}.png')
        plt.savefig(image_path)
        plt.close()
        return image_path

    def _draw_contours(self, filepath):
        img, pred = self._segment(filepath)

        plt.figure(figsize=(18, 9))
        plt.imshow(img[0].numpy().transpose((1, 2, 0)), cmap='gray')
        plt.title('Contours')
        plt.axis('off')
        self._plot_costophrenic_angles(pred, draw_both_sides=True)

        current_time = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        contour_filename = f'contour_{current_time}.png'
        contour_filepath = os.path.join(self.PROCESSED_FOLDER_CONTOURS, contour_filename)
        plt.savefig(contour_filepath)
        plt.close()
        return contour_filepath
