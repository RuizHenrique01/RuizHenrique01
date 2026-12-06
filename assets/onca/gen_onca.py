"""Gera onca.svg: uma onça-pintada feita de 0 e 1 caminhando pela Floresta Amazônica.

A onça anda no lugar (ciclo de caminhada em quadros) enquanto a floresta passa
atrás dela em camadas (efeito parallax). SVG + CSS puro: o GitHub exibe animado.
Rode:  python3 gen_onca.py
"""
import math
import random

# ---------------- parâmetros que você pode mexer ----------------
WIDTH, HEIGHT = 1800, 520          # cena larga: em telas largas aparece mais floresta
TILE_COLS = 170                    # largura (em colunas) das faixas do fundo e do meio
FS = 8                          # tamanho da fonte (px)
CW, RH = FS * 0.6, FS * 1.0     # largura do caractere e altura da linha
S = 1.55                        # escala da onça
JX = WIDTH // 2 + 20            # onça no centro da cena
GROUND = 472                    # altura do chão (px)
FRAMES = 10                     # quadros por passada
STEP_TIME = 1.3                 # segundos por passada completa
SWING = 0.42                    # amplitude do movimento das patas (rad)
SEED = 11
NEAR_COLS = 272                 # largura da faixa da frente (em colunas) — maior que a tela
EASTER_EGG = ["Affonso Ruiz", "Manaus - AM"]   # escondido no chão em binário

FUR = "#f59e0b"         # pelagem
FUR_LIGHT = "#fbbf24"   # pelagem clara (dorso iluminado)
BELLY = "#fde68a"       # barriga
ROSETTE = "#7c2d12"     # contorno das rosetas
ROS_IN = "#c2410c"      # miolo das rosetas
FAR_LEG = "#b45309"     # patas do lado de lá (mais escuras)
EYE = "#a3e635"
NOSE = "#9a3412"
# -----------------------------------------------------------------

rnd = random.Random(SEED)


def h2(a, b, k=0):
    """Hash determinístico -> [0,1) (para as rosetas não 'pularem' entre quadros)."""
    n = (a * 374761393 + b * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n ^ (n >> 16)) / 2 ** 32


def rosette(x, y, spacing=15.0):
    """Campo de rosetas: 2 = contorno escuro, 1 = miolo, 0 = pelagem."""
    gx, gy = math.floor(x / spacing), math.floor(y / spacing)
    best = 99.0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cx, cy = gx + dx, gy + dy
            px = (cx + 0.2 + 0.6 * h2(cx, cy, 1)) * spacing
            py = (cy + 0.2 + 0.6 * h2(cx, cy, 2)) * spacing
            r = 4.2 + 1.6 * h2(cx, cy, 3)
            d = math.hypot(x - px, (y - py) * 1.2) / r
            best = min(best, d)
    if 0.78 < best < 1.25:
        return 2
    if best <= 0.78:
        return 1
    return 0


def ell(x, y, cx, cy, rx, ry):
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def seg(x, y, ax, ay, bx, by, ra, rb):
    """Cápsula afunilada de A (raio ra) a B (raio rb). Retorna t ao longo do segmento ou None."""
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / L2))
    r = ra + (rb - ra) * t
    if math.hypot(x - (ax + vx * t), y - (ay + vy * t)) <= r:
        return t
    return None


def leg_points(base, phase, front):
    """Cinemática simples de uma pata: ombro/quadril -> joelho -> pé."""
    bx, by = base
    s, c = math.sin(phase), math.cos(phase)
    a1 = SWING * s
    bend = 0.95 * max(0.0, c)  # dobra a pata quando ela volta para frente (no ar)
    a2 = a1 - bend if front else a1 + bend * 0.9
    L1, L2 = 31, 30
    kx, ky = bx + L1 * math.sin(a1), by + L1 * math.cos(a1)
    fx, fy = kx + L2 * math.sin(a2), ky + L2 * math.cos(a2) - 4 * max(0.0, c) * (not front)
    return (bx, by), (kx, ky), (fx, fy)


def jaguar_frame(ph):
    bob = 2.2 * math.sin(2 * ph)
    legs = {
        # nome: (base, fase, dianteira?, lado de cá?)
        "hind_near": ((-46, 10), ph, False, True),
        "front_near": ((42, 10), ph + math.pi / 2, True, True),
        "hind_far": ((-40, 10), ph + math.pi, False, False),
        "front_far": ((48, 10), ph + 3 * math.pi / 2, True, False),
    }
    legpts = {k: leg_points(b, p, f) for k, (b, p, f, _) in legs.items()}
    # rabo: desce e faz a curvinha para cima na ponta, balançando
    tail = []
    for i in range(26):
        t = i / 25
        x = -64 - 92 * t
        y = -6 + 62 * t - 42 * t ** 2.6 + 7 * math.sin(ph - 2.6 * t) * t
        tail.append((x, y))

    origin_y = GROUND - 75 * S
    cells = {}
    c0 = int((JX - 170 * S) / CW)
    c1 = int((JX + 130 * S) / CW)
    r0 = int((origin_y - 56 * S) / RH)
    r1 = int(GROUND / RH) + 1
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            # centro da célula em coordenadas da onça
            x = (col * CW + CW / 2 - JX) / S
            y = (row * RH - RH * 0.35 - origin_y) / S
            yb = y - bob
            color = None

            def leg_hit(name):
                (ax, ay), (kx, ky), (fx, fy) = legpts[name]
                t = seg(x, yb, ax, ay, kx, ky, 10.5, 7.5)
                if t is not None:
                    return ("u", t)
                t = seg(x, yb, kx, ky, fx, fy, 7.5, 5.5)
                if t is not None:
                    return ("l", t)
                if ell(x, yb, fx + 2.5, fy + 1, 7.5, 4.8):
                    return ("p", 0)
                return None

            # ordem de desenho: pata de cá > cabeça > corpo > rabo > pata de lá
            for name in ("hind_near", "front_near"):
                hit = leg_hit(name)
                if hit:
                    part, t = hit
                    if part == "p":
                        color = FUR_LIGHT
                    elif h2(int(t * 6), int(x + yb) // 5, hash(name) & 255) > 0.8:
                        color = ROSETTE
                    else:
                        color = FUR
                    break
            if color is None:
                # cabeça
                if ell(x, yb, 99, -30, 2.6, 2.4):
                    color = EYE
                elif ell(x, yb, 116.5, -21, 3.2, 2.6):
                    color = NOSE
                elif (ell(x, yb, 90, -26, 19, 16) or ell(x, yb, 106, -19, 11.5, 8.5)
                      or ell(x, yb, 80, -42, 5.5, 6.5) or ell(x, yb, 93, -43, 5.5, 6.5)
                      or seg(x, yb, 50, -6, 80, -22, 16, 13) is not None):
                    if ell(x, yb, 80, -41, 2.4, 3) or ell(x, yb, 93, -42, 2.4, 3):
                        color = ROSETTE  # parte de dentro da orelha
                    elif yb > -18 and x > 95:
                        color = BELLY     # focinho/queixo claro
                    elif rosette(x * 1.6, yb * 1.6, 15) == 2 and x < 100:
                        color = ROSETTE   # pintinhas da cabeça
                    else:
                        color = FUR
            if color is None:
                # corpo
                if (ell(x, yb, 0, 0, 70, 24) or ell(x, yb, 38, 2, 32, 27)
                        or ell(x, yb, -44, 0, 27, 25)):
                    if yb > 15:
                        color = BELLY
                    else:
                        k = rosette(x, yb)
                        color = ROSETTE if k == 2 else ROS_IN if k == 1 else (
                            FUR_LIGHT if yb < -15 else FUR)
            if color is None:
                for i in range(len(tail) - 1):
                    (ax, ay), (bx, by) = tail[i], tail[i + 1]
                    r = 6.2 - 2.6 * i / 25
                    if seg(x, yb, ax, ay, bx, by, r, r) is not None:
                        band = i in (12, 13, 16, 17, 20, 21) or i >= 23
                        color = ROSETTE if band else FUR
                        break
            if color is None:
                for name in ("hind_far", "front_far"):
                    if leg_hit(name):
                        color = FAR_LEG
                        break
            if color:
                cells[(col, row)] = color
    return cells


COLOR_CLASSES = {}


def cls_for(color):
    """Cada cor vira uma classe CSS curta (k0, k1, ...) — deixa o arquivo bem menor."""
    if color not in COLOR_CLASSES:
        COLOR_CLASSES[color] = f"k{len(COLOR_CLASSES)}"
    return COLOR_CLASSES[color]


def fmt(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def rows_to_svg(cells, randomize=True, rng=rnd):
    """Agrupa células contíguas da mesma cor numa linha em um único <tspan>."""
    rows = {}
    for (c, r), color in cells.items():
        rows.setdefault(r, []).append((c, color))
    out = []
    for r in sorted(rows):
        runs, cur = [], None
        for c, color in sorted(rows[r]):
            ch = rng.choice("01")
            if isinstance(color, tuple):      # célula com caractere fixo (easter egg)
                color, ch = color
            if cur and cur[0] == color and c == cur[2] + 1:
                cur[1] += ch
                cur[2] = c
            else:
                cur = [color, ch, c, c]
                runs.append(cur)
        spans = "".join(f'<tspan x="{fmt(run[3] * CW)}" class="{cls_for(run[0])}">{run[1]}</tspan>' for run in runs)
        out.append(f'<text y="{fmt(r * RH)}">{spans}</text>')
    return "".join(out)


# ---------------- floresta ----------------
TRUNKS = []


def organic_trunk(put, base_c, w, top, ground_row, barks, leafs=None, branchy=True):
    """Tronco com inclinação, curvas, largura variável, nós, galhos e raízes (nada de linha reta).
    Retorna {linha: (coluna_esquerda, largura)} para os enfeites saberem onde está o tronco."""
    lean = rnd.uniform(-0.10, 0.10)
    a1, f1, p1 = rnd.uniform(0.6, 1.6), rnd.uniform(5, 9), rnd.uniform(0, 6.3)
    a2, f2, p2 = rnd.uniform(0.2, 0.7), rnd.uniform(2, 4), rnd.uniform(0, 6.3)
    p3 = rnd.uniform(0, 6.3)
    height = ground_row - top
    left = {}
    for r in range(top, ground_row + 1):
        h = ground_row - r
        off = lean * h + a1 * math.sin(h / f1 + p1) + a2 * math.sin(h / f2 + p2)
        ww = max(1, w + round(0.7 * math.sin(h / 6 + p3)) - (1 if h > height * 0.7 else 0))
        flare = max(0, 3 - h)                      # base alargando nas raízes
        L = round(base_c + off) - flare
        width = ww + 2 * flare
        left[r] = (L, width)
        for k in range(width):
            if rnd.random() < 0.93:
                edge = k == 0 or k == width - 1
                put(L + k, r, barks[0] if edge else barks[1])
        if rnd.random() < 0.06 and width > 2:       # nó na casca
            put(L + rnd.randrange(1, width - 1), r, barks[2])
    # raízes escorrendo para os lados
    for side in (-1, 1):
        L, width = left[ground_row]
        x = L - 1 if side < 0 else L + width
        for i in range(rnd.randint(2, 5)):
            put(x + side * i, ground_row - (1 if i < 2 else 0), barks[0])
    # galhos subindo na diagonal, cada um terminando num tufo de folhas
    if branchy and leafs:
        for _ in range(rnd.randint(1, 3)):
            r0 = rnd.randint(top + 4, top + int(height * 0.45))
            side = rnd.choice((-1, 1))
            L, width = left[r0]
            x0 = L + width if side > 0 else L - 1
            length = rnd.randint(6, 13)
            pts = []
            for i in range(length):
                r = r0 - i // 3
                put(x0 + side * i, r, barks[0])
                pts.append((x0 + side * i, r))
            ex, ey = pts[-1]
            rx, ry = rnd.uniform(3, 7), rnd.uniform(1.5, 2.8)
            leaf = rnd.choice(leafs)
            for r in range(int(ey - ry), int(ey + ry) + 1):
                for c in range(int(ex - rx), int(ex + rx) + 1):
                    if ((c - ex) / rx) ** 2 + ((r - ey) / ry) ** 2 <= 1 and rnd.random() < 0.7 and r >= 0:
                        put(c, r, leaf)
    return left


def forest_layer(kind):
    """Gera uma faixa de floresta de largura WIDTH que se repete sem emenda."""
    cells = {}
    ncols = NEAR_COLS if kind == "near" else TILE_COLS

    def put(c, r, color):
        cells[(c % ncols, r)] = color

    top_row, ground_row = 0, int(GROUND / RH)
    if kind == "far":
        greens = ["#0b2416", "#0e2c1b", "#103220"]
        # troncos finos e altos ao fundo
        for _ in range(16):
            organic_trunk(put, rnd.randrange(ncols), rnd.choice([1, 2, 3]), rnd.randint(3, 10),
                          ground_row - 1, ["#132219", "#16271c", "#0f1c14"], branchy=False)
        # copa densa
        for _ in range(55):
            cx, cy = rnd.randrange(ncols), rnd.uniform(-1, 9)
            rx, ry = rnd.uniform(6, 16), rnd.uniform(2, 5)
            g = rnd.choice(greens)
            for r in range(int(cy - ry), int(cy + ry) + 1):
                for c in range(int(cx - rx), int(cx + rx) + 1):
                    if ((c - cx) / rx) ** 2 + ((r - cy) / ry) ** 2 <= 1 and rnd.random() < 0.5 and r >= 0:
                        put(c, r, g)
    elif kind == "mid":
        # árvores de profundidade intermediária: mais finas e mais escuras que as da frente
        for c in (10, 47, 88, 128, 158):
            organic_trunk(put, c + rnd.randint(-5, 5), rnd.choice([2, 3, 3, 4]), rnd.randint(2, 9), ground_row - 1,
                          ["#22170c", "#2b1d10", "#170f07"], leafs=["#0f3d22", "#134a2a", "#0d3520"])
    elif kind == "near":
        # troncos grossos marrons com raízes
        # cores mais vivas na frente (o fundo continua escuro -> mais contraste e profundidade)
        barks = [["#5a3818", "#7a4e24", "#3b2410"], ["#53351a", "#6f4626", "#352211"],
                 ["#60401d", "#82562a", "#3e2712"]]
        # 0 = árvore do guaraná; as outras são árvores comuns. O açaizeiro fica em PALM_COL.
        for i, c in enumerate((14, 60 + rnd.randint(-4, 4), 104 + rnd.randint(-4, 4),
                               196 + rnd.randint(-4, 4), 238 + rnd.randint(-4, 4))):
            w = rnd.choice([4, 5, 6])
            left = organic_trunk(put, c, w, rnd.randint(1, 4), ground_row, barks[i % 3],
                                 leafs=["#15803d", "#16a34a", "#22c55e"], branchy=(i != 0))
            TRUNKS.append((c, w, left))
        # cipós pendurados com folhinhas
        for _ in range(11):
            c = rnd.randrange(ncols)
            length = rnd.randint(8, 22)
            for r in range(0, length):
                cc = c + round(1.2 * math.sin(r / 3))
                put(cc, r, "#65a30d")
                if rnd.random() < 0.3:
                    put(cc + rnd.choice([-1, 1]), r, "#84cc16")
        # folhagem do alto
        for _ in range(48):
            cx, cy = rnd.randrange(ncols), rnd.uniform(-2, 5)
            rx, ry = rnd.uniform(4, 10), rnd.uniform(1.5, 3.5)
            leaf = rnd.choice(["#15803d", "#16a34a", "#22c55e"])
            for r in range(int(cy - ry), int(cy + ry) + 1):
                for c in range(int(cx - rx), int(cx + rx) + 1):
                    if ((c - cx) / rx) ** 2 + ((r - cy) / ry) ** 2 <= 1 and rnd.random() < 0.65 and r >= 0:
                        put(c, r, leaf)
        # samambaias e plantinhas no chão
        for _ in range(26):
            c = rnd.randrange(ncols)
            hgt = rnd.randint(2, 5)
            fern = rnd.choice(["#16a34a", "#22c55e", "#4ade80"])
            for r in range(ground_row - hgt, ground_row):
                spread = (r - (ground_row - hgt)) // 1
                for k in range(-spread, spread + 1):
                    if rnd.random() < 0.55:
                        put(c + k, r, fern)
        # chão de folhas
        for r in range(ground_row, int(HEIGHT / RH) + 1):
            for c in range(ncols):
                if rnd.random() < 0.8 - 0.1 * (r - ground_row):
                    soil = ["#3f6212", "#4d7c0f", "#6b4a1a"][int(h2(c // 9, r, 5) * 3)]
                    put(c, r, soil)
        # easter egg: duas linhas do chão são texto de verdade em ASCII binário (8 bits por letra)
        for i, msg in enumerate(EASTER_EGG):
            bits = " ".join(f"{ord(ch):08b}" for ch in msg)
            r = ground_row + 2 + i
            start = 28 + 6 * i
            for c in range(start - 2, start + len(bits) + 2):
                cells.pop((c % ncols, r), None)
            for k, b in enumerate(bits):
                if b != " ":
                    put(start + k, r, ("#a3c94a", b))
    return cells


def tiled(cells, cls, width, extra=""):
    """Desenha a faixa duas vezes lado a lado e a anima deslizando para a esquerda."""
    body = rows_to_svg(cells) + extra
    copies = math.ceil(WIDTH / width) + 1   # repete com <use>, sem duplicar o conteúdo
    uses = "".join(f'<use href="#{cls}T" xlink:href="#{cls}T" x="{k * width:.1f}"/>' for k in range(1, copies))
    return f'<g class="{cls}"><g id="{cls}T">{body}</g>{uses}</g>' 


# velocidade do chão = passo da onça (para as patas não "patinarem")
stride = 2 * (31 + 30) * math.sin(SWING) * S
ground_speed = stride / (STEP_TIME / 2) * 0.55
tile_w = TILE_COLS * CW                # faixa do fundo
near_w = NEAR_COLS * CW                  # faixa da frente
near_time = near_w / ground_speed
far_time = tile_w / (ground_speed / 3)   # o fundo anda a 1/3 da velocidade


# ---------------- bichos da floresta ----------------
# Cada letra vira um 0 ou 1 na cor indicada; espaço = vazio.
ARARA_COLORS = {"R": "#ef4444", "Y": "#facc15", "B": "#3b82f6", "W": "#f1f5f9", "K": "#cbd5e1"}
ARARA_FRAMES = [
    [  # asas para cima
        "                 BBB",
        "               BBYYY",
        "             BBYYYR",
        "            BYYYRR",
        "BBBRRRRRRRRRRRRRRRRRRWWK",
        "   BBBB   RRRRRRRRRRRRWKKK",
        "                        K",
    ],
    [  # asas abertas
        "",
        "",
        "",
        "          BBBBYYYYRR",
        "BBBRRRRRRRRRRRRRRRRRRWWK",
        "   BBBB   RRRRRRRRRRRRWKKK",
        "                        K",
    ],
    [  # asas para baixo
        "",
        "",
        "",
        "",
        "BBBRRRRRRRRRRRRRRRRRRWWK",
        "   BBBB   RRRRRRRRRRRRWKKK",
        "            BYYYRR     K",
        "             BBYYYR",
        "               BBYYY",
        "                 BBB",
    ],
]

TUCANO_COLORS = {"K": "#6b7280", "W": "#fef3c7", "O": "#fb923c", "Y": "#facc15",
                 "b": "#38bdf8", "R": "#ef4444", "=": "#5b3a1e"}
TUCANO = [
    "     KKKK",
    "    KKbbKOOOOOOOO",
    "   KKKbbWOOOOOOOOOO",
    "   KKKWWWYY    OOOO",
    "   KKKKWWW        O",
    "   KKKKKWW",
    "    KKKKKK",
    "    KKKKKR",
    "     KKKK",
    "     KKK",
    "    KKKK",
    "=======KK=========",
]

PREGUICA_COLORS = {"b": "#a8a29e", "d": "#8a817a", "F": "#f5f5f4", "k": "#44403c", "n": "#292524", "=": "#5b3a1e"}
# (a preguiça está desligada por enquanto — o desenho fica guardado aqui)
PREGUICA = [
    "==============================",
    "  dd  dd               dd  dd",
    "   dddd                 dddd",
    "    dd                   dd",
    "    bbbbbbbbbbbbbbbbbbbbbbb",
    "   bbbbbbbbbbbbbbbbbbbbbbbbbb",
    "   bbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "    bbbbbbbbbbbbbbbbbbbbbbFFFFFF",
    "     bbbbbbbbbbbbbbbbbbbFFFFFFFFFF",
    "       bbbbbbbbbbbbbbbbFFkkkFFkkkFF",
    "          bbbbbbbbbbb  FFkkkFFkkkFF",
    "                        FFFFnnFFFF",
    "                         FFFFFFFF",
]


def sprite(lines, colors, col0=0, row0=0, cells=None):
    cells = {} if cells is None else cells
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            if ch != " ":
                cells[(col0 + c, row0 + r)] = colors[ch]
    return cells


def branch(cells, c_from, c_to, row, ncols):
    for c in range(min(c_from, c_to), max(c_from, c_to) + 1):
        cells[(c % ncols, row)] = "#5b3a1e"
        if rnd.random() < 0.4:
            cells[(c % ncols, row + 1)] = "#422b16"


# frutas e preguiça abraçada (camada da frente, nas árvores)
# ---- guaraná: cipó enrolado no tronco com cachos cheios ----
GUARANA = [
    "    gg",
    "   ORRO",
    "  RRWKRO",
    "  ORRRRR",
    " RWKORWKR",
    "  RRORRO",
    "  ORWKRR",
    "   RROR",
    "   RWKO",
    "    RR",
]
GUARANA_COLORS = {"g": "#4d7c0f", "R": "#dc2626", "O": "#ea580c", "W": "#f8fafc", "K": "#1c1917"}
VINE, VINE_LEAF = "#4d7c0f", "#65a30d"

# ---- açaí: palmeira (açaizeiro) com cacho em vassoura ----
PALM_COL = 150          # coluna do açaizeiro na camada da frente
PALM_TOP = 9            # linha onde fica a copa
ACAI_BERRIES = ["#4c1d95", "#581c87", "#3b0764", "#6b21a8"]   # roxo quase preto
ACAI_STEM = "#c2410c"
PALM_LEAF = ["#22c55e", "#16a34a"]
PALM_TRUNK = "#6b5d4f"

# preguiça agarrada ao tronco: braços (d) passam por cima da árvore, rosto virado para a frente
PREGUICA_ABRACO = [
    "        bbbbbb",
    "      bbFFFFFFbb",
    "      bFkkFFkkFb",
    "      bFFFnnFFFb",
    "       bbFFFFbb",
    "ddddddbbbbbbbbbb",
    "dddddddbbbbbbbbbb",
    "       bbbbbbbbbbb",
    "       bbbbbbbbbbb",
    "       bbbbbbbbbbb",
    "       bbbbbbbbbb",
    "dddddddbbbbbbbbb",
    "ddddddbbbbbbbb",
    "        bbbbbb",
]


def decorate(near):
    ncols = NEAR_COLS
    ground_row = int(GROUND / RH)

    def put(c, r, color):
        near[(c % ncols, r)] = color

    def stamp(lines, colors, col0, row0):
        for (c, r), color in sprite(lines, colors).items():
            put(col0 + c, row0 + r, color)

    # --- cipó de guaraná subindo em espiral pela 1ª árvore (acompanha as curvas do tronco) ---
    _, _, left = TRUNKS[0]
    for r in range(6, ground_row):
        L, ww = left[r]
        c = L - 1 + round((ww + 1) * (0.5 + 0.5 * math.sin(r / 2.3)))
        put(c, r, VINE)
        if r % 5 == 0:  # folhinhas saindo do cipó
            side = 1 if c > L + ww // 2 else -1
            put(c + 2 * side, r, VINE_LEAF)
            put(c + side, r, VINE_LEAF)
    for r0, side in ((12, 1), (25, -1), (38, 1)):
        L, ww = left[r0]
        col = L + ww + 1 if side > 0 else L - 10
        put(col + 4 if side > 0 else col + 9, r0 - 1, VINE)
        stamp(GUARANA, GUARANA_COLORS, col, r0)

    # --- touceira de açaí: vários troncos finos da mesma base, alturas diferentes ---
    for dx, top, lean, main in ((3, PALM_TOP + 20, 0.34, False), (-3, PALM_TOP + 10, -0.30, True),
                                (0, PALM_TOP, 0.03, True)):
        base = PALM_COL + dx
        shaft = 4  # trecho verde e liso logo abaixo das folhas (onde fica o palmito)
        tops = None
        for r in range(top, ground_row + 1):
            h = ground_row - r
            x = round(base + lean * h + 0.6 * math.sin(h / 9 + dx))
            if r < top + shaft:
                color = "#4d7c0f" if (r - top) % 2 else "#65a30d"
            else:
                color = "#8a7a69" if r % 4 == 0 else PALM_TRUNK   # anéis do estipe
            put(x, r, color)
            if tops is None:
                tops = x
        tx, ty = tops, top
        # folhas: sobem, arqueiam e caem, com folíolos pendurados como franja
        for k, ang in enumerate((12, 35, 58, 80, 100, 122, 145, 168)):
            a = math.radians(ang + rnd.uniform(-6, 6))
            length = rnd.uniform(8, 10.5) * (1 if main else 0.75)
            leaf = PALM_LEAF[k % 2]
            n = int(length * 2.4)
            for i in range(1, n + 1):
                t = i / n
                x = tx + math.cos(a) * length * t * 1.7
                y = ty - math.sin(a) * length * t * 0.7 + 9 * t ** 2.2
                put(round(x), round(y), leaf)
                if t > 0.25 and i % 2 == 0:          # folíolos caindo
                    for d in range(1, 1 + round(1 + 2 * t)):
                        put(round(x), round(y) + d, PALM_LEAF[(k + 1) % 2])
        # cachos de açaí pendurados para baixo, logo abaixo do trecho verde
        if main:
            for side in (-1, 1):
                sx, sy = tx + side, top + shaft
                put(sx, sy, ACAI_STEM)
                put(sx + side, sy + 1, ACAI_STEM)
                bx, by = sx + side * 2, sy + 2
                for k in range(-3, 4):               # raminhos finos caindo em vassoura
                    for j in range(5 - abs(k) // 2):
                        c = bx + round(k * (0.35 + j * 0.12))
                        put(c, by + j, ACAI_BERRIES[(k + j) % len(ACAI_BERRIES)])


far = forest_layer("far")
mid_trees = forest_layer("mid")
near = forest_layer("near")
decorate(near)
frames = [jaguar_frame(2 * math.pi * k / FRAMES) for k in range(FRAMES)]

css = [
    f"text{{font-family:'Fira Code','JetBrains Mono',Consolas,'Courier New',monospace;font-size:{FS}px;font-weight:700}}",
    f".far{{animation:scroll {far_time:.2f}s linear infinite}}",
    f".midl{{animation:scroll {tile_w / (ground_speed * 0.55):.2f}s linear infinite}}",
    f".near{{animation:scrolln {near_time:.2f}s linear infinite}}",
    f"@keyframes scrolln{{from{{transform:translateX(0)}}to{{transform:translateX(-{near_w:.1f}px)}}}}",
    f"@keyframes scroll{{from{{transform:translateX(0)}}to{{transform:translateX(-{tile_w:.1f}px)}}}}",
    f".fr{{opacity:0;animation:walk {STEP_TIME}s infinite step-end}}",
    f"@keyframes walk{{0%{{opacity:1}}{100 / FRAMES:.3f}%{{opacity:0}}100%{{opacity:0}}}}",
    ".ff{animation:glow ease-in-out infinite alternate}",
    "@keyframes glow{from{opacity:0}to{opacity:1}}",
]

jag = []
for k, cells in enumerate(frames):
    delay = -STEP_TIME * (FRAMES - k) / FRAMES
    jag.append(f'<g class="fr" style="animation-delay:{delay:.3f}s">{rows_to_svg(cells)}</g>')

fireflies = []
for _ in range(round(14 * WIDTH / 820)):
    x, y = rnd.uniform(20, WIDTH - 20), rnd.uniform(80, GROUND - 30)
    fireflies.append(
        f'<text class="ff" x="{x:.0f}" y="{y:.0f}" fill="#fde047" '
        f'style="animation-duration:{rnd.uniform(0.8, 2.2):.2f}s;animation-delay:-{rnd.uniform(0, 2):.2f}s">'
        f'{rnd.choice("01")}</text>'
    )

# ---- bichos ao fundo: menores, mais apagados e mais lentos = sensação de distância ----
far_speed = tile_w / far_time  # px/s da camada de trás


# tucano: empoleirado num galho da mata do fundo, passa junto com ela
TUCANO_SCALE, TUCANO_DELAY, TUCANO_GAP = 0.6, 9.0, 25.0
toucan_w = (len(TUCANO[-1]) + 2) * CW * TUCANO_SCALE
dist = WIDTH + toucan_w + 20
cross = dist / far_speed
cycle = cross + TUCANO_GAP
css.append(
    f".tucano{{animation:tuc {cycle:.1f}s linear {TUCANO_DELAY}s infinite both}}"
    f"@keyframes tuc{{0%{{transform:translateX({WIDTH + 10}px)}}"
    f"{cross / cycle * 100:.2f}%{{transform:translateX({-toucan_w - 10:.0f}px)}}"
    f"100%{{transform:translateX({-toucan_w - 10:.0f}px)}}}}"
)
toucan_svg = (f'<g class="tucano"><g transform="translate(0 150) scale({TUCANO_SCALE})" opacity=".6">'
              f'{rows_to_svg(sprite(TUCANO, TUCANO_COLORS))}</g></g>')

# araras: pequenas e distantes, cruzam o céu de vez em quando
ARARA_SCALE = 0.42
css.append(".flap{opacity:0;animation:flap4 .54s infinite step-end}"
           "@keyframes flap4{0%{opacity:1}25%{opacity:0}100%{opacity:0}}"
           "@keyframes glide{from{transform:translateY(-4px)}to{transform:translateY(4px)}}")
araras = []
order = [0, 1, 2, 1]  # asas: cima, meio, baixo, meio
#            (altura, segundos para cruzar, espera até a 1ª aparição, pausa entre passagens)
for i, (y, cross_t, delay, gap) in enumerate([(26, 22.0 * WIDTH / 820, 5.0, 14.0), (48, 26.0 * WIDTH / 820, 13.0, 18.0)]):
    cycle = cross_t + gap
    css.append(
        f".arara{i}{{animation:fly{i} {cycle:.1f}s linear {delay}s infinite both}}"
        f"@keyframes fly{i}{{0%{{transform:translateX(-70px)}}"
        f"{cross_t / cycle * 100:.2f}%{{transform:translateX({WIDTH + 20}px)}}"
        f"100%{{transform:translateX({WIDTH + 20}px)}}}}"
    )
    frames_svg = []
    for k, f in enumerate(order):
        d = -0.54 * (len(order) - k) / len(order)
        frames_svg.append(f'<g class="flap" style="animation-delay:{d:.3f}s">'
                          f'{rows_to_svg(sprite(ARARA_FRAMES[f], ARARA_COLORS))}</g>')
    araras.append(
        f'<g class="arara{i}"><g transform="translate(0 {y}) scale({ARARA_SCALE})" opacity=".55">'
        f'<g style="animation:glide 1.6s ease-in-out {i * 0.7}s infinite alternate">'
        f'{"".join(frames_svg)}</g></g></g>')

# ---- preguiça numa árvore de profundidade intermediária: menor e mais lenta ----
SLOTH_SCALE, SLOTH_DELAY, SLOTH_GAP = 0.6, 16.0, 22.0
mid_rows = int(GROUND / (RH * SLOTH_SCALE)) + 1
tree = {}
for r in range(0, mid_rows):
    h = mid_rows - r
    flare = max(0, 3 - h)
    off = round(0.8 * math.sin(h / 7) + 0.05 * h)
    for c in range(-flare, 5 + flare):
        tree[(c + off, r)] = "#4a3220" if 0 < c < 4 else "#3a2718"
for (c, r), color in sprite(PREGUICA_ABRACO, PREGUICA_COLORS).items():
    h = mid_rows - (20 + r)
    tree[(c - 1 + round(0.8 * math.sin(h / 7) + 0.05 * h), 20 + r)] = color
sloth_w = 18 * CW * SLOTH_SCALE
mid_speed = ground_speed * 0.55
cross = (WIDTH + sloth_w + 20) / mid_speed
cycle = cross + SLOTH_GAP
css.append(
    f".preg{{animation:preg {cycle:.1f}s linear {SLOTH_DELAY}s infinite both}}"
    f"@keyframes preg{{0%{{transform:translateX({WIDTH + 10}px)}}"
    f"{cross / cycle * 100:.2f}%{{transform:translateX({-sloth_w - 10:.0f}px)}}"
    f"100%{{transform:translateX({-sloth_w - 10:.0f}px)}}}}"
)
sloth_svg = (f'<g class="preg"><g transform="translate(0 {RH * SLOTH_SCALE:.1f}) scale({SLOTH_SCALE})" opacity=".85">'
             f'{rows_to_svg(tree)}</g></g>')

# ---- neblina em camadas: cada faixa anda na velocidade da sua profundidade ----
def fog_band(cls, seed, n, y0, y1, rx, ry, op, color, blur, width):
    """Fiapos de névoa (elipses longas e desfocadas) numa faixa que se repete sem emenda."""
    r = random.Random(seed)
    blobs = []
    for _ in range(n):
        cx, cy = r.uniform(0, width), r.uniform(y0, y1)
        e = (f'rx="{r.uniform(*rx):.0f}" ry="{r.uniform(*ry):.0f}" '
             f'fill-opacity="{r.uniform(*op):.3f}"')
        for k in (-1, 0, 1, 2):  # cópias para a emenda da faixa não aparecer
            blobs.append(f'<ellipse cx="{cx + k * width:.0f}" cy="{cy:.0f}" {e}/>')
    return f'<g class="{cls}"><g fill="{color}" filter="url(#{blur})">{"".join(blobs)}</g></g>'


fog_far = fog_band("fogf", 1, round(22 * WIDTH / 820), GROUND - 45, GROUND + 15, (120, 260), (10, 22), (.012, .025), "#7fa391", "blur1", WIDTH)
fog_mid = fog_band("fogm", 2, round(14 * WIDTH / 820), GROUND - 120, GROUND - 10, (90, 200), (6, 16), (.012, .03), "#8db3a0", "blur2", WIDTH)
fog_low = fog_band("fogl", 3, round(18 * WIDTH / 820), GROUND - 6, GROUND + 26, (110, 220), (8, 16), (.01, .022), "#9cc2ae", "blur2", WIDTH)
css.append(
    f".fogf{{animation:fogs {far_time * 0.8:.1f}s linear infinite}}"
    f".fogm{{animation:fogs {WIDTH / (ground_speed * 0.7):.1f}s linear infinite}}"
    f".fogl{{animation:fogs {WIDTH / (ground_speed * 1.15):.1f}s linear infinite}}"
    f"@keyframes fogs{{from{{transform:translateX(0)}}to{{transform:translateX(-{WIDTH}px)}}}}"
)
haze = f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#haze)"/>'

# ---- feixes de luz: passam junto com a floresta e acendem/apagam como clareiras na copa ----
SLOPE = -0.42                    # inclinação dos feixes (o sol vem do alto, à direita)
BEAM_TILE = int(WIDTH * 1.9)     # faixa de luz maior que a tela, para não repetir tão rápido
BEAM_SPEED = 0.85                # anda quase junto com as árvores da frente
N_BEAMS = round(6 * WIDTH / 820)

beam_groups = []
slots = sorted(rnd.uniform(0, BEAM_TILE) for _ in range(N_BEAMS))
for i, x0 in enumerate(slots):
    w0 = rnd.uniform(16, 46)
    w1 = w0 * rnd.uniform(2.6, 3.6)
    xb = x0 + SLOPE * GROUND
    pts = (f"{x0 - w0 / 2:.0f},0 {x0 + w0 / 2:.0f},0 "
           f"{xb + w1 / 2:.0f},{GROUND} {xb - w1 / 2:.0f},{GROUND}")
    dust = []
    for _ in range(int(w0 / 3) + 6):
        t = rnd.uniform(0.08, 0.92)
        y = t * GROUND
        half = (w0 + (w1 - w0) * t) / 2 * 0.8
        x = x0 + SLOPE * y + rnd.uniform(-half, half)
        dust.append(
            f'<text class="dust" x="{x:.0f}" y="{y:.0f}" style="animation-duration:{rnd.uniform(5, 10):.1f}s;'
            f'animation-delay:-{rnd.uniform(0, 10):.1f}s;font-size:{rnd.choice([6, 7, 8])}px">{rnd.choice("01")}</text>')
    # cada feixe tem um ciclo próprio de acender/apagar -> o conjunto parece aleatório
    beam_groups.append(
        f'<g class="bm" style="animation-duration:{rnd.uniform(7, 16):.1f}s;animation-delay:-{rnd.uniform(0, 16):.1f}s">'
        f'<polygon points="{pts}" fill="url(#beamg)" filter="url(#beamblur)" opacity="{rnd.uniform(.6, 1):.2f}"/>'
        f'{"".join(dust)}</g>')
body = "".join(beam_groups)
css.append(
    f".beams{{mix-blend-mode:screen;animation:beamscroll {BEAM_TILE / (ground_speed * BEAM_SPEED):.1f}s linear infinite}}"
    f"@keyframes beamscroll{{from{{transform:translateX(0)}}to{{transform:translateX(-{BEAM_TILE}px)}}}}"
    ".bm{opacity:0;animation:bm ease-in-out infinite}"
    "@keyframes bm{0%{opacity:0}18%{opacity:1}50%{opacity:.85}68%{opacity:0}100%{opacity:0}}"
    ".dust{fill:#fef3c7;opacity:0;animation:dust linear infinite}"
    "@keyframes dust{0%{opacity:0;transform:translate(0,0)}20%{opacity:.85}"
    "80%{opacity:.6}100%{opacity:0;transform:translate(-10px,18px)}}"
)
rays_svg = (f'<g class="beams"><g>{body}</g>'
            f'<g transform="translate({BEAM_TILE} 0)">{body}</g></g>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" preserveAspectRatio="xMidYMax slice" role="img" aria-label="Onça-pintada feita de 0 e 1 caminhando na Floresta Amazônica">
<style>{"".join(css)}</style>
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#071a10"/><stop offset="1" stop-color="#0d1117"/></linearGradient>
<clipPath id="clip"><rect width="{WIDTH}" height="{HEIGHT}" rx="10"/></clipPath>
<filter id="blur1" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="14 9"/></filter><filter id="blur2" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="10 5"/></filter>
<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fbfae" stop-opacity="0"/><stop offset=".55" stop-color="#7fa391" stop-opacity=".015"/><stop offset="1" stop-color="#7fa391" stop-opacity=".05"/></linearGradient>
<linearGradient id="beamg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{GROUND}"><stop offset="0" stop-color="#fde68a" stop-opacity=".30"/><stop offset=".5" stop-color="#fde68a" stop-opacity=".12"/><stop offset="1" stop-color="#fde68a" stop-opacity="0"/></linearGradient>
<filter id="beamblur" x="-30%" y="-10%" width="160%" height="120%"><feGaussianBlur stdDeviation="9"/></filter></defs>
<g clip-path="url(#clip)">
<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#sky)"/>
{tiled(far, "far", tile_w)}
{"".join(araras)}
{toucan_svg}
{fog_far}
{"".join(fireflies)}
{tiled(mid_trees, "midl", tile_w)}
{sloth_svg}
{tiled(near, "near", near_w)}
<g>{"".join(jag)}</g>
{rays_svg}
{fog_low}
</g>
</svg>
'''
svg = svg.replace("</style>", "".join(f".{k}{{fill:{c}}}" for c, k in COLOR_CLASSES.items()) + "</style>", 1)
with open("onca-banner.svg", "w") as fh:
    fh.write(svg)
print(f"onca-banner.svg gerado: {len(svg) / 1024:.0f} KB | chão: {ground_speed:.0f}px/s")
