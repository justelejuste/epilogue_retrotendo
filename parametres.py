"""Retrotendo v2 : toutes les cotes (mm). Coque en 2 pièces, disposition A (SN devant, GB derrière).

Repère : X = largeur (gauche -> droite, vu de face), Y = profondeur (façade -> arrière), Z = hauteur.
Origine au centre de la console, au niveau du sol (sous les pieds).

Chaque valeur porte son origine : [mesuré] relevé sur le vrai matériel, [officiel] fiche du fabricant,
[estimé] valeur de la v1 à confirmer avec releve_mesures.html (lettre entre parenthèses), [choix] décision de conception.
"""

# ------------------------------------------------------------------ imprimante : Bambu Lab P1S
LIT = 256.0
# zones utiles, 2 mm de marge déduite : le coin avant gauche (18 x 28) est interdit
ZONES_P1S = [(236.0, 254.0), (254.0, 226.0)]      # (X, Y) : 238 x 256 ou 256 x 228, moins 2 mm

# ------------------------------------------------------------------ enveloppe [choix]
LARGEUR = 252.0            # X : carte 230 + 2 x 8,5 de jeu (colonnes de vissage) + 2 parois de 2,5
PROFONDEUR = 205.0         # Y
X_EXT = LARGEUR / 2
Y_AVANT = -PROFONDEUR / 2
Y_ARRIERE = PROFONDEUR / 2
PIED_H = 6.0
Z_BAS = PIED_H             # dessous de la coque
SOL = 2.5                  # épaisseur du fond
Z_SOL = Z_BAS + SOL
PAROI = 2.5                # parois des côtés et de l'arrière
PAROI_AV = 4.5             # façade : assez épaisse pour le panneau encastré (1,6) et la feuillure
TOIT = 2.4                 # toit du dessus (sous la plaque décor)
PLAQUE_EP = 1.6            # plaque décor (jaune et noir) sur le toit
PLAQUE_FUSIONNEE = True    # [choix du 30/11/2026] la plaque et le « Dessus » sont une seule pièce (toit de 4 mm) ;
                           # False = plaque à part, à coller sur le toit avec 4 pions, comme avant
Z_HAUT = 116.0             # dessus de la console, plaque comprise
Z_TOIT = Z_HAUT - PLAQUE_EP          # dessus du toit, sous la plaque décor
Z_PLAFOND = Z_TOIT - TOIT            # plafond intérieur
Z_COUPE = 52.0             # séparation dessous / dessus = ligne jaune / noir
CONGE_EXT = 4.0            # arrondi des 4 arêtes verticales
X_INT = X_EXT - PAROI                # demi-largeur intérieure (123,5)
Y_INT_AV = Y_AVANT + PAROI_AV        # face intérieure de la façade (-98)
Y_INT_AR = Y_ARRIERE - PAROI         # face intérieure de la paroi arrière (100)

# feuillure : lèvre du dessous qui entre dans le dessus
LEVRE_EP = 1.2
LEVRE_H = 3.0
JEU_LEVRE = 0.2            # PETG : un peu plus de jeu que la v1 (à vérifier avec le coupon de feuillure)

# ------------------------------------------------------------------ carte mère BTC B250C V1.2
CARTE_L = 230.0            # le long du bord des ports (X) [mesuré]
CARTE_P = 175.0            # [mesuré]
PCB_EP = 1.6
ENTRETOISE_H = 5.0         # [choix] comme la v1 (3 mm de composants sous la carte)
Z_PCB = Z_SOL + ENTRETOISE_H
Z_PCB_HAUT = Z_PCB + PCB_EP
Y_BORD_IO = Y_INT_AR       # bord des ports contre la paroi arrière
TROUS_CARTE = [(9, 20), (33, 224), (165.5, 224.4), (165.7, 65), (165.4, 19.7)]   # (u, v) [mesuré]
# ports arrière : v début, v fin, hauteur au-dessus du circuit [mesuré]
PORTS_ARRIERE = {"RJ45": (91.45, 108.55, 14), "USB3": (112.25, 125.75, 15), "USB2": (132.25, 145.75, 15),
                 "HDMI": (190.8, 206.2, 6), "PS2": (211.85, 226.15, 28.2)}
PORTS_PROF = {"RJ45": 21, "USB3": 18, "USB2": 18, "HDMI": 12, "PS2": 13}    # profondeur des blocs [estimé]
JEU_PORT = 1.0             # jeu autour de chaque port
DEGAGEMENT_FICHE = 3.0     # lamage extérieur autour de chaque port, pour le surmoulage des fiches
DEGAGEMENT_PROF = 1.5
VENTIRAD_UV = (84, 153)    # centre du processeur [mesuré]
VENTIRAD = (95, 95)        # encombrement (u, v) [officiel, arrondi]
VENTIRAD_HAUT = 42.0       # sommet au-dessus du circuit [estimé] (I1)
CHIPSET = dict(uv=(140, 30), taille=(40, 45), haut=7)                    # [estimé]
ATX24 = dict(uv=(165, 165), taille=(10, 52), haut=14)                    # [estimé]
PICOPSU = dict(uv=(165, 165), taille=(6, 52), haut=54)                   # sommet au-dessus du circuit [estimé] (B1)
P4 = dict(uv=(19, 197.5), taille=(12, 13), haut=12)                      # [estimé]
RAM = dict(u=(142.5, 157.5), v=(82, 222), haut=34)                       # 2 slots, axe du 1er à u 145,8 [estimé] (H)
RISERS = dict(u=(2, 108), v=(0, 18), haut=16)                            # [estimé]
SATA = dict(u=(160, 172), v=(95, 133), haut=8)                           # [estimé] (G)


def carte(u, v):
    """Coordonnées carte (u, v) -> coordonnées console (x, y)."""
    return (v - CARTE_L / 2, Y_BORD_IO - u)


# ------------------------------------------------------------------ Operators Epilogue [officiel]
SN = (185.0, 70.0, 37.0)
GB = (90.0, 35.0, 32.0)
JEU_OP = 0.5               # jeu par côté dans le berceau [mesuré : parfait pour le GB dans la v1]
JEU_OP_Z = 0.3             # jeu sous le plafond
BERCEAU_PAROI = 2.5
SUPPORT_EP = 3.0           # plaques support vissées sous les berceaux
Z_OP_HAUT = Z_PLAFOND - JEU_OP_Z
SN_XY = (-22.0, Y_INT_AV + 3.0 + JEU_OP + SN[1] / 2)      # berceau du SN adossé à la façade
PLACE_FICHE_USBC = 30.0    # longueur d'une fiche USB-C droite avec son manchon [estimé]
PLACE_COUDE = 10.0         # en plus, pour courber le câble
_SN_AR = SN_XY[1] + SN[1] / 2 + JEU_OP + BERCEAU_PAROI     # dos du berceau du SN
GB_XY = (-62.0, _SN_AR + PLACE_FICHE_USBC + PLACE_COUDE + BERCEAU_PAROI + JEU_OP + GB[1] / 2)
Z_SN_BAS = Z_OP_HAUT - SN[2]
Z_GB_BAS = Z_OP_HAUT - GB[2]
# prise USB-C : sur la grande face arrière, en bas. dist = distance à un bout (les deux bouts sont dégagés) [officiel]
USBC = {"SN": dict(dist=39.0, z=6.5), "GB": dict(dist=22.0, z=6.3)}
FICHE_USBC = (12.0, 7.0)   # section de la fiche avec son manchon
ENCOCHE_USBC = (14.0, 9.0)
# fentes des cartouches dans le toit et la plaque (centrées sur l'Operator) [estimé] (J, K)
FENTE_SN = (140.0, 24.0)
FENTE_GB = (60.0, 11.0)
FENTE_DECAL = {"SN": (0.0, 0.0), "GB": (0.0, 0.0)}        # décalage du centre de la fente (x, y)

# ------------------------------------------------------------------ stockage et USB
SSD = (100.0, 69.85, 7.0)          # Transcend SSD370S [officiel]
SSD_X0 = -114.0                    # bord gauche du SSD ; connecteur SATA à droite
SSD_RAIL_EP = 2.5
SSD_JEU = 0.3
HUB = (85.0, 28.0, 12.0)           # [estimé] (D)
HUB_DY = 0.0
KEYSTONE = dict(x=(-76.0, -50.0), z=38.0, larg=14.9, haut=19.4, paroi=2.0,      # découpe standard [mesuré]
                corps=(14.3, 34.9, 20.8), depasse=1.5)                          # prise [mesuré]
FICHE_HOTNOW = (16.0, 8.0, 40.0)   # surmoulage + départ du câble derrière la prise [estimé] (M)

# ------------------------------------------------------------------ façade
LIGNE_NOIRE_Z = Z_COUPE
PANNEAU_X = (-119.0, 79.0)         # panneau décor encastré : 198 x 58 x 1,6
PANNEAU_H = 58.0
PANNEAU_EP = 1.6
PANNEAU_PROF_NOIR = 0.8
SILHOUETTE_H = 54.0                # hauteur de la scène
EPAISSIR = 0.3                     # épaississement des traits fins
SCENE_SOL_SEUL = True              # seulement les formes posées au sol
POWER = (102.0, 81.0)              # x, z : dans la partie jaune
POWER_TROU_D = 16.2                # bouton Ø 16 [estimé] (L)
POWER_BAGUE_D = 30.0
POWER_CORPS = (22.0, 30.0)         # Ø de l'écrou, longueur derrière la façade [estimé] (L1, L2)
LEDS_X = (94.0, 102.0, 110.0)      # 3 LED de 3 mm sous le bouton ; mettre () pour ne pas percer
LED_Z = 42.0
LED_D = 3.2

# ------------------------------------------------------------------ arrière
JACK = dict(x=53.0, z=40.0, d=8.2, corps=(12.0, 22.0))    # entre l'USB 2.0 et le HDMI [estimé] (C, R)

# ------------------------------------------------------------------ visserie
INSERT_D = 4.0             # trou pour insert M3 à chaud (Ø ext. 4,5) [estimé] (N)
INSERT_PROF = 7.0
VIS_D = 3.4                # passage d'une vis M3
TETE_D = 6.2               # lamage d'une tête de vis M3
COUCHE = 0.2               # épaisseur d'une couche : l'appui des têtes s'imprime sans support (2 ponts droits, un carré, le trou)
# 4 colonnes de fermeture dans les 8,5 mm libres de chaque côté de la carte : (x, y)
X_COL = X_INT - 3.6
COLONNES = [(-X_COL, -8.0), (-X_COL, 80.0), (X_COL, -85.0), (X_COL, 80.0)]
COL_LARG = 10.0            # le long de Y
COL_X_INT = CARTE_L / 2 + 0.7                 # face de la colonne côté carte
Z_TETE_VIS = 45.0          # appui de la tête : vis M3 x 16 (10 de plastique + insert)
Z_BOSSAGE = Z_COUPE + LEVRE_H + 0.2           # dessous des bossages du dessus
BOSSAGE_H = 11.0
# plaques support : 4 vis M3 x 8 chacune, dans des bossages aux deux bouts des berceaux
BOSS_SN_Y = (-26.0, 27.0)  # par rapport au centre du SN
BOSS_GB_Y = (-12.0, 12.0)
BOSS_L = 9.0

# ------------------------------------------------------------------ aérations (fentes verticales de 4 mm)
VENT_L = 4.0
VENTS_HAUT_Z = (62.0, 102.0)
VENTS_BAS_Z = (22.0, 44.0)
VENTS_HAUT_DROITE = [-60 + 12 * i for i in range(11)]
VENTS_HAUT_GAUCHE = [6 + 12 * i for i in range(6)]
VENTS_HAUT_ARRIERE = [4 + 12 * i for i in range(9)]
VENTS_BAS_DROITE = [-60 + 12 * i for i in range(11)]
VENTS_BAS_GAUCHE = [-60, -48, -36, -24] + [6 + 12 * i for i in range(6)]

# ------------------------------------------------------------------ dessus : plaque décor (fusionnée ou non : PLAQUE_FUSIONNEE)
PLATEAU_SN = (160.0, 40.0)         # plaque noire autour de la fente SNES
PLATEAU_GB = (71.0, 27.0)
ECLAIR_PTS = [(0, 14), (7, 14), (3, 4), (9, 4), (-3, -14), (1, -1), (-5, -1)]
GRAND_ECLAIR = dict(x0=80.0, y0=0.0, ech_x=3.2, ech_y=6.6)
NOIR_PROF = 0.8                    # profondeur du noir depuis la face visible
PIONS_PLAQUE = [(105.0, -90.0), (105.0, 90.0), (-110.0, 90.0), (-110.0, -5.0)]   # bouts de filament 1,75 (plaque à part seulement)
PION_TROU = 2.0
PIEDS = [(-100.0, -78.0), (100.0, -78.0), (-100.0, 78.0), (100.0, 78.0)]
PIED_D = 22.0

# ------------------------------------------------------------------ filaments (AMS)
PALETTE = {"jaune": (1, (245, 184, 0)), "noir": (2, (26, 26, 26))}
