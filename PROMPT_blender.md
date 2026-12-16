# Retrotendo v2 : rendus Blender

> À coller dans une session Claude Code **qui a le MCP Blender**, sur ce PC. Toutes les cotes sont en mm.

## 1. Ta mission

La coque de ma console rétro **Retrotendo v2** est déjà modélisée, testée et exportée. Il ne manque que les **rendus Blender**.
Tu ne modifies **ni la géométrie ni les scripts** : tu importes les STL, tu poses les matériaux, l'éclairage et les caméras, et tu rends les images.

**Travaille uniquement dans** le dossier du dépôt (celui de ce fichier).
- Tu **lis** : `Export\*.stl`, `Export\composants\*.stl`, `Export\scene.json`, `parametres.py`, `LISEZMOI.md`, `plan_montage.html`.
- Tu **écris** seulement : `Retrotendo_v2.blend`, le dossier `Rendus\`, le script `rendus_blender.py`, et les images de `plan_images\` listées au point 5.
- Ne touche à rien d'autre, et à rien en dehors de `V2`.

Blender est installé en versions 4.4, 4.5 et 5.2. Utilise celle que le MCP pilote. Si le MCP Blender ne répond pas, dis-le et arrête-toi : n'essaie pas de contourner.

## 2. Ce que contient le modèle

La console fait **252 × 205 × 116 mm**. Repère : X = largeur, Y = profondeur (la **façade est à Y = -102,5**, l'arrière à Y = +102,5), Z = hauteur, **sol à Z = 0**.
Les STL sont en mm : importe-les avec une échelle de 0,001 (ou règle la scène en mm). **Chaque pièce est déjà à sa place dans l'assemblage** : ne déplace rien, sauf pour les vues éclatées.

`Export\scene.json` donne la liste complète : pour chaque pièce son fichier, sa couleur (`jaune` ou `noir`) et sa moitié (`dessus` ou `dessous`) ; pour chaque composant son fichier et sa moitié.

### Pièces imprimées (`Export\`)
| Fichier | Couleur | Rôle |
|---|---|---|
| `Dessous.stl` | noir | moitié basse, du sol (Z 6) à la ligne jaune/noir (Z 52) |
| `Dessus.stl` + `Dessus_noir.stl` | jaune + noir | moitié haute, de Z 52 à Z 116, en une seule pièce. Les motifs noirs sont incrustés dans les 0,8 derniers mm du toit : cadres autour des 2 fentes, grand éclair |
| `PanneauScene_jaune.stl` + `PanneauScene_noir.stl` | jaune + noir | panneau « Pikachu et l'herbe » encastré à fleur dans la façade, posé sur la ligne |
| `Bague_power_noire.stl` | noir | bague Ø 30 autour du bouton, en façade à droite |
| `Capuchon_power_jaune.stl` + `Capuchon_power_noir.stl` | jaune + noir | capuchon du bouton avec son éclair |
| `Support_SN_et_SSD.stl`, `Support_GB_et_hub.stl` | noir | plaques vissées sous les berceaux des Operators (à l'intérieur) |
| `Pieds_x4.stl` | noir | **exception** : 4 pieds posés à plat à l'origine. Sépare-les et place-les aux 4 positions `pieds` de `scene.json`, de Z 0 à Z 6 (le petit téton vers le haut, dans le fond) |

Ignore les `Coupon_*.stl` : ce sont des pièces de test.

### Matériel, en volumes simples (`Export\composants\`)
Carte mère, ports, ventirad, RAM, PicoPSU, SN Operator, GB Operator, SSD, hub, prises keystone, bouton, jack.
Les fichiers `Fiche_*.stl` sont des **zones à garder libres** pour les câbles : ne les affiche pas dans les rendus.

## 3. Matériaux

- **PETG jaune** : `#F5B800`, légèrement brillant (rugosité vers 0,35), comme une pièce imprimée. Un léger relief de couches horizontales de 0,2 mm sur les parois verticales est un plus, sans exagérer.
- **PETG noir** : `#1A1A1A`, même finition. Garde-le lisible : il ne doit pas devenir un aplat noir sans relief.
- **Toit du dessus** : imprimé face visible contre le plateau PEI texturé, donc avec un grain fin et un léger scintillement, comme le panneau de la façade.
- **Composants** : couleurs simples et mates. Carte vert foncé, ventirad gris aluminium, RAM verte, Operators blanc cassé, SSD et hub gris bleuté, prises keystone blanches, métal gris pour le bouton et le jack.

## 4. Éclairage et cadrage

- Rendu Cycles, fond de studio clair et neutre (sol + fond arrondi), ombres douces. Trois sources : principale en haut à gauche de la caméra, débouchage à droite, contre-jour.
- Caméra en perspective, focale de 70 à 85 mm, pour éviter la déformation. La console occupe environ 75 % de l'image.
- Images en **1920 × 1280**, PNG. Assez d'échantillons et de débruitage pour une image propre.

## 5. Les images à produire

### Dans `Rendus\`
| Fichier | Contenu |
|---|---|
| `console_fermee_avant.png` | Console fermée, vue de 3/4 avant gauche, un peu au-dessus : on voit la façade (panneau, bouton, prises keystone, ligne jaune/noir) et le dessus (2 fentes, éclair) |
| `console_fermee_arriere.png` | Console fermée, 3/4 arrière : ports, jack, aérations |
| `console_fermee_face.png` | Vue de face, presque à hauteur de la console |
| `console_sans_dessus.png` | **Sans le dessus** : le dessous avec la carte et tout le matériel du bas. Les Operators, le SSD, le hub et les 2 plaques support restent affichés à leur place, comme s'ils flottaient : on doit comprendre l'empilement |
| `console_eclatee.png` | Vue éclatée verticale : dessous + matériel du bas, puis plaques support + SSD + hub, puis Operators, puis dessus. Panneau, bague et capuchon décalés vers l'avant |

« Sans le dessus » veut dire : masquer toutes les pièces dont la moitié est `dessus` **sauf** les 2 plaques support, et garder les composants des deux moitiés (sauf les `Fiche_*`).

### Dans `plan_images\` (remplace les images actuelles, mêmes noms)
Le plan de montage `plan_montage.html` utilise déjà ces noms. Garde le même contenu qu'aujourd'hui, en plus beau. Regarde les images existantes avant de les refaire.

| Fichier | Contenu |
|---|---|
| `vue_fermee.png`, `vue_sans_dessus.png`, `vue_dessus_retourne.png` | utilisées par `LISEZMOI.md` : console fermée, sans le dessus, dessus seul retourné (posé sur son toit, on voit les 2 berceaux) |
| `etape1.png` | le dessous seul |
| `etape2.png` | le dessous avec la carte et ses composants |
| `etape3.png` | + les 2 prises keystone et le jack |
| `etape4.png` | le dessus retourné, avec le bouton, la bague, le capuchon et le panneau |
| `etape5.png` | le dessus retourné avec les 2 Operators dans leurs berceaux |
| `etape6.png` | idem, avec les 2 plaques support, le SSD et le hub présentés 30 mm au-dessus de leur place |
| `etape7.png` | le dessus et ce qu'il porte, 75 mm au-dessus du dessous équipé |

« Retourné » = pivoté de 180° autour de l'axe X, donc posé sur le toit.

## 6. Méthode

1. Lis `Export\scene.json` et `LISEZMOI.md`.
2. Écris **un seul script** `rendus_blender.py` qui reconstruit toute la scène depuis les STL (import, collections « dessous », « dessus », « matériel », matériaux, lumières, caméras) et rend chaque image. Je dois pouvoir le relancer après une modification des STL.
3. Enregistre la scène dans `Retrotendo_v2.blend`.
4. **Regarde chaque image rendue** avant de la déclarer bonne. Vérifie :
   - la façade est bien devant (panneau et bouton visibles), les ports à l'arrière ;
   - le noir est en bas et le jaune en haut, la ligne à 52 mm ;
   - les 4 pieds touchent le sol, aucune pièce ne flotte ou n'est doublée ;
   - les `Fiche_*` et les `Coupon_*` n'apparaissent pas ;
   - rien n'est coupé par le cadre.
5. Si un STL manque ou semble faux, ne le corrige pas : signale-le.

## 7. Règles

- Réponds en français, simplement.
- Ne modifie aucun fichier existant en dehors de ceux listés au point 1.
- À la fin, donne-moi la liste des images produites, et dis-moi ce que tu n'as pas pu vérifier.
