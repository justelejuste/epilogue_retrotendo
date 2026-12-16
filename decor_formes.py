"""Dessin net du décor (Pikachu et herbe), refait en courbes pour une buse de 0,4 mm.

Les positions sont en pixels de silhouette.png (1 px = 0,14 mm) ; le sol est à y = 446.
- Pikachu : contour lu au sous-pixel, coupé à ses vrais angles ; chaque morceau est droit (queue) ou lissé.
- Herbe et pousses : redessinées. Chaque brin est une courbe dont la largeur ne descend jamais sous BOUT.
formes() -> [(extérieur, [trous])] en mm, dans le même repère que console.contours_silhouette().
Les formes descendent 0,3 mm sous le sol (y = 0) : decor_seul.py les coupe droit en 3D.
"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import cv2
import numpy as np
from scipy.interpolate import CubicSpline, splev, splprep
from scipy.ndimage import distance_transform_edt, gaussian_filter1d

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import parametres as p

BOUT = 0.42          # largeur d'un brin à sa pointe (mm) : un passage de buse ; le pied en fait au moins 1,2
TIGE = 0.95          # tige des pousses (mm)
CREUX = 0.40         # un creux plus étroit est comblé (mm) : la buse le boucherait mal
TROU_MIN = 1.5       # un trou plus petit est comblé (mm2)
RES = 0.01           # finesse du dessin (mm)
SOL = 446            # 1re ligne de la bande noire

IMG = cv2.imread(str(ICI / "silhouette.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32)
sombre = IMG < 70
SOL_LU = int(np.where(sombre.mean(axis=1) > 0.9)[0][0])
rr, cc = np.where(sombre[:SOL_LU])
PPM = (SOL_LU - rr.min()) / p.SILHOUETTE_H                   # pixels par mm, comme console.charge_silhouette()
X0, LARG = cc.min(), cc.max() + 1 - cc.min()


def mm(x, y):
    return (x - X0 + 0.5) / PPM - LARG / PPM / 2, (SOL_LU - y - 0.5) / PPM


# ---------------------------------------------------------------- herbe : (x du pied, milieu, pointe, largeur au pied en px)
BRINS = [
    # touffe 1
    (34, (29, 428), (16, 418), 10), (38, (33, 420), (22, 403), 10), (42, (43, 416), (52, 392), 11),
    (46, (52, 423), (66, 408), 10), (50, (56, 435), (66, 430), 9),
    # touffe 2
    (75, (86, 402), (114, 360), 12), (131, (118, 396), (91, 368), 12), (104, (100, 420), (90, 404), 10),
    (157, (143, 388), (117, 349), 12), (136, (143, 396), (157, 364), 11),
    (161, (165, 385), (181, 329), 14), (173, (187, 402), (219, 374), 12),
    (183, (195, 427), (209, 407), 10), (192, (206, 435), (225, 424), 10),
    # entre les deux pousses
    (295, (291, 428), (285, 413), 10), (300, (302, 424), (308, 404), 11),
    # touffes 3 et 4
    (368, (374, 424), (395, 408), 15), (374, (386, 431), (403, 424), 11),
    (439, (435, 430), (426, 416), 10), (447, (448, 426), (454, 405), 11),
    (460, (467, 425), (487, 408), 15), (466, (478, 431), (495, 424), 11),
    # touffe 5 (à droite de Pikachu)
    (700, (706, 426), (727, 410), 14), (706, (717, 432), (732, 426), 10),
    (748, (745, 429), (740, 414), 10), (752, (754, 431), (761, 417), 10), (756, (761, 437), (772, 431), 9),
    # touffe 6
    (804, (797, 418), (779, 392), 11),
    (834, (820, 405), (789, 375), 13), (841, (829, 395), (810, 357), 12), (850, (843, 375), (815, 336), 13),
    (855, (848, 355), (828, 315), 13), (857, (867, 355), (893, 319), 13), (863, (872, 380), (889, 346), 11),
    (867, (883, 385), (909, 344), 13), (880, (889, 414), (911, 383), 11),
    (888, (903, 411), (929, 392), 11), (893, (907, 426), (927, 415), 10),
    (945, (943, 430), (939, 416), 10), (949, (953, 431), (961, 419), 10),
    # brin seul et touffe 7
    (979, (983, 430), (992, 412), 12),
    (1028, (1024, 435), (1008, 427), 11), (1032, (1029, 424), (1013, 410), 12), (1039, (1038, 423), (1029, 403), 12),
    # touffe 8
    (1119, (1115, 430), (1102, 416), 11), (1124, (1123, 425), (1114, 404), 11),
    (1157, (1146, 408), (1124, 379), 12), (1161, (1150, 385), (1124, 348), 12), (1173, (1163, 380), (1141, 341), 13),
    (1176, (1165, 331), (1129, 277), 13), (1174, (1180, 365), (1194, 323), 13), (1181, (1194, 366), (1224, 313), 14),
    (1187, (1196, 396), (1212, 361), 12), (1190, (1207, 396), (1236, 375), 12), (1192, (1204, 418), (1222, 403), 10),
    (1199, (1209, 432), (1223, 423), 10),
    # touffe 9
    (1247, (1254, 425), (1276, 409), 15), (1253, (1264, 431), (1280, 424), 11),
    (1298, (1297, 428), (1290, 410), 10), (1306, (1317, 415), (1349, 388), 20),
    (1311, (1322, 429), (1342, 414), 11), (1319, (1337, 436), (1361, 426), 11),
]
# pousses : tige (pied, milieu, haut) et feuilles (attache, pointe)
POUSSES = [
    ([(262, 452), (262, 428), (266, 411)], [((265, 414), (279, 399)), ((262, 427), (246, 417)), ((262, 437), (279, 426))]),
    ([(338, 452), (338, 428), (334, 409)], [((335, 412), (324, 395)), ((338, 425), (354, 412)), ((338, 437), (321, 427))]),
    ([(1071, 452), (1070, 428), (1074, 409)], [((1073, 412), (1086, 397)), ((1070, 425), (1055, 412)), ((1070, 437), (1087, 427))]),
]
FEUILLE = 0.62       # largeur / longueur

# ---------------------------------------------------------------- Pikachu : angles francs, dans l'ordre du contour
# (point, 1) : trait droit jusqu'à l'angle suivant ; (point, 0) : courbe lissée
ANGLES = [((541, 446), 0), ((534, 413), 0), ((528, 351), 0), ((674, 256), 0), ((661, 263), 0), ((683, 277), 1),
          ((734, 247), 0), ((744, 300), 1), ((698, 320), 1), ((706, 350), 1), ((686, 361), 1), ((690, 378), 1), ((678, 383), 1),
          ((680, 397), 1), ((665, 404), 0), ((641, 446), 0)]
ANGLES_TROU = [((616, 284), 0), ((677, 281), 1), ((658, 300), 1), ((685, 343), 1), ((667, 353), 1), ((676, 373), 1),
               ((668, 380), 1), ((670, 391), 1), ((664, 393), 0)]


def lisse(c, angles):
    """Contour fermé c (px) : coupé aux angles, chaque morceau devient une droite ou une courbe lissée."""
    n, nk = len(c), len(angles)
    k = [int(np.argmin(np.hypot(*(c - np.array(a)).T))) for a, _ in angles]
    tour = lambda: sum((k[(i + 1) % nk] - k[i]) % n for i in range(nk))
    if tour() != n:                                              # contour lu dans l'autre sens
        c, k = c[::-1], [n - 1 - i for i in k]
        if tour() != n:
            raise SystemExit("angles dans le désordre")

    def arc(i):
        return c[np.arange(k[i], k[i] + (k[(i + 1) % nk] - k[i]) % n + 1) % n]

    droites = {}                                                 # angle entre deux droites = leur intersection exacte
    for i, (_, droit) in enumerate(angles):
        if droit:
            q = arc(i)
            m = len(q) // 5
            vx, vy, x, y = cv2.fitLine(q[m:len(q) - m].astype(np.float32), cv2.DIST_L2, 0, 0.01, 0.01).ravel()
            droites[i] = (np.array([x, y], float), np.array([vx, vy], float))
    coins = []
    for i in range(nk):
        j, pt = (i - 1) % nk, c[k[i]].astype(float)
        if i in droites and j in droites:
            (a, u), (b, v) = droites[j], droites[i]
            t = np.linalg.solve(np.column_stack([u, -v]), b - a)
            if np.hypot(*(a + t[0] * u - pt)) < 2.5:
                pt = a + t[0] * u
        coins.append(pt)
    sortie = []
    for i, (_, droit) in enumerate(angles):
        a, b = coins[i], coins[(i + 1) % nk]
        if droit:
            sortie.append(a[None])
            continue
        q = arc(i)
        m = min(14, len(q) // 8)                                 # l'image arrondit les angles : on ignore leurs abords
        q = np.vstack([a, q[m:len(q) - m:6], b])
        poids = np.ones(len(q))
        poids[0] = poids[-1] = 50
        tck, _ = splprep(q.T, w=poids, s=len(q) * 0.20 ** 2, k=3)
        sortie.append(np.array(splev(np.linspace(0, 1, 200), tck)).T[:-1])
    return np.vstack(sortie)


def pikachu():
    f, (x0, x1, y0) = 12, (488, 752, 236)
    z = IMG[y0:SOL - 1, x0:x1]
    sous = np.full((8, x1 - x0), 220.0, np.float32)
    sous[:, 541 - x0:642 - x0] = 10                              # prolonge le corps sous le sol
    z = np.vstack([z, sous])
    z = cv2.GaussianBlur(cv2.resize(z, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC), (0, 0), f * 0.45)
    cs, h = cv2.findContours((z < 105).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    i = max((i for i in range(len(cs)) if h[0][i][3] < 0), key=lambda i: cv2.contourArea(cs[i]))
    t = max((j for j in range(len(cs)) if h[0][j][3] == i), key=lambda j: cv2.contourArea(cs[j]))
    px = lambda c: (c[:, 0, :] + 0.5) / f - 0.5 + (x0, y0)
    return lisse(px(cs[i]), ANGLES), lisse(px(cs[t]), ANGLES_TROU)


# ---------------------------------------------------------------- tracé
def brin(pied, milieu, pointe, large):
    q = np.array([(pied, SOL + 5), milieu, pointe], float)
    d = np.hypot(*np.diff(q, axis=0).T)
    t = np.array([0, d[0], d.sum()]) / d.sum()
    u = np.linspace(0, 1, 160)                                   # parabole passant par les 3 points
    c = sum(q[i][None] * np.prod([(u - t[j]) / (t[i] - t[j]) for j in range(3) if j != i], axis=0)[:, None] for i in range(3))
    return c, (BOUT * PPM + (large - BOUT * PPM) * (1 - u ** 1.8)) / 2


def formes():
    ox, oy, haut = -LARG / PPM / 2 - 2, -1.0, 32.0               # coin bas gauche du dessin
    W, H = int(-2 * ox / RES), int((haut - oy) / RES)
    sol = int(round(-oy / RES))
    toile = np.zeros((H, W), np.uint8)

    def remplit(q, v=1):
        q = (np.array([mm(x, y) for x, y in q]) - (ox, oy)) / RES - 0.5
        cv2.fillPoly(toile, [np.round(q * 16).astype(np.int32)], v, cv2.LINE_8, 4)

    def ruban(c, r):
        n = np.gradient(c, axis=0)
        n = np.column_stack([-n[:, 1], n[:, 0]]) / np.hypot(*n.T)[:, None]
        g, d = c + n * r[:, None], c - n * r[:, None]
        for i in range(len(c) - 1):                              # quadrilatère par quadrilatère : pas de trou si la courbe se recoupe
            remplit([g[i], g[i + 1], d[i + 1], d[i]])
        a = np.linspace(0, 2 * math.pi, 120)
        for k in range(0, len(c)):                               # disques tout du long : le bout s'arrondit sans bourrelet
            remplit(c[k] + r[k] * np.column_stack([np.cos(a), np.sin(a)]))

    ext, trou = pikachu()
    remplit(ext)
    remplit(trou, 0)
    for b in BRINS:
        ruban(*brin(*b))
    for tige, feuilles in POUSSES:
        c = CubicSpline([0, 0.6, 1], np.array(tige, float))(np.linspace(0, 1, 80))
        ruban(c, np.full(len(c), TIGE * PPM / 2))
        for a, b in feuilles:
            a, b = np.array(a, float), np.array(b, float)
            u = np.linspace(0, 1, 100)
            r = FEUILLE * np.hypot(*(b - a)) / 2 * np.sin(math.pi * (0.10 + 0.83 * u))
            ruban(a + (b - a) * u[:, None], r)

    # comble les creux trop étroits pour la buse (fermeture par un disque)
    ray, marge = CREUX / 2 / RES, 60
    m = np.pad(toile, marge)
    gros = distance_transform_edt(m == 0) <= ray
    m = (distance_transform_edt(gros) > ray)[marge:-marge, marge:-marge] | (toile > 0)
    f = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 4) > 0.5
    f[:sol - 30] = False
    cs, h = cv2.findContours(f.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)

    def poly(c):
        c = gaussian_filter1d(c[:, 0, :].astype(np.float32), 6, axis=0, mode="wrap")      # efface les marches des pixels du dessin
        c = cv2.approxPolyDP(c[:, None, :], 0.25, True)[:, 0, :]
        return [(ox + (x + 0.5) * RES, oy + (y + 0.5) * RES) for x, y in c.tolist()]

    return [(poly(c), [poly(cs[j]) for j in range(len(cs)) if h[0][j][3] == i and cv2.contourArea(cs[j]) * RES ** 2 >= TROU_MIN])
            for i, c in enumerate(cs) if h[0][i][3] < 0]


def apercu(chemin, ech=24):
    fs, L, k = formes(), LARG / PPM, 4
    im = np.full((int(33 * ech) * k, int((L + 4) * ech) * k, 3), (0, 196, 247), np.uint8)
    for ext, trous in fs:
        t = [np.round(np.array([(x + L / 2 + 2, 31 - y) for x, y in q]) * ech * k * 16).astype(np.int32) for q in [ext] + trous]
        cv2.fillPoly(im, t, (16, 16, 16), cv2.LINE_8, 4)
    im[31 * ech * k:] = (0, 196, 247)
    cv2.imwrite(str(chemin), cv2.resize(im, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA))
    print(len(fs), "éléments,", sum(len(e) + sum(map(len, t)) for e, t in fs), "points,", sum(len(t) for _, t in fs), "trous")


if __name__ == "__main__":
    print(f"{PPM:.3f} px/mm, sol à y = {SOL_LU}")
    apercu(sys.argv[1] if len(sys.argv) > 1 else "apercu_formes.png")
