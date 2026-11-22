"""Mô-đun 2 của hệ thống: YOLO26-S (Ultralytics) khoanh vùng 14 loại bất thường.

infer() trả về đúng tuple 7 phần tử như my_yolov6.infer(), nên XrayController và template dùng được cả hai.
YOLO26 là mô hình end-to-end (head one2one), không cần NMS: tham số iou_thres chỉ để giữ cùng chữ ký và bị bỏ qua.
"""
import math
import os
import threading

import cv2
import numpy as np
import yaml

import my_yolov6 as _v6

# Không cho Ultralytics tự gọi mạng (kiểm tra phiên bản, đồng bộ cài đặt) khi chạy trong web app.
os.environ.setdefault('YOLO_OFFLINE', '1')


class my_yolo26:
    def __init__(self, weights, yaml_path, img_size=640, device='cpu'):
        from ultralytics import YOLO
        self.model = YOLO(weights)
        self.img_size = img_size
        self.device = device
        # Một model dùng chung cho mọi request: predict() của Ultralytics giữ trạng thái trên chính đối tượng, và màu
        # box đọc từ biến toàn cục của my_yolov6 -> mỗi lần chỉ cho một request suy luận và vẽ.
        self._lock = threading.Lock()
        with open(yaml_path, encoding='utf-8') as f:
            self.class_names = yaml.safe_load(f)['names']

    def infer(self, source, conf_thres=0.3, iou_thres=None, max_det=300):
        with self._lock:
            return self._infer(source, conf_thres, max_det)

    def _infer(self, source, conf_thres, max_det):
        # Ảnh train là ảnh xám chép ra 3 kênh; ảnh upload có thể có màu, đưa về cùng dạng trước khi dự đoán.
        gray3 = cv2.cvtColor(cv2.cvtColor(source, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        result = self.model.predict(gray3, imgsz=self.img_size, conf=conf_thres, max_det=max_det,
                                    device=self.device, verbose=False)[0]
        boxes = result.boxes
        dets = sorted(zip(boxes.xyxy.cpu().numpy(), boxes.conf.cpu().numpy(), boxes.cls.cpu().numpy().astype(int)),
                      key=lambda d: float(d[1]))   # cùng thứ tự với my_yolov6 (điểm tăng dần)

        labels, percentage, sick_name, sick_name_eng, colors = [], [], [], [], []
        line_width = max(round(sum(source.shape) / 2 * 0.003), 2)
        for xyxy, conf, cls in dets:
            # Cắt (không làm tròn) về 2 chữ số, giống my_yolov6: 0.4988 hiện 0.49, không trông như vượt ngưỡng 0.5.
            conf_shown = math.floor(float(conf) * 100) / 100
            label = f'{self.class_names[cls]} {conf_shown:.2f}'
            _v6.my_yolov6.plot_box_and_label(source, line_width, xyxy, label, color=(255, 0, 0))
            labels.append(f'{self.class_names[cls]} ({_v6.LABELS_VN[cls]})  {conf_shown:.2f}')
            percentage.append(f'{float(conf):.4f}')
            sick_name.append(f'{self.class_names[cls]}')
            sick_name_eng.append(f'{_v6.LABELS_VN[cls]}')
            colors.append(_v6.color_global)
        return np.asarray(source), len(dets), labels, percentage, sick_name, sick_name_eng, colors
