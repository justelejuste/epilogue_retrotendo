# Retrotendo V2

Console rétro de salon imprimée en 3D : un mini-PC (carte mère BTC B250C, Celeron G3900) et deux lecteurs de cartouches **Epilogue SN Operator** (Super Nintendo) et **GB Operator** (Game Boy), dans une coque jaune et noire de **252 × 205 × 116 mm**.

La coque est entièrement paramétrique : toutes les cotes sont dans un seul fichier Python, et des scripts reconstruisent les pièces, les testent, préparent le projet d'impression et dessinent les schémas.

![La console fermée](plan_images/vue_fermee.png)

> *[English version](README.md)*

## Sommaire

- [En bref](#en-bref)
- [Contenu du dépôt](#contenu-du-dépôt)
- [Matériel nécessaire](#matériel-nécessaire)
- [Imprimer](#imprimer)
- [Monter](#monter)
- [Câbler](#câbler)
- [Modifier les cotes](#modifier-les-cotes)
- [Les scripts](#les-scripts)
- [Ce qui reste à mesurer](#ce-qui-reste-à-mesurer)
- [Comment la coque est construite](#comment-la-coque-est-construite)
- [Points d'attention](#points-dattention)

## En bref

| | |
|---|---|
| Dimensions | 252 × 205 × 116 mm |
| Coque | 2 pièces : le **dessous** noir et le **dessus** jaune, avec ses motifs noirs imprimés dans le toit |
| Impression | Bambu Lab P1S avec AMS, PETG, buse 0,4, sans supports |
| Durée et filament | 5 plateaux, 22 h 59, 740 g (411 g de jaune, 330 g de noir) |
| Assemblage | Vissé : 17 inserts M3, 19 vis M3. Seuls les décors de façade et les pieds se collent |
| Contrôles | 153 tests automatiques sur le modèle, et contrôle des trous dans le G-code |

## Contenu du dépôt

```
├── README.md                  version anglaise
├── README.fr.md               ce fichier
├── parametres.py              TOUTES les cotes, en mm (c'est le fichier à modifier)
├── console.py                 le modèle 3D : construit les pièces, exporte STL et STEP
├── composants.py              volumes simplifiés du matériel (carte, Operators, SSD, prises…)
├── tests.py                   153 contrôles du modèle final
├── export_3mf.py              projet Bambu Studio en 5 plateaux, et tranchage en option
├── verifie_gcode.py           compare le G-code au modèle et signale les trous bouchés
├── images.py                  images de la notice (rendu sans Blender)
├── schema_*.py                schémas de la notice
├── decor_formes.py            décor de façade redessiné en courbes
├── decor_seul.py              variante : le décor noir seul, sur son propre plateau
├── guides_percage.py          guides pour rouvrir des trous (dessous imprimé avant le 30/11/2026)
├── entretoises_vis.py         entretoises pour des vis de fermeture plus longues
├── dispositions.py            les 3 dispositions intérieures comparées au départ
├── silhouette.png             dessin d'origine du décor de façade
├── plan_montage.html          plan de montage pas à pas, avec le schéma de câblage
├── releve_mesures.html        formulaire des cotes à mesurer sur votre matériel
├── PROMPT_blender.md          consignes pour faire des rendus Blender à partir des STL
├── requirements.txt           bibliothèques Python
├── reglages/
│   └── project_settings_P1S.config   réglages Bambu Studio de base (P1S, buse 0,4)
├── Export/
│   ├── Retrotendo_v2_corrige_P1S.3mf     LE PROJET À IMPRIMER (5 plateaux)
│   ├── Retrotendo_v2_assemblage.step     l'assemblage complet, pour un logiciel de CAO
│   ├── *.stl                             une pièce par fichier, à sa place dans l'assemblage
│   ├── Guides_percage_P1S.3mf, Entretoises_vis_P1S.3mf, Decor_net_P1S.3mf   pièces annexes
│   ├── composants/*.stl                  le matériel en volumes simples (pour les rendus)
│   ├── scene.json                        liste des pièces, couleurs et moitiés (pour les rendus)
│   └── tranchage.md                      durée et filament par plateau
├── plan_images/               images de la notice
└── dispositions/              images des 3 dispositions étudiées
```

Les fichiers `.html` ne s'affichent pas dans GitHub : téléchargez le dépôt (bouton **Code**, puis **Download ZIP**) et ouvrez-les dans votre navigateur.

## Matériel nécessaire

Tout ce qu'il faut en dehors de l'imprimante. Les références sont celles du prototype. Si vous en changez, mesurez la pièce et reportez ses cotes dans `parametres.py` (voir [Modifier les cotes](#modifier-les-cotes)).

### Électronique

| Article | Qté | Référence du prototype | Remarque |
|---|---|---|---|
| Carte mère | 1 | BTC B250C V1.2 | 230 × 175 mm. Ses 5 trous de fixation et ses ports arrière sont mesurés dans `parametres.py` |
| Processeur | 1 | Intel Celeron G3900 (socket LGA1151) | |
| Ventirad | 1 | Thermalright AXP90-X36 | 95 × 95 mm, 42 mm au-dessus de la carte au maximum |
| Mémoire | 1 | DDR4, 8 Go | |
| Alimentation interne | 1 | PicoPSU 160 W, avec son câble 4+4 broches et sa prise SATA | Se branche sur le connecteur 24 broches |
| Bloc secteur | 1 | LEICKE 12 V 10 A, fiche jack | |
| Prise jack 12 V | 1 | Celle fournie avec la PicoPSU | Trou de 8,2 mm dans la paroi arrière |
| SSD | 1 | Transcend SSD370S 2,5 pouces | 100 × 69,85 × 7 mm |
| Lecteur de cartouches Super Nintendo | 1 | Epilogue SN Operator, avec son câble USB-C | 185 × 70 × 37 mm |
| Lecteur de cartouches Game Boy | 1 | Epilogue GB Operator, avec son câble USB-C | 90 × 35 × 32 mm |
| Hub USB | 1 | Hub USB 2.0 ou plus, au moins 4 ports | Prévu à 85 × 28 × 12 mm au maximum. Voir [Points d'attention](#points-dattention) pour son alimentation |
| Prises USB de façade | 2 | Prises keystone USB 3.0 femelle-femelle | Découpe keystone standard de 14,9 × 19,4 mm |
| Bouton marche | 1 | Bouton poussoir de 16 mm, avec écrou | |
| LED | 3 | LED de 3 mm avec fils | Facultatif. Pour ne pas percer les trous, mettez `LEDS_X = ()` |

### Câbles et adaptateurs

| Article | Qté | Remarque |
|---|---|---|
| Câble USB-A mâle-mâle de 30 cm (HOTNOW) | 2 | Relie chaque prise keystone au hub |
| Adaptateur USB 2.0 interne : connecteur 9 broches vers USB-A femelle | 1 | Branche le hub sur le connecteur `F_USB2` de la carte |
| Câble SATA de données, 20 à 30 cm | 1 | Une fiche coudée côté SSD aide |
| Câble à 2 fils pour le bouton | 1 | Le prototype réutilise celui du petit bouton d'origine de la carte |

### Visserie et fixations

| Article | Qté | Où |
|---|---|---|
| Inserts M3 à chaud, diamètre extérieur 4,5 mm, longueur 5 à 6 mm | 17 | 5 sous la carte, 4 pour la fermeture, 8 pour les supports des Operators |
| Vis M3 × 5 | 2 | SSD (souvent fournies avec le disque) |
| Vis M3 × 6 | 5 | Carte mère |
| Vis M3 × 8 | 8 | Supports des Operators |
| Vis M3 × 16 ou M3 × 20 | 4 | Fermeture, par-dessous. Jamais plus de 23 mm, tête de 6 mm de diamètre au maximum. Pour une vis plus longue, de 25 à 50 mm, imprimez l'entretoise de `Export/Entretoises_vis_P1S.3mf` |
| Velcro adhésif | 1 bande | Tient le hub |

### Consommables

| Article | Quantité | Remarque |
|---|---|---|
| PETG jaune | 411 g, soit 1 bobine de 1 kg | Prototype : Bambu PETG Basic |
| PETG noir | 330 g, soit 1 bobine de 1 kg | Ajoutez une marge pour les coupons ratés et les réimpressions |
| Colle époxy 5 minutes | 1 tube | Panneau décor, bague et capuchon du bouton |
| Double-face fin ou époxy | un peu | Pieds |

### Outils

| Outil | Pour |
|---|---|
| Fer à souder avec une panne conique, réglé entre 230 et 240 °C | Poser les inserts |
| Tournevis cruciforme PH1 à tige de 6 mm de diamètre au maximum, longue d'au moins 45 mm | Les vis de fermeture sont au fond de puits de 6,2 mm, à 38 mm de profondeur |
| Tournevis cruciforme ordinaire | Les autres vis |
| Pied à coulisse | Relever les cotes de votre matériel |
| Foret de 3,5 mm et foret de 4 mm | Seulement pour rouvrir des trous avec les guides de perçage |
| Lime ronde, cutter | Ajuster un trou si un coupon de test est trop juste |

### Pour le premier démarrage

Un écran HDMI, un clavier et une souris USB, et une clé USB pour installer le système de votre choix sur le SSD. Ce dépôt ne traite pas du logiciel.

## Imprimer

### 1. Les coupons de test d'abord

Imprimez le **plateau 5** (1 h 10, 23 g). Il contient 8 petits bouts de coque qui reprennent les découpes critiques. Essayez chacun avec votre vrai matériel :

| Coupon | Ce qu'il faut vérifier |
|---|---|
| Keystone | La prise entre par l'avant et son clip se verrouille derrière la paroi de 2 mm. Une LED de 3 mm entre dans son trou |
| Bouton | Le bouton passe, son écrou se serre, la bague noire entre dans son logement |
| Jack et HDMI | Le jack se fixe dans son trou. La fiche HDMI s'enfonce à fond |
| Insert | L'insert se pose au fer et tient. Une tête de vis M3 entre dans son logement |
| Feuillure, 2 pièces | Les deux bouts s'emboîtent sans forcer et sans jeu : c'est la jonction des deux moitiés de la coque |
| Berceaux GB et SN | Chaque Operator entre sans forcer ni flotter. La fiche USB-C passe dans l'encoche |

Si un coupon ne va pas, corrigez la cote dans `parametres.py` et régénérez les fichiers avant d'imprimer les grosses pièces.

### 2. Les 5 plateaux

Ouvrez `Export/Retrotendo_v2_corrige_P1S.3mf` dans Bambu Studio et cliquez sur **Synchroniser l'AMS** : filament 1 = jaune, filament 2 = noir.

| Plateau | Pièces | Couleurs | Durée | Filament |
|---|---|---|---|---|
| 1 | Dessous | noir | 7 h 31 | 235 g |
| 2 | Dessus, imprimé à l'envers, face visible contre le plateau | jaune et noir | 11 h 12 | 394 g |
| 3 | Supports des Operators, 4 pieds, bague du bouton | noir | 1 h 55 | 59 g |
| 4 | Panneau décor de façade, capuchon du bouton | jaune et noir | 1 h 12 | 29 g |
| 5 | Coupons de test | noir | 1 h 10 | 23 g |
| | **Total** | | **22 h 59** | **740 g** |

Durées données par Bambu Studio pour une P1S avec le projet tel quel.

- Les dessus et dessous font 252 × 205 mm : ils tiennent sur le plateau de 256 × 256 mm, derrière le coin réservé à la purge.
- Sur le plateau 2, le noir n'occupe que les 4 premières couches (les cadres des fentes et le grand éclair, sur 0,8 mm). Le reste est jaune.
- Sans AMS, les plateaux 2 et 4 demandent des changements de filament à la main pendant les premières couches. Les plateaux 1, 3 et 5 sont d'une seule couleur.
- Autre imprimante : les STL de `Export/` sont à leur place dans l'assemblage. Il faut les orienter vous-même : le dessus se pose sur son toit, le panneau décor sur sa face visible.

### Réglages PETG du projet

Le projet part du profil « 0.20mm Standard » de la P1S et du filament **Bambu PETG Basic** (255 °C, plateau 70 °C). Les réglages modifiés :

| Réglage | Valeur | Pourquoi |
|---|---|---|
| Parois | 3 | Les parois de 2,5 mm sont pleines, solides autour des inserts et de la feuillure |
| Remplissage | gyroïde, 15 % | La grille se recroise et la buse accroche les bourrelets de PETG |
| Paroi extérieure | 120 mm/s | Brillance plus régulière sur les faces visibles |
| Ponts épais | oui | Dessus des aérations, des ports et des prises keystone |
| Bordure | aucune | Le PETG accroche fort au plateau PEI texturé, et les grandes pièces n'ont pas la place |
| Rétraction | 1 mm | |
| Éviter de traverser les parois | oui | Le PETG suinte |
| Purges | jaune vers noir 450 mm³, noir vers jaune 750 mm³ | Le noir déteint sur le jaune |
| Couches pleines du bas, pour le dessus | 8, soit 1,6 mm | Le remplissage ne se voit pas à travers la face jaune |
| Supports | aucun | Toutes les pièces sont dessinées pour s'en passer |

Plateau PEI texturé, sans colle. Séchez le filament et calibrez son débit avant les grosses pièces.

## Monter

Le plan complet, avec une image par étape, est dans **[plan_montage.html](plan_montage.html)**. En résumé :

| | Étape | Ce qu'on fait |
|---|---|---|
| ![](plan_images/etape1.png) | **1. Préparer le dessous** | Posez 5 inserts au fer dans les entretoises de la carte. Collez les 4 pieds. Laissez libres les 4 petits trous près des bords : ce sont les puits des vis de fermeture |
| ![](plan_images/etape2.png) | **2. Poser la carte mère** | Montez d'abord le ventirad, la mémoire et la PicoPSU. Engagez les ports dans leurs découpes arrière, posez la carte et vissez-la avec 5 vis M3 × 6 |
| ![](plan_images/etape3.png) | **3. Façade basse et arrière** | Enfoncez les 2 prises keystone par l'avant, clip en bas. Branchez un câble HOTNOW derrière chacune. Fixez la prise jack 12 V. Branchez le câble 4 broches du processeur, et les LED si vous en mettez |
| ![](plan_images/etape4.png) | **4. Préparer le dessus**, retourné sur la table | Posez 12 inserts : 4 de fermeture, 4 autour de chaque berceau. Collez le panneau décor et la bague. Montez le bouton et collez son capuchon |
| ![](plan_images/etape5.png) | **5. Poser les Operators** | Fente des cartouches contre le toit, prise USB-C vers l'arrière. Branchez les câbles USB-C par les encoches des berceaux |
| ![](plan_images/etape6.png) | **6. Supports, SSD et hub** | Vissez le SSD entre les rails du grand support (2 vis M3 × 5), collez le hub au velcro sur le petit. Vissez chaque support sous son berceau (4 vis M3 × 8 chacun). Branchez les câbles USB-C sur le hub |
| ![](plan_images/etape7.png) | **7. Câbler et fermer** | Dessus posé sur la tranche, branchez ce qui relie les deux moitiés, avec 15 cm de mou. Rabattez le dessus, retournez la console et serrez les 4 vis de fermeture au fond des puits |

Les deux moitiés se centrent par une **feuillure** : une lèvre de 1,2 × 3 mm fait le tour du dessous et entre dans le dessus. Quatre vis traversent des colonnes du dessous et se serrent dans des inserts du dessus. Il n'y a pas de colle sur la coque, on peut la rouvrir.

![Coupe d'une colonne de fermeture](plan_images/fermeture_coupe.png)

![Vis de fermeture et tournevis](plan_images/vis_tournevis.png)

## Câbler

| Liaison | Câble |
|---|---|
| Bloc 12 V → prise jack → PicoPSU sur le connecteur 24 broches | Fourni avec la PicoPSU |
| PicoPSU → connecteur 4 broches du processeur | Câble 4+4 de la PicoPSU |
| PicoPSU → SSD | Prise SATA d'alimentation de la PicoPSU |
| SSD → carte mère | Câble SATA de données |
| SN Operator et GB Operator → hub | Leurs câbles USB-C |
| 2 prises keystone → hub | 2 câbles HOTNOW |
| Hub → connecteur `F_USB2` de la carte | Adaptateur 9 broches vers USB-A |
| Bouton → `PWR_SW` | 2 fils |
| LED → `PLED` et `HDLED` | Facultatif |

Le schéma de câblage est à la fin de [plan_montage.html](plan_montage.html). Sur la BTC B250C, ne vous trompez pas de connecteur ni de sens pour l'adaptateur USB :

![Branchement sur F_USB2](plan_images/branchement_F_USB2.png)

## Modifier les cotes

### Le principe

Toute la géométrie dépend de **`parametres.py`**. On n'édite jamais les STL à la main : on change une cote, puis on régénère.

- Les cotes sont en **mm**.
- Le repère : **X** est la largeur (de gauche à droite, vue de face), **Y** la profondeur (la façade est du côté des Y négatifs), **Z** la hauteur. L'origine est au centre de la console, au niveau du sol, sous les pieds.
- Chaque valeur indique son origine en commentaire : `[mesuré]` sur le vrai matériel, `[officiel]` d'après la fiche du fabricant, `[estimé]` à confirmer (la lettre renvoie à `releve_mesures.html`), `[choix]` pour une décision de conception.
- Les positions sur la carte mère sont en coordonnées carte `(u, v)` : `u` part du bord des ports arrière vers l'avant, `v` le long de ce bord. La fonction `carte(u, v)` les convertit en coordonnées console.

### Installer l'environnement

1. Installez Python 3.12 ou plus récent (testé avec Python 3.14.3 sous Windows 11).
2. Installez les bibliothèques :
   ```
   pip install -r requirements.txt
   ```
3. Pour préparer et trancher le projet d'impression, installez **Bambu Studio** (testé avec la version 02.03.01.51). Les scripts le cherchent dans `C:\Program Files\Bambu Studio`. S'il est ailleurs, indiquez son dossier dans la variable d'environnement `BAMBU_STUDIO` :
   ```
   set BAMBU_STUDIO=D:\Logiciels\Bambu Studio
   ```
   Le tranchage automatique n'a été testé que sous Windows.

### Régénérer après une modification

```
python console.py               # pièces STL et assemblage STEP dans Export/ (environ 1 minute)
python tests.py                 # les 153 contrôles : ils doivent tous passer
python export_3mf.py            # projet Bambu Studio Export/Retrotendo_v2_corrige_P1S.3mf
python export_3mf.py --tranche  # idem, puis tranchage, durées et grammes, et contrôle des trous dans le G-code
python composants.py            # volumes du matériel et Export/scene.json
python images.py                # images de la notice dans plan_images/
```

Si un test échoue, il dit lequel et pourquoi, par exemple une collision entre le ventirad et le support du SN. Ne lancez pas l'impression tant que `tests.py` n'affiche pas `153 contrôles réussis sur 153`.

### Les cotes qu'on change le plus souvent

| Je veux… | Dans `parametres.py` |
|---|---|
| Ajuster le serrage des deux moitiés | `JEU_LEVRE` (0,2 mm), `LEVRE_EP`, `LEVRE_H` |
| Ajuster le jeu des Operators dans leurs berceaux | `JEU_OP` (0,5 mm par côté), `JEU_OP_Z` |
| Corriger les inserts | `INSERT_D` (4,0 mm), `INSERT_PROF` |
| Utiliser d'autres Operators ou décaler les fentes | `SN`, `GB`, `FENTE_SN`, `FENTE_GB`, `FENTE_DECAL`, `USBC` |
| Changer de hub | `HUB` (longueur, largeur, hauteur), `HUB_DY` |
| Changer de SSD | `SSD`, `SSD_X0` |
| Changer de carte mère | `CARTE_L`, `CARTE_P`, `TROUS_CARTE`, `PORTS_ARRIERE`, `PORTS_PROF`, et les hauteurs des composants : `VENTIRAD_HAUT`, `PICOPSU`, `RAM`, `CHIPSET`… |
| Déplacer le bouton, le jack ou les prises USB | `POWER`, `POWER_TROU_D`, `JACK`, `KEYSTONE` |
| Supprimer les LED | `LEDS_X = ()` |
| Agrandir la console | `LARGEUR`, `PROFONDEUR`, `Z_HAUT`. Vérifiez ensuite qu'elle tient sur le plateau : `tests.py` le contrôle avec `ZONES_P1S` |
| Changer la hauteur de la ligne jaune et noire | `Z_COUPE` (52 mm) |
| Modifier le décor du toit | `PLATEAU_SN`, `PLATEAU_GB`, `ECLAIR_PTS`, `GRAND_ECLAIR` |
| Changer le décor de façade | Remplacez `silhouette.png` : formes sombres posées sur une bande noire en bas de l'image. Hauteur de la scène : `SILHOUETTE_H` |
| Revenir à une plaque du dessus séparée, à coller | `PLAQUE_FUSIONNEE = False`. Elle se centre avec 4 bouts de filament (`PIONS_PLAQUE`) |
| Changer les couleurs | `PALETTE`, et l'ordre des filaments de l'AMS |

### Relever les cotes de votre matériel

Ouvrez **`releve_mesures.html`** dans un navigateur. Pour chaque cote à mesurer, le formulaire montre un schéma et l'endroit où poser le pied à coulisse. Les cotes marquées ★ peuvent changer la coque.

## Les scripts

| Script | Produit | Remarque |
|---|---|---|
| `parametres.py` | | Les cotes. Importé par tous les autres |
| `console.py` | `Export/*.stl`, `Export/Retrotendo_v2_assemblage.step` | Le modèle, écrit avec build123d. `--sans-panneau` saute le panneau décor, plus long à calculer |
| `composants.py` | `Export/composants/*.stl`, `Export/scene.json` | Le matériel en volumes simples. Les `Fiche_*` sont les espaces à laisser libres pour les fiches des câbles |
| `tests.py` | rapport à l'écran | Collisions, passage des vis et des inserts, découpes, feuillure, taille sur le plateau, STL à jour et étanches |
| `export_3mf.py` | `Export/Retrotendo_v2_corrige_P1S.3mf` | Oriente les pièces, applique les réglages PETG. Avec `--tranche` : tranche avec Bambu Studio, puis lance `verifie_gcode.py` |
| `verifie_gcode.py` | rapport à l'écran | Reconstruit chaque couche du G-code et la compare au modèle. Code de retour 1 si un trou est bouché |
| `images.py` | `plan_images/*.png` | Vues d'ensemble et étapes de montage, rendues sans Blender |
| `schema_fermeture.py`, `schema_vis.py`, `schema_tournevis.py`, `schema_fusion.py` | `plan_images/*.png` | Schémas de la notice. Lancez `schema_fusion.py` après le tranchage |
| `decor_formes.py`, `decor_seul.py` | `Export/Decor_net.stl`, `Export/Decor_net_P1S.3mf` | Le décor de façade redessiné en courbes, adaptées à une buse de 0,4 mm, et imprimé seul en noir |
| `guides_percage.py` | `Export/Guides_percage_P1S.3mf` | Guides pour rouvrir bien droit les trous d'un dessous imprimé avec les fichiers d'avant le 30/11/2026 |
| `entretoises_vis.py` | `Export/Entretoises_vis_P1S.3mf` | Une entretoise par longueur de vis, de 25 à 50 mm |
| `dispositions.py` | `dispositions/*.png` | Les 3 dispositions comparées au départ. La A a été retenue : SN devant, GB derrière, au-dessus de la carte |

Les rendus photoréalistes ne sont pas inclus. `PROMPT_blender.md` décrit comment les faire dans Blender à partir des STL et de `Export/scene.json`.

## Ce qui reste à mesurer

Ces cotes viennent d'une première version ou d'une estimation. Elles ont fonctionné sur le prototype, mais vérifiez-les sur votre matériel avec `releve_mesures.html`.

| Lettre | Cote | Valeur utilisée | Si elle est fausse |
|---|---|---|---|
| B | Hauteur de la PicoPSU | 54 mm au-dessus du circuit | Elle passe sous le SN avec 2,6 mm de marge. Plus haute, il faut monter le dessus |
| C, R | Prise jack 12 V | Trou de 8,2 mm à 40 mm du sol, entre l'USB 2.0 et le HDMI | Un composant haut à cet endroit gênerait le corps du jack |
| D | Hub USB | 85 × 28 × 12 mm | Les rails du support du GB ne seraient plus à la bonne largeur |
| E, F | Connecteurs USB internes et de façade | Positions non relevées | Sans effet sur la coque, utile pour la longueur des câbles |
| I | Sommet du ventirad | 42 mm | 14,6 mm de marge sous le support du SN |
| J, K | Fentes des Operators | Centrées, 140 × 24 mm et 60 × 11 mm | Fente décalée : `FENTE_DECAL` |
| L | Bouton de 16 mm | Trou de 16,2 mm, 30 mm occupés derrière la façade | Peu de risque, la place est libre |
| Q | Composants sous les prises USB de façade | Chipset de 7 mm | 5,5 mm de marge |
| N | Inserts M3 | Trou de 4,0 mm, 7 mm de profondeur | À valider avec le coupon |

## Comment la coque est construite

![La console sans le dessus](plan_images/vue_sans_dessus.png)

- **Deux moitiés coupées sur la ligne jaune et noire**, à 52 mm du sol. Le dessous est noir. Le dessus est jaune, avec ses motifs noirs imprimés dans les 4 premières couches du toit.
- **Le dessous** porte la carte mère sur 5 entretoises de 5 mm, les ports arrière (une découpe par port avec 1 mm de jeu, plus un dégagement pour le surmoulage des fiches), le jack 12 V, les 2 prises keystone et les 3 LED.
- **Le dessus** porte les deux Operators dans des berceaux sous le toit. Chacun y entre par-dessous, puis un support vissé le maintient. Le SSD est sous le support du SN, le hub sous celui du GB.
- **Les fiches USB-C des Operators** sortent vers l'arrière. Chaque berceau a deux encoches, car l'Operator peut se poser dans les deux sens. 40 mm restent libres derrière chaque prise pour la fiche et la courbure du câble.
- **Les aérations** sont des fentes verticales sur les côtés et à l'arrière.

![Le dessus retourné](plan_images/vue_dessus_retourne.png)

Trois dispositions ont été comparées avant de choisir celle-ci (`dispositions/`). Par rapport à la première version, la console est passée de 306 × 214 à 252 × 205 mm, en plaçant les deux Operators l'un derrière l'autre.

## Points d'attention

- **Courant du hub.** Le connecteur USB 2.0 interne donne 500 mA par port. Un hub sans alimentation partage ce courant entre les 2 Operators et les 2 prises de façade. Ça suffit pour les Operators, mais c'est juste avec une manette ou une clé gourmande en plus. Deux solutions : un hub alimenté par la prise Molex de la PicoPSU, ou un adaptateur à 2 ports pour séparer les Operators de la façade.
- **Sens de la prise jack.** Selon le modèle, elle se monte par l'intérieur ou par l'extérieur. Regardez de quel côté se trouve sa collerette avant de la fixer.
- **Vis de fermeture.** 23 mm au maximum : une vis plus longue bute au fond de l'insert sans serrer. Au-delà, utilisez les entretoises.
- **Dessous imprimé avant le 30/11/2026.** Les anciens projets `Retrotendo_v2_P1S.3mf` et `Retrotendo_v2_fusion_P1S.3mf` laissaient Bambu Studio boucher certains trous de vis. Le projet actuel corrige ce défaut, et `verifie_gcode.py` le contrôle. Pour sauver une ancienne pièce, rouvrez ses trous avec `Export/Guides_percage_P1S.3mf`.

![Trous à vérifier sur un ancien dessous](plan_images/vis_fermeture.png)

## Marques

Projet personnel, sans lien avec Nintendo, The Pokémon Company ou Epilogue. SN Operator et GB Operator sont des produits d'Epilogue. Super Nintendo et Game Boy sont des marques de Nintendo. La silhouette du décor de façade évoque un personnage Pokémon : c'est un décor de fan, à remplacer par le vôtre (`silhouette.png`) si vous diffusez ou vendez la console.
