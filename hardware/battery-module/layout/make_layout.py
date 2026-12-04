S = 2.0                      # px per mm
MX, MY = 170, 150            # margins
N, T, W = 8, 72.0, 173.7     # cells, thickness (pitch), width
TS = 123.0                   # terminal spacing
BW = 158.0                   # board width
L = N * T
cy = MY + W * S / 2
def X(mm): return MX + mm * S
def Y(mm): return cy + mm * S     # mm from centre line
o = []
a = o.append
Wd, Ht = int(MX * 2 + L * S), int(MY + W * S + 250)
a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd}" height="{Ht}" viewBox="0 0 {Wd} {Ht}" font-family="Arial, Helvetica, sans-serif">')
a(f'<rect width="{Wd}" height="{Ht}" fill="#ffffff"/>')
a(f'<text x="{MX}" y="40" font-size="26" font-weight="bold" fill="#111">8-cell module board: concept layout (top view)</text>')
a(f'<text x="{MX}" y="68" font-size="17" fill="#444">EVE LF280K cells, 72 mm pitch. Concept only: confirm against the supplier\'s terminal drawing before manufacture.</text>')
# cells
for i in range(N):
    a(f'<rect x="{X(i*T)}" y="{Y(-W/2)}" width="{T*S}" height="{W*S}" fill="#dfe8f5" stroke="#5b7aa8" stroke-width="1.5"/>')
# board (ladder) with openings over vents
rung = 20.0
path = f'M{X(0)},{Y(-BW/2)} h{L*S} v{BW*S} h{-L*S} z '
for i in range(N):
    x0 = i*T + (rung/2 if i else 10); x1 = (i+1)*T - (rung/2 if i < N-1 else 10)
    path += f'M{X(x0)},{Y(-42)} h{(x1-x0)*S} v{84*S} h{-(x1-x0)*S} z '
a(f'<path d="{path}" fill="#2e8b57" fill-opacity="0.55" stroke="#1d5c39" stroke-width="2" fill-rule="evenodd"/>')
# vents
for i in range(N):
    xc = i*T + T/2
    a(f'<rect x="{X(xc-15.5)}" y="{Y(-9.5)}" width="{31*S}" height="{19*S}" rx="{9*S}" fill="#ffffff" stroke="#c0392b" stroke-width="2" stroke-dasharray="6 4"/>')
    a(f'<text x="{X(xc)}" y="{Y(1.5)+4}" font-size="13" text-anchor="middle" fill="#c0392b">vent</text>')
    a(f'<text x="{X(xc)}" y="{Y(28)}" font-size="16" text-anchor="middle" fill="#33507a" font-weight="bold">cell {i+1}</text>')
# bars
def bar(i0, i1, side, col="#d98a2b"):
    x0 = i0*T + T/2 - 13; x1 = i1*T + T/2 + 13
    a(f'<rect x="{X(x0)}" y="{Y(side*TS/2-12.5)}" width="{(x1-x0)*S}" height="{25*S}" rx="6" fill="{col}" stroke="#7a4a10" stroke-width="1.5"/>')
for i in (0, 2, 4, 6): bar(i, i+1, +1)      # side B
for i in (1, 3, 5): bar(i, i+1, -1)         # side A
# module terminal bars (side A, both ends) reaching to connectors
a(f'<rect x="{X(-38)}" y="{Y(-TS/2-12.5)}" width="{(38+T/2+13)*S}" height="{25*S}" rx="6" fill="#d98a2b" stroke="#7a4a10" stroke-width="1.5"/>')
a(f'<rect x="{X(L-T/2-13)}" y="{Y(-TS/2-12.5)}" width="{(38+T/2+13)*S}" height="{25*S}" rx="6" fill="#d98a2b" stroke="#7a4a10" stroke-width="1.5"/>')
# power connectors
a(f'<rect x="{X(-50)}" y="{Y(-TS/2-17)}" width="{24*S}" height="{34*S}" rx="5" fill="#e8501c" stroke="#7a2408" stroke-width="2"/>')
a(f'<text x="{X(-38)}" y="{Y(-TS/2)+7}" font-size="20" font-weight="bold" text-anchor="middle" fill="#fff">+</text>')
a(f'<rect x="{X(L+26)}" y="{Y(-TS/2-17)}" width="{24*S}" height="{34*S}" rx="5" fill="#222" stroke="#000" stroke-width="2"/>')
a(f'<text x="{X(L+38)}" y="{Y(-TS/2)+7}" font-size="22" font-weight="bold" text-anchor="middle" fill="#fff">−</text>')
# terminals with polarity
for i in range(N):
    xc = i*T + T/2
    topPlus = (i % 2 == 0)
    for side in (-1, +1):
        plus = topPlus if side == -1 else not topPlus
        a(f'<circle cx="{X(xc)}" cy="{Y(side*TS/2)}" r="{8*S}" fill="{"#c0392b" if plus else "#222"}" stroke="#fff" stroke-width="2"/>')
        a(f'<text x="{X(xc)}" y="{Y(side*TS/2)+7}" font-size="20" font-weight="bold" text-anchor="middle" fill="#fff">{"+" if plus else "−"}</text>')
    # reversed-cell LED
    a(f'<circle cx="{X(xc+24)}" cy="{Y(-TS/2+22)}" r="5" fill="#ff3b30" stroke="#7a0d08" stroke-width="1"/>')
# electronics blocks on side B rail / rungs
def block(xmm, ymm, wmm, hmm, label, fill="#1b2a41"):
    a(f'<rect x="{X(xmm)}" y="{Y(ymm)}" width="{wmm*S}" height="{hmm*S}" rx="4" fill="{fill}" stroke="#000" stroke-width="1"/>')
    a(f'<text x="{X(xmm+wmm/2)}" y="{Y(ymm+hmm/2)+5}" font-size="13" text-anchor="middle" fill="#fff">{label}</text>')
def vblock(xc, label, fill):
    a(f'<rect x="{X(xc-8)}" y="{Y(-34)}" width="{16*S}" height="{68*S}" rx="4" fill="{fill}" stroke="#000" stroke-width="1"/>')
    a(f'<text transform="translate({X(xc)+5},{Y(0)}) rotate(-90)" font-size="14" text-anchor="middle" fill="#fff">{label}</text>')
vblock(4*T, "monitor chip", "#1b2a41")
vblock(2*T, "data in", "#3355aa")
vblock(6*T, "data out", "#3355aa")
vblock(5*T, "status + gauge", "#555")
# dimensions
def hdim(x0, x1, ymm, label):
    y = Y(ymm)
    a(f'<line x1="{X(x0)}" y1="{y}" x2="{X(x1)}" y2="{y}" stroke="#111" stroke-width="1.5"/>')
    for x in (x0, x1): a(f'<line x1="{X(x)}" y1="{y-8}" x2="{X(x)}" y2="{y+8}" stroke="#111" stroke-width="1.5"/>')
    a(f'<text x="{(X(x0)+X(x1))/2}" y="{y-8}" font-size="17" text-anchor="middle" fill="#111">{label}</text>')
def vdim(xmm, y0, y1, label):
    x = X(xmm)
    a(f'<line x1="{x}" y1="{Y(y0)}" x2="{x}" y2="{Y(y1)}" stroke="#111" stroke-width="1.5"/>')
    for y in (y0, y1): a(f'<line x1="{x-8}" y1="{Y(y)}" x2="{x+8}" y2="{Y(y)}" stroke="#111" stroke-width="1.5"/>')
    a(f'<text transform="translate({x-10},{(Y(y0)+Y(y1))/2}) rotate(-90)" font-size="17" text-anchor="middle" fill="#111">{label}</text>')
hdim(0, L, -W/2-16, "576 mm (8 cells, before separators and end plates)")
hdim(3*T, 4*T, W/2+22, "72 mm pitch")
vdim(-62, -TS/2, TS/2, "123 mm")
vdim(L+68, -BW/2, BW/2, "board 158 mm")
a(f'<text x="{X(0)}" y="{Y(-W/2-34)}" font-size="15" fill="#1d5c39" font-weight="bold">Side A (top row)</text>')
a(f'<text x="{X(0)}" y="{Y(W/2+22)}" font-size="15" fill="#1d5c39" font-weight="bold">Side B (bottom row)</text>')
# legend
ly = MY + W*S + 75
items = [("#2e8b57", "Board (ladder shape, open over every vent)"), ("#d98a2b", "Link bars, floating, carry the current"),
         ("#c0392b", "Positive terminal"), ("#222", "Negative terminal"),
         ("#ff3b30", "Reversed-cell LED (one per cell)"), ("#e8501c", "Keyed power connectors (+ orange, − black)")]
for k, (c, t) in enumerate(items):
    lx = MX + (k % 2) * 560; yy = ly + (k // 2) * 34
    a(f'<rect x="{lx}" y="{yy-15}" width="26" height="18" rx="3" fill="{c}" stroke="#333"/>')
    a(f'<text x="{lx+36}" y="{yy}" font-size="17" fill="#222">{t}</text>')
a(f'<text x="{MX}" y="{ly+3*34+6}" font-size="15" fill="#555">Vent outline is approximate (about 31 × 19 mm at the centre of each cell, from the datasheet drawing).</text>')
a('</svg>')
open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'module-layout.svg'), 'w').write('\n'.join(o))
