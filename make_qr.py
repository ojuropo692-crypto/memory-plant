"""生成「记忆盆栽」公开链接的二维码 → docs/qr.png
运行：.venv\Scripts\python.exe make_qr.py
"""
from pathlib import Path

import qrcode

URL = "https://memory-plant-vyqm6rfid3gfbkdplov6ww.streamlit.app"
OUT = Path(__file__).parent / "docs" / "qr.png"

OUT.parent.mkdir(parents=True, exist_ok=True)   # docs/ 不存在就建

qr = qrcode.QRCode(
    version=None,          # 自动选最小的版本号（格子最少的那个）
    error_correction=qrcode.constants.ERROR_CORRECT_M,  # 中等容错：脏一点/遮一角也能扫出来
    box_size=12,           # 每个小方块 12 像素 → 打印到简历上也够清晰
    border=4,              # 四周留 4 格白边（QR 标准要求的"静区"，少了扫不出来）
)
qr.add_data(URL)
qr.make(fit=True)

img = qr.make_image(fill_color="black", back_color="white")
img.save(OUT)

print(f"✅ 已生成：{OUT}")
print(f"   指向：{URL}")