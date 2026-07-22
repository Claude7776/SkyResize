"""
i18n.py — Traductions FR/EN de l'interface SkyResize-Windows.

Système volontairement simple (dictionnaire + `.format()`), suffisant pour
une application de bureau à interface unique : la langue est choisie dans
Paramètres, sauvegardée, puis appliquée au redémarrage suivant (voir
`set_language()` appelé une fois dans `launch_gui()` avant la construction
de la fenêtre).

Utilisation :
    from src.i18n import tr

    label = QLabel(tr("sidebar.accueil"))
    text = tr("log.file_selected", name=file_path.name)
"""

from __future__ import annotations

DEFAULT_LANGUAGE = "fr"

AVAILABLE_LANGUAGES: dict[str, str] = {
    "fr": "Français",
    "en": "English",
}

_TRANSLATIONS: dict[str, dict[str, str]] = {
    "fr": {
        # -- Fenêtre --
        "window.title": "SkyResize v2",

        # -- Sidebar --
        "sidebar.accueil": "Accueil",
        "sidebar.convertisseur": "Convertisseur",
        "sidebar.historique": "Historique",
        "sidebar.parametres": "Paramètres",
        "sidebar.apropos": "À propos",

        # -- Zone de dépôt --
        "dropzone.instructions": "Glissez-déposez une image ou un PDF ici\nou cliquez pour parcourir",
        "dropzone.unsupported_format.title": "Format non supporté",
        "dropzone.unsupported_format.text": "Le format '{suffix}' n'est pas supporté.\nFormats acceptés : {formats}",
        "dialog.select_file.title": "Sélectionner un fichier",

        # -- Diaporama d'accueil --
        "onboarding.slide1.title": "Bienvenue sur SkyResize",
        "onboarding.slide1.desc": "Redimensionnez vos images et PDF aux formats d'impression en quelques clics, directement sur Windows.",
        "onboarding.slide2.title": "Importez votre fichier",
        "onboarding.slide2.desc": "Glissez-déposez une image ou un PDF dans le Convertisseur, ou cliquez sur la zone pour parcourir vos dossiers.",
        "onboarding.slide3.title": "Ajustez les dimensions",
        "onboarding.slide3.desc": "Choisissez précisément la largeur, la hauteur et la résolution (DPI), ou conservez les proportions d'origine.",
        "onboarding.slide4.title": "Convertissez en un clic",
        "onboarding.slide4.desc": "PNG, JPG ou PDF — suivez la progression en direct et consultez l'historique de vos conversions dans le journal.",
        "onboarding.slide5.title": "Prêt à l'emploi",
        "onboarding.slide5.desc": "Récupérez un fichier conforme, prêt pour l'impression ou la publication.",

        # -- Panneau Aperçu --
        "preview.title": "Aperçu",
        "preview.no_file": "Aucun fichier sélectionné",
        "preview.cannot_load": "Impossible de charger l'aperçu",
        "preview.pdf_selected": "Fichier PDF sélectionné\n(aperçu non disponible)",
        "preview.info": "Nom : {name}\nDimensions : {dimensions}\nRésolution : {resolution}\nTaille : {size}",

        # -- Panneau Paramètres de conversion --
        "params.title": "Paramètres de conversion",
        "params.width": "Largeur (px) :",
        "params.height": "Hauteur (px) :",
        "params.dpi": "DPI :",
        "params.keep_ratio": "Maintenir les proportions",
        "params.convert_button": "Convertir",

        # -- Mode KDP --
        "params.mode.label": "Mode :",
        "params.mode.generic": "Générique",
        "params.mode.kdp_interior": "Page intérieure KDP",
        "params.mode.kdp_cover": "Couverture KDP",
        "params.trim_size.label": "Format de trim :",
        "params.bleed.label": "Fond perdu (bleed)",
        "params.page_count.label": "Nombre de pages :",
        "params.paper_type.label": "Type de papier :",
        "params.paper_type.white": "Blanc",
        "params.paper_type.cream": "Crème",
        "params.paper_type.color_standard": "Couleur standard",
        "params.paper_type.color_premium": "Couleur premium",
        "params.kdp_dimensions.interior": "Dimensions : {width_px} x {height_px} px ({width_in:.2f}\" x {height_in:.2f}\")",
        "params.kdp_dimensions.cover": "Dimensions : {width_px} x {height_px} px ({width_in:.2f}\" x {height_in:.2f}\") — Dos : {spine_in:.3f}\" ({spine_px} px)",
        "params.kdp_error": "Paramètres KDP invalides : {message}",

        # -- Journal --
        "log.title": "Journal",
        "log.placeholder": "Les messages de statut apparaîtront ici...",
        "log.tag_ok": "[OK]",
        "log.tag_error": "[ERREUR]",
        "log.tag_warning": "[ATTENTION]",
        "log.file_selected": "Fichier sélectionné : {name}",
        "log.analyzing": "Analyse du fichier source...",
        "log.resizing": "Redimensionnement en cours...",
        "log.conversion_done": "Conversion terminée !",
        "log.conversion_start": "Début de la conversion vers {name}",
        "log.checking_updates": "Vérification des mises à jour...",
        "log.update_available": "Mise à jour disponible : {version}",
        "log.update_redirect": "Redirection vers le téléchargement de la version {version}",
        "log.update_skipped": "Version {version} ignorée",
        "log.imagemagick_detected": "ImageMagick détecté sur le système",
        "log.imagemagick_missing": "ImageMagick introuvable — certaines fonctionnalités seront limitées",
        "log.imagemagick_redirect": "Redirection vers la page de téléchargement ImageMagick...",

        # -- Statuts / erreurs --
        "status.conversion_in_progress": "Conversion en cours...",
        "status.error": "Erreur : {message}",
        "worker.error": "Erreur : {message}",
        "worker.success_details": "{name}\nDimensions : {width} x {height} px @ {dpi} DPI\nTaille : {size}",

        # -- Pages sans contenu dédié --
        "history.placeholder": "Historique des conversions\n(Fonctionnalité à venir)",

        # -- Dialogues --
        "dialog.no_file.title": "Aucun fichier",
        "dialog.no_file.text": "Veuillez sélectionner un fichier.",
        "dialog.imagemagick_required_convert.title": "ImageMagick requis",
        "dialog.imagemagick_required_convert.text": "ImageMagick est nécessaire pour effectuer la conversion.\nVeuillez l'installer puis redémarrer l'application.",
        "dialog.save_as.title": "Enregistrer sous",
        "dialog.error.title": "Erreur",
        "dialog.update_available.title": "Mise à jour disponible",
        "dialog.update_available.text": (
            "Une nouvelle version de SkyResize est disponible !\n\n"
            "Version actuelle : {current_version}\n"
            "Nouvelle version : {new_version}\n"
            "Date de sortie : {release_date}{changelog}\n\n"
            "Souhaitez-vous la télécharger ?"
        ),
        "dialog.update_available.changelog_header": "\n\nNouveautés :\n",
        "dialog.update_available.download_button": "Télécharger",
        "dialog.update_available.skip_button": "Ignorer cette version",
        "dialog.update_available.later_button": "Plus tard",
        "dialog.imagemagick_missing.title": "ImageMagick requis",
        "dialog.imagemagick_missing.text": (
            "ImageMagick est introuvable sur ce système.\n\n"
            "SkyResize a besoin d'ImageMagick pour effectuer les "
            "conversions d'images et de PDF.\n\n"
            "Souhaitez-vous télécharger ImageMagick maintenant ?"
        ),

        # -- À propos --
        "about.description": "Application de redimensionnement d'images et PDF,\noptimisée pour Windows.",
        "about.tech": "Technologies : PySide6 · ImageMagick · Python",
        "about.signature": "© 2026 SkyBlue-Corporation — Licence MIT",

        # -- Paramètres (langue / thème) --
        "settings.language.label": "Langue",
        "settings.theme.label": "Thème",
        "settings.theme.dark": "Sombre",
        "settings.theme.light": "Clair",
        "settings.save_button": "Enregistrer",
        "settings.saved_notice": "Préférences enregistrées — redémarrez SkyResize pour les appliquer.",
    },
    "en": {
        # -- Window --
        "window.title": "SkyResize v2",

        # -- Sidebar --
        "sidebar.accueil": "Home",
        "sidebar.convertisseur": "Converter",
        "sidebar.historique": "History",
        "sidebar.parametres": "Settings",
        "sidebar.apropos": "About",

        # -- Drop zone --
        "dropzone.instructions": "Drag and drop an image or PDF here\nor click to browse",
        "dropzone.unsupported_format.title": "Unsupported format",
        "dropzone.unsupported_format.text": "The format '{suffix}' is not supported.\nAccepted formats: {formats}",
        "dialog.select_file.title": "Select a file",

        # -- Onboarding slideshow --
        "onboarding.slide1.title": "Welcome to SkyResize",
        "onboarding.slide1.desc": "Resize your images and PDFs to print-ready formats in a few clicks, right on Windows.",
        "onboarding.slide2.title": "Import your file",
        "onboarding.slide2.desc": "Drag and drop an image or PDF into the Converter, or click the zone to browse your folders.",
        "onboarding.slide3.title": "Adjust the dimensions",
        "onboarding.slide3.desc": "Set the exact width, height and resolution (DPI), or keep the original aspect ratio.",
        "onboarding.slide4.title": "Convert in one click",
        "onboarding.slide4.desc": "PNG, JPG or PDF — follow live progress and check your conversion history in the log.",
        "onboarding.slide5.title": "Ready to use",
        "onboarding.slide5.desc": "Get a compliant file, ready for print or publishing.",

        # -- Preview panel --
        "preview.title": "Preview",
        "preview.no_file": "No file selected",
        "preview.cannot_load": "Unable to load preview",
        "preview.pdf_selected": "PDF file selected\n(preview unavailable)",
        "preview.info": "Name: {name}\nDimensions: {dimensions}\nResolution: {resolution}\nSize: {size}",

        # -- Conversion settings panel --
        "params.title": "Conversion settings",
        "params.width": "Width (px):",
        "params.height": "Height (px):",
        "params.dpi": "DPI:",
        "params.keep_ratio": "Keep aspect ratio",
        "params.convert_button": "Convert",

        # -- KDP mode --
        "params.mode.label": "Mode:",
        "params.mode.generic": "Generic",
        "params.mode.kdp_interior": "KDP interior page",
        "params.mode.kdp_cover": "KDP cover",
        "params.trim_size.label": "Trim size:",
        "params.bleed.label": "Bleed",
        "params.page_count.label": "Page count:",
        "params.paper_type.label": "Paper type:",
        "params.paper_type.white": "White",
        "params.paper_type.cream": "Cream",
        "params.paper_type.color_standard": "Standard color",
        "params.paper_type.color_premium": "Premium color",
        "params.kdp_dimensions.interior": "Dimensions: {width_px} x {height_px} px ({width_in:.2f}\" x {height_in:.2f}\")",
        "params.kdp_dimensions.cover": "Dimensions: {width_px} x {height_px} px ({width_in:.2f}\" x {height_in:.2f}\") — Spine: {spine_in:.3f}\" ({spine_px} px)",
        "params.kdp_error": "Invalid KDP settings: {message}",

        # -- Log --
        "log.title": "Log",
        "log.placeholder": "Status messages will appear here...",
        "log.tag_ok": "[OK]",
        "log.tag_error": "[ERROR]",
        "log.tag_warning": "[WARNING]",
        "log.file_selected": "File selected: {name}",
        "log.analyzing": "Analyzing source file...",
        "log.resizing": "Resizing in progress...",
        "log.conversion_done": "Conversion complete!",
        "log.conversion_start": "Starting conversion to {name}",
        "log.checking_updates": "Checking for updates...",
        "log.update_available": "Update available: {version}",
        "log.update_redirect": "Redirecting to the download for version {version}",
        "log.update_skipped": "Version {version} skipped",
        "log.imagemagick_detected": "ImageMagick detected on the system",
        "log.imagemagick_missing": "ImageMagick not found — some features will be limited",
        "log.imagemagick_redirect": "Redirecting to the ImageMagick download page...",

        # -- Status / errors --
        "status.conversion_in_progress": "Conversion in progress...",
        "status.error": "Error: {message}",
        "worker.error": "Error: {message}",
        "worker.success_details": "{name}\nDimensions: {width} x {height} px @ {dpi} DPI\nSize: {size}",

        # -- Pages without dedicated content yet --
        "history.placeholder": "Conversion history\n(Coming soon)",

        # -- Dialogs --
        "dialog.no_file.title": "No file",
        "dialog.no_file.text": "Please select a file.",
        "dialog.imagemagick_required_convert.title": "ImageMagick required",
        "dialog.imagemagick_required_convert.text": "ImageMagick is required to perform the conversion.\nPlease install it, then restart the application.",
        "dialog.save_as.title": "Save as",
        "dialog.error.title": "Error",
        "dialog.update_available.title": "Update available",
        "dialog.update_available.text": (
            "A new version of SkyResize is available!\n\n"
            "Current version: {current_version}\n"
            "New version: {new_version}\n"
            "Release date: {release_date}{changelog}\n\n"
            "Would you like to download it?"
        ),
        "dialog.update_available.changelog_header": "\n\nWhat's new:\n",
        "dialog.update_available.download_button": "Download",
        "dialog.update_available.skip_button": "Skip this version",
        "dialog.update_available.later_button": "Later",
        "dialog.imagemagick_missing.title": "ImageMagick required",
        "dialog.imagemagick_missing.text": (
            "ImageMagick was not found on this system.\n\n"
            "SkyResize needs ImageMagick to convert images and PDFs.\n\n"
            "Would you like to download ImageMagick now?"
        ),

        # -- About --
        "about.description": "Image and PDF resizing application,\noptimized for Windows.",
        "about.tech": "Technologies: PySide6 · ImageMagick · Python",
        "about.signature": "© 2026 SkyBlue-Corporation — MIT License",

        # -- Settings (language / theme) --
        "settings.language.label": "Language",
        "settings.theme.label": "Theme",
        "settings.theme.dark": "Dark",
        "settings.theme.light": "Light",
        "settings.save_button": "Save",
        "settings.saved_notice": "Preferences saved — restart SkyResize to apply them.",
    },
}

_current_language: str = DEFAULT_LANGUAGE


def set_language(language: str) -> None:
    """
    Définit la langue active pour les prochains appels à `tr()`.

    Args:
        language: Code de langue ("fr" ou "en"). Ignoré silencieusement
            (conserve la langue précédente) si inconnu.
    """
    global _current_language
    if language in _TRANSLATIONS:
        _current_language = language


def get_language() -> str:
    """Retourne le code de la langue actuellement active."""
    return _current_language


def tr(key: str, **kwargs: object) -> str:
    """
    Traduit `key` dans la langue active.

    Args:
        key: Clé de traduction (ex: "sidebar.accueil").
        **kwargs: Valeurs à interpoler dans le gabarit (`str.format`).

    Returns:
        str: texte traduit, ou `key` elle-même si introuvable (pour repérer
            facilement une clé manquante plutôt que planter l'interface).
    """
    table = _TRANSLATIONS.get(_current_language, _TRANSLATIONS[DEFAULT_LANGUAGE])
    template = table.get(key) or _TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template
