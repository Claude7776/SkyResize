# Référence CLI — SkyResize

Documentation complète des 7 commandes du CLI `skyresize`.

Toutes les commandes acceptent également les options globales suivantes,
placées **avant** le nom de la commande :

| Option | Description |
|---|---|
| `-v`, `--verbose` | Active les logs détaillés (niveau DEBUG), écrits en console et dans `logs/skyresize.log`. |
| `--gui` | Ignore la commande et lance l'interface graphique à la place. |

```bash
skyresize --verbose resize --input cover.png --output out.png --trim 6x9
```

---

## `skyresize resize`

Redimensionne une image (PNG/JPG) ou un PDF aux dimensions exactes
demandées par Amazon KDP.

### Options

| Option | Requis | Défaut | Description |
|---|---|---|---|
| `--input`, `-i` | ✅ | — | Fichier source (PNG, JPG ou PDF). |
| `--output`, `-o` | ✅ | — | Fichier de destination. |
| `--trim`, `-t` | ❌ | `6x9` | Format de trim KDP (voir `skyresize calculate --help` pour la liste). |
| `--mode` | ❌ | `interior` | `interior` (page intérieure) ou `cover` (couverture complète avec dos). |
| `--pages` | ❌ | `24` | Nombre de pages du livre (requis pour `--mode cover`, sert au calcul du dos). |
| `--paper` | ❌ | `white` | Type de papier : `white`, `cream`, `color_standard`, `color_premium` (requis pour `--mode cover`). |
| `--bleed` | ❌ | désactivé | Applique le fond perdu (0.125 in) — pertinent pour `--mode interior` uniquement. |
| `--dpi` | ❌ | `300` | Résolution cible en points par pouce. |

### Exemples

```bash
# Redimensionner une page intérieure au format 6x9, sans fond perdu
skyresize resize --input page.png --output page_kdp.png --trim 6x9

# Redimensionner avec fond perdu (illustration pleine page)
skyresize resize --input illustration.png --output illustration_kdp.png --trim 8.5x11 --bleed

# Redimensionner une couverture complète (calcule automatiquement le dos)
skyresize resize --input cover.png --output cover_kdp.png \
    --mode cover --trim 6x9 --pages 300 --paper white

# Redimensionner un PDF intérieur complet
skyresize resize --input manuscript.pdf --output manuscript_kdp.pdf --trim 6x9
```

### Codes de sortie
- `0` : redimensionnement réussi.
- `1` : fichier source invalide, ou échec ImageMagick.

---

## `skyresize info`

Affiche les informations techniques d'un fichier image ou PDF (dimensions,
résolution, format, taille).

### Options

| Option | Requis | Description |
|---|---|---|
| `--input`, `-i` | ✅ | Fichier à inspecter. |

### Exemple

```bash
skyresize info --input cover.png
```

```
Fichier       : cover.png
Format        : PNG
Dimensions    : 1800 x 2700 px
Résolution    : 300 x 300 DPI
Taille        : 842.15 Ko
```

Si la résolution est inférieure à 150 DPI, un avertissement `⚠️` est affiché.

---

## `skyresize calculate`

Calcule les dimensions KDP complètes pour un format de trim, un nombre de
pages et un type de papier donnés — sans traiter aucun fichier. Utile pour
préparer un gabarit avant la création graphique.

### Options

| Option | Requis | Défaut | Description |
|---|---|---|---|
| `--trim`, `-t` | ❌ | `6x9` | Format de trim KDP. |
| `--pages` | ❌ | `24` | Nombre de pages du livre. |
| `--paper` | ❌ | `white` | Type de papier. |
| `--dpi` | ❌ | `300` | Résolution utilisée pour les calculs en pixels. |

### Formats de trim disponibles (`--trim`)

`5x8`, `5.06x7.81`, `5.25x8`, `5.5x8.5`, `6x9`, `6.14x9.21`, `6.69x9.61`,
`7x10`, `7.44x9.69`, `7.5x9.25`, `8x10`, `8.25x6`, `8.25x8.25`, `8.5x8.5`,
`8.5x11`, `8.27x11.69` (A4).

### Exemple

```bash
skyresize calculate --trim 6x9 --pages 300 --paper white
```

```
Format de trim         : 6" x 9" (15.24 x 22.86 cm)
Nombre de pages        : 300
Type de papier         : white

--- Intérieur ---
Dimensions (px)        : 1800 x 2700

--- Dos (spine) ---
Épaisseur (pouces)     : 0.6756 in
Épaisseur (mm)         : 17.16 mm
Épaisseur (px)         : 203 px

--- Couverture complète ---
Dimensions (pouces)    : 12.926 x 9.250 in
Dimensions (px)        : 3878 x 2775
Fond perdu             : 0.125 in
```

---

## `skyresize validate`

Vérifie qu'un fichier respecte les contraintes techniques d'Amazon KDP
(intégrité, format, résolution minimale) sans le modifier.

### Options

| Option | Requis | Description |
|---|---|---|
| `--input`, `-i` | ✅ | Fichier à valider. |

### Exemple

```bash
skyresize validate --input manuscript.pdf
```

En cas de succès :
```
✅ Fichier valide : manuscript.pdf
```

En cas d'échec :
```
❌ Fichier invalide : manuscript.pdf
   - Le fichier PDF semble corrompu ou illisible : ...
```

### Codes de sortie
- `0` : fichier valide (des avertissements `⚠️` peuvent tout de même être affichés).
- `1` : fichier invalide.

---

## `skyresize export`

Copie un ou plusieurs fichiers vers le répertoire `exports/` (ou un
répertoire personnalisé), en gérant automatiquement les collisions de noms.

### Options

| Option | Requis | Défaut | Description |
|---|---|---|---|
| `--input`, `-i` | ✅ | — | Un ou plusieurs fichiers à exporter (séparés par des espaces). |
| `--destination`, `-d` | ❌ | `exports/` | Répertoire de destination. |
| `--overwrite` | ❌ | désactivé | Écrase les fichiers existants de même nom au lieu de générer un nom unique. |

### Exemples

```bash
# Export simple vers exports/
skyresize export --input cover_kdp.png

# Export de plusieurs fichiers vers un répertoire personnalisé
skyresize export --input cover_kdp.png interior_kdp.pdf --destination ./livraison

# Écraser un export existant
skyresize export --input cover_kdp.png --overwrite
```

### Codes de sortie
- `0` : tous les fichiers ont été exportés avec succès.
- `1` : au moins un fichier n'a pas pu être exporté (voir le résumé affiché).

---

## `skyresize version`

Affiche la version installée de SkyResize.

```bash
skyresize version
# SkyResize version 1.0.0
```

---

## `skyresize doctor`

Diagnostique l'environnement d'exécution : version de Python, présence et
version d'ImageMagick, présence de Ghostscript (requis pour les PDF), et
disponibilité des dépendances Python critiques (Pillow, PySide6, pypdf).

```bash
skyresize doctor
```

```
🩺 Diagnostic SkyResize

Python              : 3.13.0
ImageMagick         : ✅ Version: ImageMagick 7.1.1
Ghostscript (PDF)   : ✅ détecté
PIL                 : ✅ installé
PySide6             : ✅ installé
pypdf               : ✅ installé

SkyResize 1.0.0 - Diagnostic terminé.
```

Utile en premier réflexe en cas de comportement inattendu, ou après une
nouvelle installation, avant d'ouvrir un ticket de bug.

---

## Récapitulatif des codes de sortie

| Code | Signification |
|---|---|
| `0` | Succès. |
| `1` | Échec métier (fichier invalide, conversion échouée, export partiel...). |
| `2` | Erreur d'utilisation du CLI (argument manquant/invalide — géré par `argparse`). |
