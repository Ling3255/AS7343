import math, zlib, struct, colorsys, sys

def write_png(path, w, h, rows):
    raw = b''.join(b'\x00' + bytes(r) for r in rows)
    def chunk(t, d):
        c = t + d
        return struct.pack('>I', len(d)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)

def hue_rgb(angle_deg):
    r, g, b = colorsys.hsv_to_rgb((angle_deg % 360) / 360.0, 1.0, 1.0)
    return int(r * 255 + .5), int(g * 255 + .5), int(b * 255 + .5)

def gray_rgb(angle_deg):
    v = int((angle_deg % 360) / 360.0 * 255 + .5)   # 0°=黑，顺时针变亮，360°=白
    return v, v, v

N = 2048
c = (N - 1) / 2

def make(color, square_path, round_path):

    # 1) 方形全幅色环（和灰度图同样构图）：0° 在正上方，顺时针增加
    rows = []
    for y in range(N):
        row = []
        for x in range(N):
            a = math.degrees(math.atan2(x - c, c - y)) % 360   # 上=0°, 顺时针
            row += color(a)
        rows.append(row)
    write_png(square_path, N, N, rows)

    # 2) 圆形色环 + 外圈刻度（白底，每 10° 短刻度，每 30° 长刻度），中心留白定位孔
    R_out = N * 0.42      # 色环外半径
    R_in  = N * 0.10      # 中心留白半径
    T_in, T_short, T_long = N * 0.43, N * 0.455, N * 0.475
    rows = []
    for y in range(N):
        row = []
        for x in range(N):
            dx, dy = x - c, c - y
            r = math.hypot(dx, dy)
            a = math.degrees(math.atan2(dx, dy)) % 360
            if R_in <= r <= R_out:
                row += color(a)
            elif T_in <= r <= T_long:
                nearest = round(a / 10) * 10
                dist = abs(a - nearest) * math.pi / 180 * r      # 到刻度线的弧长(像素)
                long_tick = nearest % 30 == 0
                if dist < (3 if long_tick else 2) and r <= (T_long if long_tick else T_short):
                    row += (0, 0, 0)
                else:
                    row += (255, 255, 255)
            elif r < 6:                                          # 圆心十字点
                row += (0, 0, 0)
            else:
                row += (255, 255, 255)
        rows.append(row)
    write_png(round_path, N, N, rows)

D = '/Users/mac/hue_wheel/'
make(hue_rgb,  D + 'hue_wheel_square.png',  D + 'hue_wheel_round_ticks.png')
make(gray_rgb, D + 'gray_wheel_square.png', D + 'gray_wheel_round_ticks.png')
print('done')
