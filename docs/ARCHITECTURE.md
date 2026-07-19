# Architecture technique de SkyResize

## Vue d'ensemble

SkyResize suit une architecture en couches, respectant les principes SOLID,
où chaque module a une responsabilité unique et clairement délimitée.

```
┌─────────────────────────────────────────────────────────┐
│                    Points d'entrée                       │
│              main.py  →  cli.py  /  gui.py                │
└───────────────────────────┬───────────────────────────────┘
                             │
┌───────────────────────────▼───────────────────────────────┐
│                  Couche services métier                    │
│        converter.py         exporter.py                    │
└───────────────┬─────────────────────────┬──────────────────┘
                 │                         │
┌────────────────▼──────────┐   ┌──────────▼───────────────┐
│   calculator.py             │   │   imagemagick.py          │
│   (calculs KDP)             │   │   (wrapper subprocess)    │
└────────────────┬──────────┘   └──────────┬───────────────┘
                 │                         │
┌────────────────▼─────────────────────────▼──────────────────┐
│              Couche transverse (utilisée partout)            │
│   constants.py   validators.py   logger.py   utils.py        │
│   version.py                                                 │
└────────────────────────────────────────────────────────────┘
```

## Responsabilités de chaque module

| Module | Responsabilité |
|---|---|
| `constants.py` | Valeurs fixes : formats KDP, DPI, marges, thème GUI. Aucune logique. |
| `version.py` | Source unique de vérité pour la version (SemVer). |
| `logger.py` | Configuration centralisée du logging (console + fichier tournant). |
| `utils.py` | Fonctions utilitaires génériques sans dépendance métier. |
| `validators.py` | Validation des fichiers et paramètres métier KDP. Ne modifie rien. |
| `calculator.py` | Calculs purs : conversions d'unités, dos, dimensions KDP. |
| `imagemagick.py` | Seul point d'accès à ImageMagick via `subprocess`. |
| `converter.py` | Orchestre `calculator` + `imagemagick` pour les conversions haut niveau. |
| `exporter.py` | Gestion de l'export des fichiers générés vers `exports/`. |
| `cli.py` | Interface en ligne de commande (argparse), délègue aux services. |
| `gui.py` | Interface graphique PySide6, délègue aux services (via un QThread). |
| `main.py` | Point d'entrée unique : route vers CLI ou GUI. |

## Principes SOLID appliqués

- **S**ingle Responsibility : chaque module/fonction a un seul rôle
  (ex: `validators.py` valide, il ne transforme jamais un fichier).
- **O**pen/Closed : de nouveaux formats de trim ou types de papier peuvent
  être ajoutés dans `constants.py` sans modifier `calculator.py`.
- **L**iskov Substitution : `ImageMagickWrapper` peut être substitué par un
  mock dans les tests sans changer le comportement attendu de `converter.py`.
- **I**nterface Segregation : les dataclasses de résultat (`ValidationResult`,
  `ConversionResult`...) exposent uniquement les données pertinentes à leur
  contexte.
- **D**ependency Inversion : `FileConverter` reçoit ses dépendances
  (`ImageMagickWrapper`, `KDPCalculator`) par injection dans son constructeur,
  facilitant les tests unitaires.

## Flux d'une opération de redimensionnement (CLI)

1. `cli.py` parse les arguments et appelle `FileConverter.resize_interior_to_kdp()`.
2. `converter.py` valide le fichier source via `validators.py`.
3. `converter.py` calcule les dimensions cibles via `calculator.py`.
4. `converter.py` délègue le traitement bas niveau à `imagemagick.py`.
5. `imagemagick.py` exécute la commande `convert`/`magick` via `subprocess`.
6. Le résultat (`ConversionResult`) remonte jusqu'au CLI, qui l'affiche.

## Gestion des erreurs

Chaque couche définit sa propre exception :

- `ValidationError` (validators.py)
- `CalculationError` (calculator.py)
- `ImageMagickExecutionError` / `ImageMagickNotFoundError` (imagemagick.py)
- `ConversionError` (converter.py)
- `ExportError` (exporter.py)

Les erreurs de bas niveau sont systématiquement enveloppées (`raise ... from
exc`) par la couche supérieure, afin que le CLI/GUI n'ait jamais à connaître
les détails d'implémentation (ex: qu'une erreur vient d'ImageMagick).
