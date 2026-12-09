# 把色环 PNG 嵌入 A4 PDF（纯 Python，无第三方依赖）
import zlib, struct, math

MM = 72 / 25.4
PW, PH = 595.276, 841.890          # A4 (pt)

def png_idat(path):
    d = open(path, 'rb').read()
    pos, w, h, idat = 8, 0, 0, b''
    while pos < len(d):
        n = struct.unpack('>I', d[pos:pos+4])[0]; t = d[pos+4:pos+8]; body = d[pos+8:pos+8+n]
        if t == b'IHDR': w, h = struct.unpack('>II', body[:8])
        if t == b'IDAT': idat += body
        pos += 12 + n
    return w, h, idat

def text(x, y, s, size=10, center=False):
    if center: x -= len(s) * size * 0.556 / 2
    s = s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    return f'BT /F1 {size} Tf {x:.2f} {y:.2f} Td ({s}) Tj ET\n'

def scale_bar(x, y):
    L = 100 * MM
    s = f'0 0 0 RG 1 w {x:.2f} {y:.2f} m {x+L:.2f} {y:.2f} l S\n'
    for i in range(11):
        xx = x + i * 10 * MM; hh = 4 if i % 5 == 0 else 2
        s += f'{xx:.2f} {y:.2f} m {xx:.2f} {y+hh*MM:.2f} l S\n'
    s += text(x + L / 2, y - 12, 'Scale check: this bar must measure exactly 100 mm', 8, True)
    return s

pages = []

def round_page(title, img):
    D = 170 * MM; cx, cy = PW / 2, PH / 2 - 10
    c = text(PW/2, PH - 50, title, 16, True)
    c += text(PW/2, PH - 68, NOTE_ANGLE[img] + ' Short tick = 10 deg, long tick = 30 deg.', 9, True)
    c += text(PW/2, PH - 80, 'Print at 100% / Actual size (do NOT "fit to page"). Use matte paper.', 9, True)
    c += f'q {D:.2f} 0 0 {D:.2f} {cx-D/2:.2f} {cy-D/2:.2f} cm /Im0 Do Q\n'
    R = 0.475 * D + 6 * MM / 2 + 6
    for a in range(0, 360, 30):
        r = math.radians(a)
        c += text(cx + R * math.sin(r), cy + R * math.cos(r) - 3, str(a), 9, True)
    c += scale_bar(PW/2 - 50 * MM, 45)
    pages.append((c, img))

def square_page(title, img):
    S = 180 * MM; cx, cy = PW / 2, PH / 2 - 10
    c = text(PW/2, PH - 50, title, 16, True)
    c += text(PW/2, PH - 68, NOTE_ANGLE[img] + ' 180 x 180 mm.', 9, True)
    c += text(PW/2, PH - 80, 'Print at 100% / Actual size (do NOT "fit to page"). Use matte paper.', 9, True)
    c += f'q {S:.2f} 0 0 {S:.2f} {cx-S/2:.2f} {cy-S/2:.2f} cm /Im0 Do Q\n'
    c += scale_bar(PW/2 - 50 * MM, 45)
    pages.append((c, img))

D_ = '/Users/mac/hue_wheel/'
HUE = '0 deg = red at top, clockwise.'
GRAY = '0 deg = black at top, clockwise to white at 360 deg.'
NOTE_ANGLE = {D_ + 'hue_wheel_round_ticks.png': HUE, D_ + 'hue_wheel_square.png': HUE,
              D_ + 'gray_wheel_round_ticks.png': GRAY, D_ + 'gray_wheel_square.png': GRAY}

round_page('AS7343 Hue Wheel (with ticks)', D_ + 'hue_wheel_round_ticks.png')
square_page('AS7343 Hue Wheel (full square)', D_ + 'hue_wheel_square.png')
round_page('AS7343 Gray Wheel (with ticks)', D_ + 'gray_wheel_round_ticks.png')
square_page('AS7343 Gray Wheel (full square)', D_ + 'gray_wheel_square.png')

objs = []
def add(b): objs.append(b); return len(objs)

font = add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
pages_id = len(objs) + 1 + len(pages) * 3   # 预留 id
page_ids = []
for content, img in pages:
    w, h, idat = png_idat(img)
    im = add(f'<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB '
             f'/BitsPerComponent 8 /Filter /FlateDecode /DecodeParms << /Predictor 15 /Colors 3 '
             f'/BitsPerComponent 8 /Columns {w} >> /Length {len(idat)} >>\nstream\n'.encode() + idat + b'\nendstream')
    cs = zlib.compress(content.encode('latin-1'))
    ct = add(f'<< /Filter /FlateDecode /Length {len(cs)} >>\nstream\n'.encode() + cs + b'\nendstream')
    pg = add(f'<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {PW} {PH}] /Contents {ct} 0 R '
             f'/Resources << /Font << /F1 {font} 0 R >> /XObject << /Im0 {im} 0 R >> >> >>'.encode())
    page_ids.append(pg)
assert add(f'<< /Type /Pages /Kids [{" ".join(f"{p} 0 R" for p in page_ids)}] /Count {len(page_ids)} >>'.encode()) == pages_id
cat = add(f'<< /Type /Catalog /Pages {pages_id} 0 R >>'.encode())

out = b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'; offs = []
for i, o in enumerate(objs, 1):
    offs.append(len(out)); out += f'{i} 0 obj\n'.encode() + o + b'\nendobj\n'
x = len(out)
out += f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'.encode() + b''.join(f'{o:010d} 00000 n \n'.encode() for o in offs)
out += f'trailer\n<< /Size {len(objs)+1} /Root {cat} 0 R >>\nstartxref\n{x}\n%%EOF\n'.encode()
open('/Users/mac/hue_wheel/hue_wheel_A4.pdf', 'wb').write(out)
print('ok', len(out))
