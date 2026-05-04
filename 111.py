# 需要安装 qrcode 库
# pip install qrcode[pil]

import qrcode

# 生成点餐页面的二维码
qr = qrcode.QRCode(version=1, box_size=10, border=5)
qr.add_data('http://localhost:8000')
qr.make(fit=True)

img = qr.make_image(fill_color='black', back_color='white')
img.save('qrcode.png')