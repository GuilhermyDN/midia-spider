"""
Gerador de imagens para Instagram — Wand (ImageMagick)
Efeitos: glow neon, gradientes, blur em camadas, compositing.
Otimizado: blur feito em canvas 1/3 e escalado para manter performance.
"""

import os, uuid, logging
from wand.image import Image
from wand.drawing import Drawing
from wand.color import Color

logger = logging.getLogger(__name__)
IMAGES_DIR = os.path.join(os.path.dirname(__file__), "static", "images")
os.makedirs(IMAGES_DIR, exist_ok=True)

S  = 1080   # canvas final
SS = 320    # canvas para efeitos de blur (1/3)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FL = "/usr/share/fonts/truetype/dejavu/DejaVuSans-ExtraLight.ttf"

PALETTES = [
    {"bg1": "#04020f", "bg2": "#1a0840", "acc": "#8b5cf6", "acc2": "#ec4899", "label": "purple"},
    {"bg1": "#020f06", "bg2": "#05280e", "acc": "#10b981", "acc2": "#06b6d4", "label": "green"},
    {"bg1": "#020810", "bg2": "#070f30", "acc": "#3b82f6", "acc2": "#8b5cf6", "label": "blue"},
    {"bg1": "#100402", "bg2": "#2c0c04", "acc": "#f97316", "acc2": "#ef4444", "label": "orange"},
    {"bg1": "#02090f", "bg2": "#041822", "acc": "#06b6d4", "acc2": "#3b82f6", "label": "cyan"},
]

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _rgba(hex_color, a=1.0):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return f"rgba({r},{g},{b},{a})"

def _glow_blob(cx_ratio, cy_ratio, r_ratio, color_hex, alpha=0.85, blur=28):
    """
    Cria um blob de glow em canvas pequeno (SS) e retorna imagem S×S.
    cx_ratio, cy_ratio, r_ratio: valores 0..1 relativos ao canvas S.
    """
    cx = int(cx_ratio * SS)
    cy = int(cy_ratio * SS)
    r  = int(r_ratio  * SS)

    blob = Image(width=SS, height=SS, background=Color("black"))
    with Drawing() as d:
        d.fill_color = Color(_rgba(color_hex, alpha))
        d.stroke_width = 0
        d.circle((cx, cy), (cx + r, cy))
        d(blob)
    blob.gaussian_blur(radius=blur, sigma=int(blur * 0.65))
    blob.resize(S, S)
    return blob   # caller deve fechar

def _glow_composite(canvas, cx_r, cy_r, r_r, color_hex, alpha=0.85, blur=28):
    b = _glow_blob(cx_r, cy_r, r_r, color_hex, alpha, blur)
    canvas.composite(operator="screen", left=0, top=0, image=b)
    b.close()

def _measure(text, font, size):
    with Image(width=2, height=2, background=Color("black")) as tmp:
        with Drawing() as d:
            d.font = font
            d.font_size = size
            m = d.get_font_metrics(tmp, text, False)
            return float(m.text_width), float(m.text_height)

def _wrap(text, font, size, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        tw, _ = _measure(test, font, size)
        if tw <= max_w:
            cur = test
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def _fit_text(text, font, max_w, sizes=(86, 72, 60, 50)):
    for sz in sizes:
        lines = _wrap(text, font, sz, max_w)
        if len(lines) <= 4:
            return lines, sz
    return _wrap(text, font, sizes[-1], max_w), sizes[-1]

def _text_cx(text, font, size):
    tw, _ = _measure(text, font, size)
    return (S - int(tw)) // 2

def _draw(canvas, text, font, size, x, y, color_hex, opacity=1.0):
    with Drawing() as d:
        d.font = font; d.font_size = size
        d.fill_color = Color(_rgba(color_hex, opacity))
        d.text(x, y, text)
        d(canvas)

def _draw_cx(canvas, text, font, size, y, color_hex, opacity=1.0):
    _draw(canvas, text, font, size, _text_cx(text, font, size), y, color_hex, opacity)

def _neon_line(canvas, x, y, text, font, size, glow_col, glow_blur=18, glow_alpha=0.9):
    """Texto com glow neon — glow em camada blur + texto branco nítido."""
    glow = Image(width=SS, height=SS, background=Color("black"))
    # normaliza coordenadas para SS
    sx = int(x * SS / S)
    sy = int(y * SS / S)
    sfont_size = int(size * SS / S)
    with Drawing() as d:
        d.font = font; d.font_size = sfont_size
        d.fill_color = Color(_rgba(glow_col, glow_alpha))
        d.text(sx, sy, text)
        d(glow)
    glow.gaussian_blur(radius=glow_blur, sigma=int(glow_blur * 0.65))
    glow.resize(S, S)
    canvas.composite(operator="screen", left=0, top=0, image=glow)
    glow.close()
    # sombra
    _draw(canvas, text, font, size, x+4, y+4, "#000000", 0.65)
    # texto branco
    _draw(canvas, text, font, size, x, y, "#ffffff", 1.0)

def _render_text_block(canvas, lines, font, size, start_y, lh, glow_col, margin=60):
    for i, line in enumerate(lines):
        lx = _text_cx(line, font, size)
        ly = start_y + i * lh
        _neon_line(canvas, lx, ly, line, font, size, glow_col)

def _pill(canvas, text, font, size, y, fill_hex, border_hex, pad_x=22, pad_y=14):
    tw, th = _measure(text, font, size)
    cx = S // 2
    x1 = int(cx - tw/2 - pad_x)
    y1 = y - int(th) - pad_y
    x2 = int(cx + tw/2 + pad_x)
    y2 = y + pad_y
    with Drawing() as d:
        d.fill_color = Color(_rgba(fill_hex, 0.15))
        d.stroke_color = Color(_rgba(border_hex, 0.5))
        d.stroke_width = 1
        d.rectangle(left=x1, top=y1, right=x2, bottom=y2, xradius=22, yradius=22)
        d(canvas)
    _draw_cx(canvas, text, font, size, y, "#ffffff", 0.85)

def _hbar(canvas, y1, y2, color_hex, opacity=1.0):
    with Drawing() as d:
        d.fill_color = Color(_rgba(color_hex, opacity))
        d.rectangle(left=0, top=y1, right=S, bottom=y2)
        d(canvas)

def _vbar(canvas, x1, x2, color_hex, opacity=1.0):
    with Drawing() as d:
        d.fill_color = Color(_rgba(color_hex, opacity))
        d.rectangle(left=x1, top=0, right=x2, bottom=S)
        d(canvas)

def _dot(canvas, cx, cy, r, color_hex, opacity=1.0):
    with Drawing() as d:
        d.fill_color = Color(_rgba(color_hex, opacity))
        d.stroke_width = 0
        d.circle((cx, cy), (cx + r, cy))
        d(canvas)

def _line(canvas, p1, p2, color_hex, width=2, opacity=0.5):
    with Drawing() as d:
        d.stroke_color = Color(_rgba(color_hex, opacity))
        d.stroke_width = width
        d.fill_color = Color("transparent")
        d.line(p1, p2)
        d(canvas)


# ════════════════════════════════════════════════════════════════════════
# LAYOUT 1 — NEON STATEMENT
# Cyberpunk / dark mode premium — glow intenso, frase de impacto gigante
# ════════════════════════════════════════════════════════════════════════
def _layout_neon(hook, category, account, pal):
    canvas = Image(width=S, height=S, background=Color(pal["bg1"]))
    grad = Image(width=S, height=S, pseudo=f"radial-gradient:{pal['bg2']}-{pal['bg1']}")
    canvas.composite(operator="over", left=0, top=0, image=grad); grad.close()

    # Blobs de glow
    _glow_composite(canvas, 0.5,  0.5,  0.38, pal["acc"],  alpha=0.70, blur=30)
    _glow_composite(canvas, 0.05, 0.92, 0.28, pal["acc2"], alpha=0.75, blur=28)
    _glow_composite(canvas, 0.93, 0.08, 0.24, pal["acc"],  alpha=0.55, blur=26)

    # Linhas diagonais sutis
    for i in range(-3, 7):
        _line(canvas, (i*200-100, 0), (i*200+S-100, S), pal["acc"], width=1, opacity=0.08)

    # Barra topo + destaque
    _hbar(canvas, 0, 5, pal["acc"], 1.0)
    _hbar(canvas, 0, 5, pal["acc2"], 1.0); _hbar(canvas, 0, 5, "#000000", 0.0)
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc2"], 1.0))
        d.rectangle(left=0, top=0, right=80, bottom=5)
        d(canvas)

    # Categoria pill
    _pill(canvas, f"◆  {category.upper()}  ◆", FR, 26, 82, pal["acc"], pal["acc"])

    # Texto principal neon
    lines, sz = _fit_text(hook, FB, S - 110, sizes=(86, 72, 60, 50))
    _, lh_raw = _measure("Ag", FB, sz)
    lh = int(lh_raw * 1.32)
    total_h = len(lines) * lh
    start_y = (S - total_h) // 2 + int(lh_raw) - 30

    _render_text_block(canvas, lines, FB, sz, start_y, lh, pal["acc"])

    # Separador
    sep_y = start_y + total_h + 32
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc"], 0.85))
        d.rectangle(left=S//2-110, top=sep_y, right=S//2+110, bottom=sep_y+3)
        d(canvas)
    _dot(canvas, S//2, sep_y+1, 7, pal["acc2"], 1.0)

    # Handle
    _draw_cx(canvas, account, FL, 28, S - 50, "#ffffff", 0.38)

    # Borda
    with Drawing() as d:
        d.fill_color = Color("transparent")
        d.stroke_color = Color(_rgba(pal["acc"], 0.28))
        d.stroke_width = 2
        d.rectangle(left=0, top=0, right=S-1, bottom=S-1)
        d(canvas)

    return canvas


# ════════════════════════════════════════════════════════════════════════
# LAYOUT 2 — GRADIENT MESH DARK
# Fundo com múltiplos blobs coloridos criando um mesh gradient luxuoso.
# Card semi-transparente no centro. Estética: Figma / design tool premium
# ════════════════════════════════════════════════════════════════════════
def _layout_mesh(hook, category, account, pal):
    canvas = Image(width=S, height=S, background=Color(pal["bg1"]))

    # Mesh de blobs coloridos nos cantos e centro
    _glow_composite(canvas, 0.1,  0.12, 0.45, pal["acc"],  alpha=0.80, blur=32)
    _glow_composite(canvas, 0.88, 0.85, 0.42, pal["acc2"], alpha=0.80, blur=32)
    _glow_composite(canvas, 0.5,  0.5,  0.28, pal["acc"],  alpha=0.40, blur=30)
    _glow_composite(canvas, 0.85, 0.12, 0.30, pal["acc2"], alpha=0.55, blur=28)
    _glow_composite(canvas, 0.10, 0.88, 0.30, pal["acc2"], alpha=0.55, blur=28)

    # ── Card central glass ──
    cm = 72  # card margin
    # Overlay escuro arredondado
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["bg1"], 0.72))
        d.stroke_color = Color(_rgba(pal["acc"], 0.30))
        d.stroke_width = 1
        d.rectangle(left=cm, top=cm, right=S-cm, bottom=S-cm, xradius=28, yradius=28)
        d(canvas)

    # Borda glass brilhante no topo do card
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc"], 0.55))
        d.rectangle(left=cm, top=cm, right=S-cm, bottom=cm+3, xradius=28, yradius=0)
        d(canvas)

    # Categoria
    _draw_cx(canvas, f"◇  {category.upper()}  ◇", FR, 25, cm+70, pal["acc"], 0.9)

    # Linha separadora fina
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc"], 0.30))
        d.rectangle(left=S//2-90, top=cm+82, right=S//2+90, bottom=cm+84)
        d(canvas)

    # Texto principal
    lines, sz = _fit_text(hook, FB, S - 2*cm - 80, sizes=(80, 68, 56, 46))
    _, lh_raw = _measure("Ag", FB, sz)
    lh = int(lh_raw * 1.30)
    total_h = len(lines) * lh
    content_top  = cm + 100
    content_bot  = S - cm - 100
    start_y = content_top + ((content_bot - content_top) - total_h) // 2 + int(lh_raw)

    _render_text_block(canvas, lines, FB, sz, start_y, lh, pal["acc"])

    # 3 dots
    dot_y = start_y + total_h + 36
    for di, col in enumerate([pal["acc"], pal["acc2"], pal["acc"]]):
        dcx = S//2 + (di-1)*32
        r_d = 8 if di==1 else 5
        a_d = 1.0 if di==1 else 0.55
        _dot(canvas, dcx, dot_y, r_d, col, a_d)

    # Handle
    _draw_cx(canvas, account, FL, 27, S - cm - 40, "#ffffff", 0.38)

    return canvas


# ════════════════════════════════════════════════════════════════════════
# LAYOUT 3 — SPLIT VERTICAL
# Coluna colorida na esquerda com gradiente, área escura na direita.
# Texto alinhado à esquerda. Estética: editorial / magazine / Spotify
# ════════════════════════════════════════════════════════════════════════
def _layout_split(hook, category, account, pal):
    canvas = Image(width=S, height=S, background=Color(pal["bg1"]))

    # Fundo base gradiente
    grad = Image(width=S, height=S, pseudo=f"gradient:{pal['bg1']}-{pal['bg2']}")
    canvas.composite(operator="over", left=0, top=0, image=grad); grad.close()

    # ── Coluna esquerda colorida ──
    col_w = 290
    col_grad = Image(width=col_w, height=S, pseudo=f"gradient:{pal['acc']}-{pal['acc2']}")
    canvas.composite(operator="over", left=0, top=0, image=col_grad)
    col_grad.close()

    # Overlay escuro na coluna pra contrastar
    with Drawing() as d:
        d.fill_color = Color("rgba(0,0,0,0.48)")
        d.rectangle(left=0, top=0, right=col_w, bottom=S)
        d(canvas)

    # Linha divisória brilhante
    glow_div = Image(width=SS, height=SS, background=Color("black"))
    cw_s = int(col_w * SS / S)
    with Drawing() as d:
        d.stroke_color = Color(_rgba(pal["acc"], 1.0))
        d.stroke_width = 4
        d.line((cw_s, 0), (cw_s, SS))
        d(glow_div)
    glow_div.gaussian_blur(radius=18, sigma=12)
    glow_div.resize(S, S)
    canvas.composite(operator="screen", left=0, top=0, image=glow_div)
    glow_div.close()
    _vbar(canvas, col_w-1, col_w+2, pal["acc"], 0.9)

    # Glow no conteúdo direito
    _glow_composite(canvas, 0.75, 0.5, 0.38, pal["acc"], alpha=0.35, blur=28)

    # ── Texto categoria rotacionado na coluna ──
    cat_str = category.upper()
    cat_tw, _ = _measure(cat_str, FR, 27)
    rot_w, rot_h = int(cat_tw)+20, 46
    txt_img = Image(width=rot_w, height=rot_h, background=Color("transparent"))
    with Drawing() as d:
        d.font = FR; d.font_size = 27
        d.fill_color = Color("rgba(255,255,255,0.65)")
        d.text(0, 34, cat_str)
        d(txt_img)
    txt_img.rotate(270)
    canvas.composite(operator="over", left=(col_w-txt_img.width)//2, top=(S-txt_img.height)//2, image=txt_img)
    txt_img.close()

    # Barra vertical accent
    _vbar(canvas, 0, 5, pal["acc2"], 1.0)
    _vbar(canvas, 0, 5, pal["acc"], 1.0)
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc2"], 1.0))
        d.rectangle(left=0, top=0, right=5, bottom=S//3)
        d(canvas)

    # ── Texto principal (área direita) ──
    ml = col_w + 52
    max_tw = S - ml - 50

    lines, sz = _fit_text(hook, FB, max_tw, sizes=(78, 65, 54, 44))
    _, lh_raw = _measure("Ag", FB, sz)
    lh = int(lh_raw * 1.30)
    total_h = len(lines) * lh
    start_y = (S - total_h) // 2 + int(lh_raw) - 20

    for i, line in enumerate(lines):
        ly = start_y + i * lh
        _neon_line(canvas, ml, ly, line, FB, sz, pal["acc"])

    # Underline accent
    ul_y = start_y + total_h + 26
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc"], 1.0))
        d.rectangle(left=ml, top=ul_y, right=ml+88, bottom=ul_y+4)
        d(canvas)
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc2"], 0.8))
        d.rectangle(left=ml+98, top=ul_y, right=ml+122, bottom=ul_y+4)
        d(canvas)

    # Handle
    _draw_cx(canvas, account, FL, 27, S-52, "#ffffff", 0.38)

    return canvas


# ════════════════════════════════════════════════════════════════════════
# LAYOUT 4 — HEADLINE DARK
# Header bar editorial no topo com gradiente forte. Corpo limpo e bold.
# Estética: TechCrunch / The Verge / Wired
# ════════════════════════════════════════════════════════════════════════
def _layout_headline(hook, category, account, pal):
    canvas = Image(width=S, height=S, background=Color(pal["bg1"]))

    # Gradiente de fundo sutil
    grad = Image(width=S, height=S, pseudo=f"radial-gradient:{pal['bg2']}-{pal['bg1']}")
    canvas.composite(operator="over", left=0, top=0, image=grad); grad.close()

    # ── Header bar ──
    hh = 230
    hbar = Image(width=S, height=hh, pseudo=f"gradient:{pal['acc']}-{pal['acc2']}")
    canvas.composite(operator="over", left=0, top=0, image=hbar); hbar.close()
    with Drawing() as d:
        d.fill_color = Color("rgba(0,0,0,0.42)")
        d.rectangle(left=0, top=0, right=S, bottom=hh)
        d(canvas)

    # Glow na linha do header
    glow_h = Image(width=SS, height=SS, background=Color("black"))
    hhS = int(hh * SS / S)
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc"], 1.0))
        d.rectangle(left=0, top=hhS-2, right=SS, bottom=hhS+2)
        d(glow_h)
    glow_h.gaussian_blur(radius=18, sigma=11)
    glow_h.resize(S, S)
    canvas.composite(operator="screen", left=0, top=0, image=glow_h); glow_h.close()

    _hbar(canvas, hh,   hh+5, pal["acc"],  1.0)
    _hbar(canvas, hh+5, hh+9, pal["acc2"], 1.0)

    # Texto categoria no header
    _, cat_h = _measure(category.upper(), FB, 42)
    cat_y = (hh + int(cat_h)) // 2 + 6
    _neon_line(canvas, _text_cx(category.upper(), FB, 42), cat_y, category.upper(), FB, 42, pal["acc2"])

    # Glow no corpo
    _glow_composite(canvas, 0.5, 0.65, 0.42, pal["acc"], alpha=0.32, blur=30)
    _glow_composite(canvas, 0.1, 0.9,  0.22, pal["acc2"], alpha=0.38, blur=26)

    # ── Texto principal ──
    m = 68
    lines, sz = _fit_text(hook, FB, S - 2*m, sizes=(78, 65, 54, 44))
    _, lh_raw = _measure("Ag", FB, sz)
    lh = int(lh_raw * 1.30)
    total_h = len(lines) * lh
    ct = hh + 26
    cb = S - 110
    start_y = ct + ((cb - ct) - total_h) // 2 + int(lh_raw)

    _render_text_block(canvas, lines, FB, sz, start_y, lh, pal["acc"])

    # Rodapé
    with Drawing() as d:
        d.fill_color = Color(_rgba(pal["acc"], 0.22))
        d.rectangle(left=m, top=S-88, right=S-m, bottom=S-86)
        d(canvas)
    _draw_cx(canvas, account, FL, 28, S-54, "#ffffff", 0.4)

    return canvas


LAYOUTS = [_layout_neon, _layout_mesh, _layout_split, _layout_headline]


# ─── Interface pública ────────────────────────────────────────────────────────

def generate_post_image(
    hook: str,
    category: str = "Tech • IA • Dev",
    account: str = "@seuinstagram",
    palette_index: int = 0,
    layout_index: int = 0,
) -> str:
    pal    = PALETTES[palette_index % len(PALETTES)]
    layout = LAYOUTS[layout_index % len(LAYOUTS)]
    if len(hook) > 90:
        hook = hook[:87] + "..."

    canvas = layout(hook, category, account, pal)
    filename = f"post_{uuid.uuid4().hex[:10]}.jpg"
    filepath = os.path.join(IMAGES_DIR, filename)
    canvas.format = "jpeg"
    canvas.compression_quality = 95
    canvas.save(filename=filepath)
    canvas.close()
    logger.info(f"Imagem: {filename} | {layout.__name__} | {pal['label']}")
    return filepath


def generate_for_post(post_data: dict, index: int = 0) -> str:
    hook = post_data.get("gancho") or post_data.get("title", "Tech • IA • Dev")
    return generate_post_image(hook=hook, palette_index=index, layout_index=index)
