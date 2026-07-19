# 📘 SkyResize

**SkyResize** est un logiciel open source multiplateforme (Linux / Windows) permettant de
redimensionner automatiquement des images (PNG, JPG) et des fichiers PDF aux dimensions
exactes exigées par **Amazon KDP** (Kindle Direct Publishing), pour la publication de
livres, couvertures, et intérieurs de livres.

---

## ✨ Fonctionnalités

- 🖼️ Redimensionnement d'images **PNG** et **JPG**
- 📄 Redimensionnement de fichiers **PDF**
- 🔄 Conversion **PDF → PNG** et **PNG → PDF**
- 📐 Calcul automatique des dimensions KDP (couverture, intérieur, dos)
- 📏 Calcul automatique de l'épaisseur du dos en fonction du nombre de pages
- 🔁 Conversion **pouces ↔ millimètres ↔ pixels**
- ✅ Validation des fichiers avant traitement
- 🪵 Journalisation complète (logs)
- 🖥️ Interface graphique moderne (thème sombre) avec **PySide6**
- ⌨️ Interface en ligne de commande (CLI) complète
- 🧩 Utilisation directe d'**ImageMagick** via `subprocess`

---

## 🏗️ Architecture du projet

```
SkyResize/
│
├── src/
│   ├── main.py            # Point d'entrée (CLI + GUI)
│   ├── cli.py              # Interface en ligne de commande (argparse)
│   ├── gui.py               # Interface graphique (PySide6)
│   ├── calculator.py       # Calculs de dimensions KDP, dos, conversions
│   ├── converter.py        # Conversion PDF <-> Image
│   ├── imagemagick.py      # Wrapper subprocess autour d'ImageMagick
│   ├── exporter.py         # Export des fichiers générés
│   ├── constants.py        # Constantes (formats KDP, papiers, DPI...)
│   ├── validators.py       # Validation des fichiers et paramètres
│   ├── logger.py           # Configuration du système de logs
│   ├── utils.py            # Fonctions utilitaires génériques
│   └── version.py          # Version de l'application
│
├── assets/                 # Icônes, polices, images de l'application
├── tests/                  # Tests unitaires (pytest)
├── docs/                   # Documentation technique
├── exports/                # Répertoire de sortie par défaut
└── installer/              # Ressources de packaging (PyInstaller, icônes .ico, etc.)
```

---

## ⚙️ Prérequis

- **Python 3.13** (ou version compatible ≥ 3.10)
- **ImageMagick** installé sur le système
- **Linux** (Ubuntu/Debian/Fedora/Arch) ou **Windows 10/11**

### Installation d'ImageMagick

| Système | Commande |
|---|---|
| Debian/Ubuntu | `sudo apt-get install imagemagick` |
| Fedora | `sudo dnf install ImageMagick` |
| Arch Linux | `sudo pacman -S imagemagick` |
| macOS (brew) | `brew install imagemagick` |
| Windows | [imagemagick.org/script/download.php#windows](https://imagemagick.org/script/download.php#windows) |

---

## 🚀 Installation

```bash
git clone https://github.com/votre-organisation/SkyResize.git
cd SkyResize
chmod +x install.sh run.sh build.sh
./install.sh
```

Le script `install.sh` va :
1. Créer un environnement virtuel Python (`.venv`)
2. Installer toutes les dépendances Python
3. Vérifier la présence d'ImageMagick et afficher sa version
4. Afficher un message de succès

---

## ▶️ Lancer l'application

### Interface graphique
```bash
./run.sh
```

### Interface en ligne de commande (CLI)
```bash
./run.sh resize --input cover.png --format kdp-6x9 --output exports/cover_resized.png
```

---

## 🖱️ Commandes CLI disponibles

| Commande | Description |
|---|---|
| `skyresize resize` | Redimensionne une image ou un PDF aux dimensions KDP |
| `skyresize info` | Affiche les informations d'un fichier (dimensions, DPI, format) |
| `skyresize calculate` | Calcule les dimensions KDP (couverture, dos, marges) |
| `skyresize validate` | Valide qu'un fichier respecte les contraintes KDP |
| `skyresize export` | Exporte un fichier traité vers le dossier `exports/` |
| `skyresize version` | Affiche la version de SkyResize |
| `skyresize doctor` | Diagnostique l'environnement (Python, ImageMagick, dépendances) |

Exemple :
```bash
skyresize calculate --pages 250 --paper white --trim 6x9
skyresize validate --input mon_livre.pdf
skyresize doctor
```

📖 Documentation complète de chaque commande (options, exemples, codes de sortie) : [`docs/CLI.md`](docs/CLI.md)
📐 Architecture technique du projet : [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

---

## 🧪 Tests

```bash
source .venv/bin/activate
pytest tests/ -v --cov=src
```

---

## 📦 Compilation (build)

Génère les exécutables autonomes Linux et Windows via PyInstaller :

```bash
./build.sh --all
```

Les binaires sont générés dans :
- `dist/linux/SkyResize`
- `dist/windows/SkyResize.exe`

---

## 🧰 Stack technique

- **Python 3.13**
- **PySide6** — Interface graphique
- **Pillow** — Traitement d'images
- **ImageMagick** — Moteur de conversion/redimensionnement (via `subprocess`)
- **argparse** — CLI
- **pathlib** — Gestion des chemins
- **logging** — Journalisation
- **pytest** — Tests unitaires
- **PyInstaller** — Packaging exécutable

---

## 🤝 Contribuer

Les contributions sont les bienvenues ! Merci de :
1. Forker le dépôt
2. Créer une branche (`git checkout -b feature/ma-fonctionnalite`)
3. Respecter la PEP8 et le typage Python
4. Ajouter des tests unitaires pour toute nouvelle fonctionnalité
5. Ouvrir une Pull Request

---

## 📄 Licence

Ce projet est distribué sous licence **MIT**. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

## 👤 Auteur

Projet **SkyResize** — Outil open source pour la préparation de fichiers Amazon KDP.
