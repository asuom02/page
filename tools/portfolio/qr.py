# 포트폴리오 PDF용 QR 코드 생성: python3 tools/portfolio/qr.py
import qrcode, os
B = 'https://asuom02.github.io/page/'
L = {
  'site': B,
  'k': B + 'assets/works/01/video.mp4',
  'psa1': B + 'assets/works/04/ep01.mp4',
  'psa2': B + 'assets/works/04/ep02.mp4',
  'exh': B + 'assets/exhibition/',
  'pv5': B + 'assets/works/02/video.mp4',
  'sp': B + 'assets/works/03/shorts.mp4',
}
d = os.path.join(os.path.dirname(__file__), 'qr')
for k, u in L.items():
    q = qrcode.QRCode(border=2, box_size=12, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(u); q.make(fit=True)
    q.make_image(fill_color='black', back_color='white').save(f'{d}/{k}.png')
print('ok', len(L))
