"""RViz sahnesi: çim, çiçekler, toprak, ev, ağıl (inekler, saman), köpek, ağaçlar, hayvanlar,
su deposu, pompa kulübesi, borular ve parsel vanaları (ROS'tan bağımsız, test edilebilir). Sorumlu: Kişi D.

Parsel konumları parcels.yaml'dan gelir; sahne onların çevresine yerleştirilir.
Borular ve vana kolları vanadan su akarken mavi, akmazken gri çizilir.
Her öğe bir sözlüktür: {"ns", "type", "pos", "scale", "color", "points", "text"};
valve_viz_node bunları Marker'a çevirir.
type: cube | cylinder | sphere | triangles | lines | spheres (aynı renkte çok küre) | text
"""
import random

GRASS = (0.36, 0.62, 0.26)
TUFT_DARK = (0.20, 0.50, 0.15)
TUFT_LIGHT = (0.50, 0.80, 0.30)
SOIL = (0.55, 0.40, 0.25)
WALL = (1.00, 0.84, 0.30)
ROOF = (0.90, 0.15, 0.10)
DOOR = (0.45, 0.25, 0.10)
WINDOW = (0.55, 0.85, 1.00)
TRUNK = (0.42, 0.27, 0.13)
LEAVES = (0.16, 0.46, 0.18)
WATER = (0.20, 0.55, 0.95)
PUMP_WALL = (0.15, 0.30, 0.60)
PUMP_ROOF = (0.35, 0.35, 0.40)
PIPE_IDLE = (0.45, 0.45, 0.45)
VALVE_BODY = (0.80, 0.10, 0.10)
FLOWERS = [(1.00, 0.85, 0.10), (1.00, 0.45, 0.70), (1.00, 1.00, 1.00)]
CHICK = (1.00, 0.88, 0.20)
BEAK = (1.00, 0.50, 0.05)
BLACK = (0.05, 0.05, 0.05)
CAT = (0.95, 0.55, 0.20)
CAT_EYE = (0.30, 0.80, 0.30)
FENCE = (0.55, 0.38, 0.20)
COW = (0.97, 0.97, 0.95)
MUZZLE = (1.00, 0.70, 0.75)
HAY = (0.88, 0.76, 0.35)
TEXT = (1.00, 1.00, 1.00)
BANNER = (0.10, 0.10, 0.35)
DOG = (0.55, 0.35, 0.18)
DOG_DARK = (0.33, 0.20, 0.10)
DOG_LIGHT = (0.88, 0.74, 0.55)
COLLAR = (0.85, 0.10, 0.10)

PARCEL_SIZE = 1.8
FLOW_EPS = 0.5          # L/dk; bunun üstü "su akıyor"
TREES = [(-2.6, -1.8), (-3.2, 1.0), (-4.6, -3.6), (4.4, 5.4), (-1.0, 5.6), (1.8, 5.8), (3.8, -2.9)]
PEN = (4.4, 7.6, -1.4, 2.0)          # ağıl: x_min, x_max, y_min, y_max
DOG_POS = (3.7, 3.5)


def pipe_color(flow_lpm):
    """Vanadan su akıyorsa boru mavi, akmıyorsa gri."""
    return WATER if flow_lpm > FLOW_EPS else PIPE_IDLE


def field_bounds(parcels, size=PARCEL_SIZE):
    """Tarlanın sınırları: (x_min, x_max, y_min, y_max)."""
    xs = [p["position"]["x"] for p in parcels]
    ys = [p["position"]["y"] for p in parcels]
    h = size / 2.0
    return min(xs) - h, max(xs) + h, min(ys) - h, max(ys) + h


def house_center(parcels):
    """Ev tarlanın sol üst köşesine yakın."""
    x0, _, _, y1 = field_bounds(parcels)
    return x0 - 1.7, y1 + 1.1


def valve_position(parcel, cx, cy):
    """Parsel vanası: parselin tarla ortasına bakan iç köşesinde, kol borusunun girdiği yerde."""
    x, y = parcel["position"]["x"], parcel["position"]["y"]
    sx = 1.0 if cx > x else -1.0
    return x + sx * 0.6, y


def roof_triangles(w, d, h):
    """w (x) x d (y) tabanlı, h yüksekliğinde beşik çatı. Yerel koordinatta üçgen köşeleri (6 üçgen)."""
    a, b = (-w / 2, -d / 2, 0.0), (w / 2, -d / 2, 0.0)
    c, e = (w / 2, d / 2, 0.0), (-w / 2, d / 2, 0.0)
    r1, r2 = (-w / 2, 0.0, h), (w / 2, 0.0, h)
    return [a, e, r1, b, c, r2,      # iki üçgen alın
            a, b, r2, a, r2, r1,     # ön eğim
            e, c, r2, e, r2, r1]     # arka eğim


def _item(ns, mtype, pos, scale, color, points=None, text=""):
    return {"ns": ns, "type": mtype, "pos": pos, "scale": scale, "color": color,
            "points": list(points or []), "text": text}


def label(text, x, y, z, size=0.18, color=TEXT):
    """Nesnenin ön yüzüne, hemen önüne yazılan etiket (varsayılan beyaz)."""
    return _item("scene_labels", "text", (x, y, z), (0.0, 0.0, size), color, text=text)


def _free(x, y, blocked):
    return not any(a <= x <= b and c <= y <= d for a, b, c, d in blocked)


def scatter(n, blocked, seed, area=(-7.0, 9.0, -7.0, 9.0), z=0.0):
    """Engellenmiş dikdörtgenlerin dışına n nokta serpiştirir (seed ile hep aynı yerler)."""
    rng = random.Random(seed)
    pts = []
    while len(pts) < n:
        x, y = rng.uniform(area[0], area[1]), rng.uniform(area[2], area[3])
        if _free(x, y, blocked):
            pts.append((x, y, z))
    return pts


def chick(x, y):
    """Civciv: gövde, kafa, gaga, iki göz (+x yönüne bakıyor)."""
    return [
        _item("scene_chick", "sphere", (x, y, 0.11), (0.26, 0.22, 0.22), CHICK),
        _item("scene_chick", "sphere", (x + 0.12, y, 0.27), (0.16, 0.16, 0.16), CHICK),
        _item("scene_chick", "cube", (x + 0.21, y, 0.26), (0.06, 0.04, 0.04), BEAK),
        _item("scene_chick", "spheres", (0.0, 0.0, 0.0), (0.03, 0.03, 0.03), BLACK,
              [(x + 0.18, y + 0.05, 0.30), (x + 0.18, y - 0.05, 0.30)]),
    ]


def cat(x, y):
    """Yatan turuncu kedi: gövde, bacaklar, kafa, kulaklar, gözler, kuyruk (+x yönüne bakıyor)."""
    items = [
        _item("scene_cat", "sphere", (x, y, 0.17), (0.55, 0.28, 0.28), CAT),
        _item("scene_cat", "sphere", (x + 0.33, y, 0.33), (0.26, 0.26, 0.24), CAT),
        _item("scene_cat", "spheres", (0.0, 0.0, 0.0), (0.04, 0.04, 0.04), CAT_EYE,
              [(x + 0.45, y + 0.06, 0.36), (x + 0.45, y - 0.06, 0.36)]),
        _item("scene_cat", "lines", (0.0, 0.0, 0.0), (0.06, 0.0, 0.0), CAT,
              [(x - 0.25, y, 0.17), (x - 0.45, y, 0.30), (x - 0.50, y + 0.12, 0.45)]),
    ]
    for dy in (0.08, -0.08):
        items.append(_item("scene_cat", "cube", (x + 0.33, y + dy, 0.48), (0.07, 0.06, 0.09), CAT))
    for dx in (0.15, -0.15):
        for dy in (0.08, -0.08):
            items.append(_item("scene_cat", "cylinder", (x + dx, y + dy, 0.06), (0.07, 0.07, 0.12), CAT))
    return items


def cow(x, y, facing=1.0):
    """Siyah benekli inek. facing=+1: +x yönüne, -1: -x yönüne bakar."""
    f = facing
    items = [
        _item("scene_cow", "sphere", (x, y, 0.55), (0.95, 0.48, 0.50), COW),
        _item("scene_cow", "cube", (x + f * 0.55, y, 0.72), (0.30, 0.26, 0.30), COW),
        _item("scene_cow", "cube", (x + f * 0.72, y, 0.66), (0.08, 0.22, 0.14), MUZZLE),
        _item("scene_cow", "spheres", (0.0, 0.0, 0.0), (0.04, 0.04, 0.04), BLACK,
              [(x + f * 0.69, y + 0.08, 0.79), (x + f * 0.69, y - 0.08, 0.79)]),
        _item("scene_cow", "spheres", (0.0, 0.0, 0.0), (0.18, 0.12, 0.14), BLACK,      # benekler
              [(x - f * 0.15, y + 0.22, 0.62), (x + f * 0.18, y - 0.22, 0.55), (x - f * 0.05, y, 0.80)]),
        _item("scene_cow", "lines", (0.0, 0.0, 0.0), (0.04, 0.0, 0.0), COW,          # kuyruk
              [(x - f * 0.46, y, 0.62), (x - f * 0.52, y, 0.30)]),
    ]
    for dy in (0.10, -0.10):
        items.append(_item("scene_cow", "cube", (x + f * 0.55, y + dy, 0.90), (0.04, 0.04, 0.10), BLACK))
    for dx in (0.28, -0.28):
        for dy in (0.14, -0.14):
            items.append(_item("scene_cow", "cylinder", (x + dx, y + dy, 0.18), (0.10, 0.10, 0.36), BLACK))
    return items


def fence(x0, x1, y0, y1, step=0.8):
    """Ağıl çiti: köşe ve ara direkler + iki sıra tahta, güney kenarında kapı boşluğu."""
    items = []
    gate = (x0 + x1) / 2.0
    for z in (0.18, 0.38):
        items.append(_item("scene_fence", "lines", (0.0, 0.0, 0.0), (0.05, 0.0, 0.0), FENCE,
                           [(gate + 0.4, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, y0, z),
                            (gate - 0.4, y0, z)]))
    posts = []
    x = x0
    while x <= x1 + 1e-6:
        posts += [(x, y0), (x, y1)]
        x += step
    y = y0 + step
    while y < y1 - 1e-6:
        posts += [(x0, y), (x1, y)]
        y += step
    for px, py in posts:
        if not (py == y0 and abs(px - gate) < 0.35):
            items.append(_item("scene_fence", "cylinder", (px, py, 0.25), (0.08, 0.08, 0.5), FENCE))
    return items


def dog(x, y, facing=-1.0):
    """Kahverengi köpek: gövde, bacaklar, kafa, burun, sarkık kulaklar, tasma, kuyruk.
    facing=-1: -x yönüne (tarlaya) bakar."""
    f = facing
    items = [
        _item("scene_dog", "sphere", (x, y, 0.32), (0.62, 0.26, 0.28), DOG),
        _item("scene_dog", "sphere", (x + f * 0.36, y, 0.52), (0.24, 0.22, 0.22), DOG),
        _item("scene_dog", "cube", (x + f * 0.50, y, 0.48), (0.14, 0.12, 0.10), DOG_LIGHT),
        _item("scene_dog", "sphere", (x + f * 0.58, y, 0.50), (0.05, 0.05, 0.05), BLACK),
        _item("scene_dog", "spheres", (0.0, 0.0, 0.0), (0.04, 0.04, 0.04), BLACK,
              [(x + f * 0.45, y + 0.06, 0.58), (x + f * 0.45, y - 0.06, 0.58)]),
        _item("scene_dog", "cube", (x + f * 0.22, y, 0.43), (0.06, 0.25, 0.08), COLLAR),
        _item("scene_dog", "lines", (0.0, 0.0, 0.0), (0.05, 0.0, 0.0), DOG,
              [(x - f * 0.30, y, 0.36), (x - f * 0.42, y, 0.50), (x - f * 0.40, y, 0.62)]),
    ]
    for dy in (0.12, -0.12):
        items.append(_item("scene_dog", "cube", (x + f * 0.33, y + dy, 0.50), (0.06, 0.04, 0.16), DOG_DARK))
    for dx in (0.20, -0.20):
        for dy in (0.09, -0.09):
            items.append(_item("scene_dog", "cylinder", (x + dx, y + dy, 0.11), (0.08, 0.08, 0.22), DOG))
    return items


def hay(x, y):
    """Saman: üst üste dikdörtgen balyalar ve yanında yuvarlak bir rulo."""
    return [
        _item("scene_hay", "cube", (x, y, 0.18), (0.6, 0.4, 0.36), HAY),
        _item("scene_hay", "cube", (x + 0.62, y, 0.18), (0.6, 0.4, 0.36), HAY),
        _item("scene_hay", "cube", (x + 0.31, y, 0.54), (0.6, 0.4, 0.36), HAY),
        _item("scene_hay", "cylinder", (x + 1.4, y + 0.1, 0.3), (0.6, 0.6, 0.6), HAY),
    ]


def scene_items(parcels, flows, time_scale=1.0):
    """parcels: parcels.yaml listesi; flows: {parcel_id: anlık debi L/dk};
    time_scale > 1 ise ekrana hızlandırılmış demo yazısı eklenir."""
    x0, x1, y0, y1 = field_bounds(parcels)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    hx, hy = house_center(parcels)
    px, py = cx, y0 - 2.2
    dgx, dgy = DOG_POS

    items = [
        _item("scene_grass", "cube", (cx, cy, -0.04), (16.0, 16.0, 0.02), GRASS),
        _item("scene_soil", "cube", (cx, cy, -0.025), (x1 - x0 + 0.4, y1 - y0 + 0.4, 0.01), SOIL),
    ]

    # Çim tutamları ve çiçekler: tarla, binalar, depo ve hayvanların üstüne düşmez
    blocked = [(x0 - 0.4, x1 + 0.4, y0 - 0.4, y1 + 0.4),        # tarla
               (hx - 1.0, hx + 1.0, hy - 1.9, hy + 0.8),        # ev ve önündeki hayvanlar
               (px - 0.8, px + 1.7, py - 0.8, py + 0.8),        # pompa kulübesi ve depo
               (cx - 0.2, cx + 0.2, py, y0),                    # ana boru
               (dgx - 0.6, dgx + 0.6, dgy - 0.3, dgy + 0.3),    # köpek
               (4.0, 6.4, 2.2, 3.1)]                            # saman
    items.append(_item("scene_tufts", "spheres", (0.0, 0.0, 0.0), (0.16, 0.16, 0.07), TUFT_DARK,
                       scatter(160, blocked, seed=1, z=-0.02)))
    items.append(_item("scene_tufts", "spheres", (0.0, 0.0, 0.0), (0.12, 0.12, 0.06), TUFT_LIGHT,
                       scatter(140, blocked, seed=2, z=-0.02)))
    for k, color in enumerate(FLOWERS):
        items.append(_item("scene_flowers", "spheres", (0.0, 0.0, 0.0), (0.08, 0.08, 0.08), color,
                           scatter(30, blocked + [PEN], seed=10 + k, z=0.01)))

    # Çiftlik evi (ön yüzü tarlaya, -y yönüne bakıyor)
    items += [
        _item("scene_house", "cube", (hx, hy, 0.5), (1.6, 1.2, 1.0), WALL),
        _item("scene_roof", "triangles", (hx, hy, 1.0), (1.0, 1.0, 1.0), ROOF,
              roof_triangles(1.8, 1.4, 0.6)),
        _item("scene_door", "cube", (hx, hy - 0.61, 0.3), (0.3, 0.02, 0.6), DOOR),
        _item("scene_window", "cube", (hx + 0.5, hy - 0.61, 0.6), (0.3, 0.02, 0.25), WINDOW),
        _item("scene_window", "cube", (hx - 0.5, hy - 0.61, 0.6), (0.3, 0.02, 0.25), WINDOW),
    ]

    # Evin önünde civcivler ve kedi
    for dx, dy in ((0.9, -1.2), (1.2, -1.0), (1.1, -1.5)):
        items += chick(hx + dx, hy + dy)
    items += cat(hx - 0.5, hy - 1.3)

    # Ağıl, inekler ve saman (tarlanın doğusu); tarlanın yanında köpek
    items += fence(*PEN)
    items += cow(5.3, 0.9, facing=1.0)
    items += cow(6.6, -0.4, facing=-1.0)
    items += cow(6.4, 1.3, facing=-1.0)
    items += dog(dgx, dgy)
    items += hay(4.5, 2.6)

    for tx, ty in TREES:
        items.append(_item("scene_trunk", "cylinder", (tx, ty, 0.4), (0.18, 0.18, 0.8), TRUNK))
        items.append(_item("scene_leaves", "sphere", (tx, ty, 1.05), (0.9, 0.9, 0.9), LEAVES))

    # Kule üstünde su deposu: pompasız, cazibeyle akar
    items += [
        *water_tower(px, py, any(f > FLOW_EPS for f in flows.values())),
    ]

    # Borular: pompadan tarlanın ortasından geçen ana hat, her parsele bir kol ve kolun ucunda vana
    any_flow = any(f > FLOW_EPS for f in flows.values())
    top_y = max(p["position"]["y"] for p in parcels)
    items.append(_item("scene_pipe_main", "lines", (0.0, 0.0, 0.0), (0.06, 0.0, 0.0),
                       WATER if any_flow else PIPE_IDLE,
                       [(px, py + 0.35, 0.06), (cx, top_y, 0.06)]))
    for p in parcels:
        x, y = p["position"]["x"], p["position"]["y"]
        vx, vy = valve_position(p, cx, cy)
        state = pipe_color(flows.get(p["id"], 0.0))
        items += [
            _item("scene_pipe_branch", "lines", (0.0, 0.0, 0.0), (0.06, 0.0, 0.0), state,
                  [(cx, y, 0.06), (x, y, 0.06)]),
            _item("scene_valve", "cylinder", (vx, vy, 0.09), (0.18, 0.18, 0.14), VALVE_BODY),
            _item("scene_valve_handle", "cylinder", (vx, vy, 0.2), (0.26, 0.26, 0.03), state),
        ]
    if time_scale > 1.0:
        # Ekranin ustunde gorunsun diye kameradan bakinca tarlanin arkasina, yuksege; golgeli beyaz yazi
        for txt, z, size in (("HIZLANDIRILMIS DEMO x%g" % time_scale, 3.0, 1.2),
                             ("1 dakika = %g dakika" % time_scale, 2.0, 0.6)):
            items.append(label(txt, cx - 4.07, cy - 4.07, z - 0.12, size=size, color=BANNER))  # golge
            items.append(label(txt, cx - 4.0, cy - 4.0, z, size=size, color=TEXT))
    return items
def water_tower(px, py, flowing): import math; H = 1.3; st = (0.55, 0.57, 0.62); c = [(px - 0.32, py - 0.32), (px + 0.32, py - 0.32), (px + 0.32, py + 0.32), (px - 0.32, py + 0.32)]; ring = c + c[:1]; fan = [p for i in range(16) for p in ((0.0, 0.0, 0.32), (0.5 * math.cos(i * math.pi / 8), 0.5 * math.sin(i * math.pi / 8), 0.0), (0.5 * math.cos((i + 1) * math.pi / 8), 0.5 * math.sin((i + 1) * math.pi / 8), 0.0))]; return [_item("scene_tower", "cylinder", (x, y, H / 2), (0.1, 0.1, H), st) for x, y in c] + [_item("scene_tower", "lines", (0.0, 0.0, 0.0), (0.03, 0.0, 0.0), st, [(x, y, z) for (x, y), z in zip(ring, zs)]) for zs in ((0.1, 0.7, 0.1, 0.7, 0.1), (0.7, 1.25, 0.7, 1.25, 0.7))] + [_item("scene_tower", "cube", (px, py, H + 0.03), (0.95, 0.95, 0.06), (0.30, 0.32, 0.36)), _item("scene_pipe_main", "lines", (0.0, 0.0, 0.0), (0.06, 0.0, 0.0), WATER if flowing else PIPE_IDLE, [(px, py + 0.35, H), (px, py + 0.35, 0.06)]), _item("scene_tank", "cylinder", (px, py, H + 0.56), (0.9, 0.9, 1.0), (0.30, 0.62, 0.90))] + [_item("scene_tank", "cylinder", (px, py, H + z), (0.93, 0.93, 0.04), (0.16, 0.38, 0.66)) for z in (0.3, 0.8)] + [_item("scene_tank", "triangles", (px, py, H + 1.06), (1.0, 1.0, 1.0), (0.20, 0.30, 0.45), fan), label("SU DEPOSU", px, py - 0.6, H + 1.95, size=0.22), label("POMPASIZ: CAZIBE ILE AKAR", px, py - 0.6, H + 1.7, size=0.15)]
