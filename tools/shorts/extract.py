#!/usr/bin/env python3
"""원본 16:9 영상에서 숏츠 재구성에 쓸 소스(로고, 커버, 휴대폰 디스크 프레임)를 뽑는다."""
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "assets/works/03/video.mp4")
OUT = os.path.join(HERE, ".build")


def frame(t):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", SRC, "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(p, np.uint8).reshape(1080, 1920, 3).copy()


def luma_key(arr, lo=28, gain=4.0):
    """어두운 배경을 투명하게: 가장 밝은 채널 기준 알파."""
    a = np.clip((arr.max(2).astype(float) - lo) * gain, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([arr, a]), "RGBA")


def main():
    os.makedirs(OUT, exist_ok=True)
    # 로고
    f = frame(3.0)
    luma_key(f[340:583, 346:590]).save(f"{OUT}/icon_spotify.png")
    f = frame(4.4)
    luma_key(f[340:583, 346:590]).save(f"{OUT}/icon_play.png")
    f = frame(29.5)
    luma_key(f[410:670, 580:1362]).save(f"{OUT}/logo_end.png")
    # 역대 커버 (연도, 시각, x, y, w, h)
    covers = [
        (2016, 17.4, 758, 400, 378, 376), (2017, 17.4, 1183, 455, 300, 300),
        (2018, 17.4, 1588, 465, 295, 295), (2019, 18.0, 1436, 465, 303, 292),
        (2020, 18.2, 845, 395, 420, 385), (2021, 18.3, 713, 392, 400, 395),
        (2022, 18.4, 713, 405, 356, 367), (2023, 19.4, 46, 468, 284, 290),
        (2024, 19.4, 426, 458, 298, 298), (2025, 19.4, 775, 396, 377, 377),
    ]
    cache = {}
    for y, t, x0, y0, w, h in covers:
        if t not in cache:
            cache[t] = frame(t)
        Image.fromarray(cache[t][y0:y0 + h, x0:x0 + w]).resize((560, 560), Image.LANCZOS).save(f"{OUT}/cover_{y}.jpg", quality=94)
    # 휴대폰: 8.9~16.8초. 뒤의 원은 shorts.html에서 벡터로 새로 그리고, 여기서는 휴대폰(그림자 포함)만 떼어낸다.
    # 원 색은 프레임마다 원 안쪽 빈 곳(200, 563)에서 뽑아 disc/colors.json에 저장한다.
    os.makedirs(f"{OUT}/disc", exist_ok=True)
    cx, cy, s = 637.5, 563.0, 1040
    x0, y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "8.9", "-t", "7.9", "-i", SRC,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1920, 3)
    colors = []
    bg = np.array([12, 11, 16], float)
    yy, xx = np.mgrid[0:s, 0:s].astype(float)
    dist = np.hypot(xx + x0 + 0.5 - cx, yy + y0 + 0.5 - cy)
    for i, fr in enumerate(frames):
        ref = fr[555:571, 192:208].reshape(-1, 3).mean(0)
        colors.append("#%02x%02x%02x" % tuple(int(round(v)) for v in ref))
        pad = np.zeros((s, s, 3), np.uint8)
        ys, ye = max(0, y0), min(1080, y0 + s)
        pad[ys - y0:ye - y0] = fr[ys:ye, x0:x0 + s]
        d = np.abs(pad.astype(float) - ref).sum(2)
        a = np.clip((d - 14) / 22, 0, 1)
        # 원 바깥(반지름 498 이상)은 배경색과도 비교해, 배경이면 투명하게
        db = np.abs(pad.astype(float) - bg).sum(2)
        outside = np.clip((dist - 498) / 6, 0, 1)
        a = np.minimum(a, 1 - outside * (1 - np.clip((db - 14) / 22, 0, 1)))
        a[:ys - y0] = 0; a[ye - y0:] = 0  # 화면 밖(패딩) 영역
        a[:, 1050 - x0:] = 0          # 오른쪽에 걸친 원본 자막 제거(휴대폰은 여기까지 오지 않음)
        a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
        Image.fromarray(np.dstack([pad, a]), "RGBA").save(f"{OUT}/disc/{i:04d}.png", compress_level=1)
    import json
    json.dump(colors, open(f"{OUT}/disc/colors.json", "w"))
    print("disc frames", len(frames))


if __name__ == "__main__":
    main()
