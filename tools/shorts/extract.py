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
    # 휴대폰 디스크: 8.9~16.8초. 원본 원은 중심 (637.5, 563), 반지름 508 (세 카드 공통)
    os.makedirs(f"{OUT}/disc", exist_ok=True)
    cx, cy, r = 637.5, 563.0, 508.0
    s = 1040
    x0, y0 = int(round(cx - s / 2)), int(round(cy - s / 2))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "8.9", "-t", "7.9", "-i", SRC,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1920, 3)
    yy, xx = np.mgrid[0:s, 0:s].astype(float)
    bg = np.array([12, 11, 16])

    def fit_circle(fr):
        """원 왼쪽 경계(자막이 없는 쪽)의 점들로 원을 맞춘다. 실패하면 기본값."""
        diff = np.abs(fr.astype(int) - bg).sum(2) > 6
        pts = []
        for y in range(140, 1000, 20):
            xs = np.where(diff[y, :640])[0]
            if len(xs):
                pts.append((xs[0], y))
        if len(pts) < 20:
            return cx, cy, r
        P = np.array(pts, float)
        A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
        b = (P ** 2).sum(1)
        (a, c, k), *_ = np.linalg.lstsq(A, b, rcond=None)
        rr = np.sqrt(k + a * a + c * c)
        res = np.abs(np.hypot(P[:, 0] - a, P[:, 1] - c) - rr).max()
        if res > 3 or abs(rr - r) > 40 or abs(a - cx) > 40 or abs(c - cy) > 40:
            return cx, cy, r
        return a, c, rr

    for i, fr in enumerate(frames):
        fx, fy, fr_r = fit_circle(fr)
        fr = fr.copy()
        # 원 오른쪽으로 들어온 원본 자막(x>=1050)은 같은 행의 원 안쪽 색(x=1040)으로 덮는다
        fr[:, 1050:] = fr[:, 1040:1041]
        pad = np.zeros((s, s, 3), np.uint8)
        ys, ye = max(0, y0), min(1080, y0 + s)
        pad[ys - y0:ye - y0] = fr[ys:ye, x0:x0 + s]
        dist = np.hypot(xx + x0 + 0.5 - fx, yy + y0 + 0.5 - fy)
        alpha = (np.clip(fr_r - 0.5 - dist + 0.5, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(np.dstack([pad, alpha]), "RGBA").save(f"{OUT}/disc/{i:04d}.png", compress_level=1)
    print("disc frames", len(frames))


if __name__ == "__main__":
    main()
