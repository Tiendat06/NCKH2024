"""Mô-đun 1 của hệ thống: EfficientNet-B2 sàng lọc ảnh X-quang thành Finding / No finding.

Kiến trúc chép từ train/module1_classification/model.py (web app không import train/). Tên các thuộc tính
(backbone, pool, embed, dropout, fc) phải giữ nguyên vì chúng là tên khoá trong efficientnet_b2.pt.

    ĐẦU VÀO -> BACKBONE (EfficientNet-B2) -> ĐẶC TRƯNG (vector 512) -> PHÂN LỚP (Dropout + FC(2)) -> ĐẦU RA (softmax)
"""
import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision.models import efficientnet_b2

INPUT_SIZE = 260         # ảnh vào của B2 lúc train
TRAIN_IMAGE_SIZE = 512   # ảnh train là PNG 512x512 đổi từ DICOM; đi qua đúng cỡ này trước khi về 260
MEAN = np.array([0.485, 0.456, 0.406], np.float32)  # chuẩn hoá ImageNet, giống lúc train
STD = np.array([0.229, 0.224, 0.225], np.float32)


class EfficientNetB2Screener(nn.Module):
    """EfficientNet-B2 -> vector 512 -> Dropout -> FC(2); forward() trả về logit."""

    def __init__(self, feat_dim=512, dropout=0.3, num_classes=2):
        super().__init__()
        self.backbone = efficientnet_b2(weights=None).features   # trọng số nạp từ checkpoint, không tải ImageNet
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.embed = nn.Sequential(nn.Flatten(), nn.Linear(1408, feat_dim), nn.ReLU(inplace=True))
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(feat_dim, num_classes)

    def forward(self, x):
        return self.fc(self.dropout(self.embed(self.pool(self.backbone(x)))))


class my_screener:
    """Nạp efficientnet_b2.pt một lần; predict_proba(ảnh BGR) trả về P(Finding) trong [0, 1]."""

    def __init__(self, weights, device='cpu'):
        self.device = torch.device(device)
        checkpoint = torch.load(weights, map_location=self.device, weights_only=True)
        self.model = EfficientNetB2Screener().to(self.device).eval()
        self.model.load_state_dict(checkpoint['model'])

    @staticmethod
    def preprocess(frame_bgr):
        """Ảnh BGR bất kỳ -> xám -> 512 -> 260 -> chép 3 kênh -> chuẩn hoá ImageNet -> tensor [1, 3, 260, 260]."""
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY) if frame_bgr.ndim == 3 else frame_bgr
        gray = cv2.resize(gray, (TRAIN_IMAGE_SIZE, TRAIN_IMAGE_SIZE), interpolation=cv2.INTER_AREA)
        gray = cv2.resize(gray, (INPUT_SIZE, INPUT_SIZE), interpolation=cv2.INTER_AREA)
        x = np.repeat(gray[..., None], 3, axis=2).astype(np.float32) / 255.0
        x = (x - MEAN) / STD
        return torch.from_numpy(x.transpose(2, 0, 1))[None]

    @torch.no_grad()
    def predict_proba(self, frame_bgr):
        logits = self.model(self.preprocess(frame_bgr).to(self.device))
        return float(torch.softmax(logits, dim=1)[0, 1])
