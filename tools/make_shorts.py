#!/usr/bin/env python3
"""16:9 Spotify Wrapped 영상(assets/works/03/video.mp4)을 9:16 숏츠로 재구성.

원본 프레임에서 텍스트 블록과 그래픽 블록을 잘라 세로 캔버스에 위아래로 다시 배치한다.
타이밍과 오디오는 원본 그대로 유지한다.
사용법: python3 tools/make_shorts.py [출력경로]
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/works/03/video.mp4")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets/works/03/shorts.mp4")
W, H = 1080, 1920

# 장면 전환 시점(원본 리퀴드 전환 직후 프레임)
A, B, C, D, E, F, G = 0, 4.8, 8.933, 16.733, 19.967, 22.967, 28.133
END = 30

# (시작, 끝, crop x, y, w, h, 배율, 캔버스 x, y, 페더 상하좌우 px[, 밝기 키])
PIECES = [
    # HOOK: 로고 + PLAY
    (A, B, 240, 0, 1560, 1010, 1080 / 1560, 0, 520, (0, 90, 40, 40)),
    # 'Concept work' 표기는 정지 이미지로 별도 배치
    # BRIDGE: 2026 Wrapped 연말결산 (텍스트 위, 블록 그래픽 아래)
    (B, C, 1050, 180, 870, 880, 1.0, 105, 120, (40, 40, 50, 0)),
    (B, C, 0, 0, 1050, 1080, 0.9, 0, 948, (60, 0, 0, 60)),
    # PROOF: 텍스트 위, 휴대폰 아래
    (C, D, 1040, 230, 620, 420, 1.5, 150, 150, (20, 20, 20, 0), True),
    (C, D, 80, 30, 970, 1050, 1.0, 55, 790, (60, 60, 40, 110)),
    # ARCHIVE: 제목 + 커버 행렬 가운데 자르기
    (D, E, 420, 60, 1080, 940, 1.0, 0, 470, (40, 40, 90, 90)),
    # 2026 공개: 제목 두 줄 + 2026 그래픽
    (E, F, 60, 105, 692, 125, 0.9, 228, 560, (0, 0, 0, 0)),
    (E, F, 752, 105, 1108, 125, 0.9, 42, 690, (0, 0, 0, 0)),
    (E, F, 40, 290, 1840, 650, 1080 / 1840, 0, 860, (40, 40, 0, 0)),
    # CTA: 텍스트 위, 2027 카드 아래
    (F, G, 1040, 190, 860, 640, 1.0, 115, 130, (40, 40, 40, 0)),
    (F, G, 100, 90, 940, 850, 1.0, 70, 800, (0, 70, 0, 60)),
    # 엔드 로고
    (G, END, 160, 0, 1600, 1080, 1080 / 1600, 0, 596, (60, 60, 60, 60)),
]


def mask(path, w, h, feather):
    top, bottom, left, right = feather
    im = Image.new("L", (w, h), 255)
    px = im.load()
    for y in range(h):
        fy = 1.0
        if top and y < top:
            fy = y / top
        if bottom and y >= h - bottom:
            fy = min(fy, (h - 1 - y) / bottom)
        for x in range(w):
            f = fy
            if left and x < left:
                f = min(f, x / left)
            if right and x >= w - right:
                f = min(f, (w - 1 - x) / right)
            if f < 1.0:
                px[x, y] = int(255 * f * f * (3 - 2 * f))
    im.save(path)


def main():
    tmp = tempfile.mkdtemp(prefix="shorts_")
    inputs = ["-i", SRC]
    fc = []
    n = len(PIECES)
    fc.append(f"[0:v]split={n + 2}" + "".join(f"[s{i}]" for i in range(n + 2)))
    # 배경: 원본 왼쪽 위 모서리 색을 프레임마다 따라감(장면별로 미세하게 다름)
    fc.append(f"[s{n}]crop=8:8:2:2,scale={W}:{H}:flags=bilinear,setsar=1[bg0]")
    last = "bg0"
    for i, (t0, t1, cx, cy, cw, ch, sc, ox, oy, fe, *opt) in enumerate(PIECES):
        key = bool(opt and opt[0])
        sw, sh = round(cw * sc / 2) * 2, round(ch * sc / 2) * 2
        mp = os.path.join(tmp, f"m{i}.png")
        mask(mp, sw, sh, tuple(round(v) for v in fe))
        inputs += ["-loop", "1", "-framerate", "30", "-i", mp]
        fc.append(
            f"[s{i}]crop={cw}:{ch}:{cx}:{cy},scale={sw}:{sh}:flags=lanczos,format=rgba[c{i}];"
            f"[{i + 1}:v]format=gray,setsar=1[k{i}];"
            + (
                # 밝기 키: 글자 뒤로 겹친 어두운 원 그래픽을 지우고 밝은 글자만 남김
                f"[c{i}]split[c{i}a][c{i}b];[c{i}b]format=gray,lut='clip((val-45)*5,0,255)'[l{i}];"
                f"[k{i}][l{i}]blend=all_mode=multiply[kk{i}];[c{i}a][kk{i}]alphamerge[p{i}];"
                if key else f"[c{i}][k{i}]alphamerge[p{i}];"
            ) +
            f"[{last}][p{i}]overlay={ox}:{oy}:shortest=1:enable='between(t,{t0},{t1 - 0.001})'[o{i}]"
        )
        last = f"o{i}"
    # Concept work 표기: 1초 프레임에서 잘라 HOOK 구간 하단에 배치
    disc = os.path.join(tmp, "disc.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", SRC, "-vf",
                    "crop=400:36:1495:1030,scale=520:-2", "-frames:v", "1", disc], check=True)
    inputs += ["-i", disc]
    fc.append(f"[s{n + 1}]nullsink;[{n + 1}:v]format=rgba[disc];"
              f"[{last}][disc]overlay=(W-w)/2:1300:enable='lt(t,{B})'[out]")
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
           "-map", "[out]", "-map", "0:a", "-t", str(END),
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
           "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
    subprocess.run(cmd, check=True)
    print(OUT)


if __name__ == "__main__":
    main()
