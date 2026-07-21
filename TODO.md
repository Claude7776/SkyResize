# TODO - Correction des tests

## Étapes

- [x] 1. `src/main.py` — Ajouter paramètre `argv: list[str] | None = None` à `main()`
- [x] 2. `src/logger.py` — Rendre `_configure_root_logger` vraiment idempotente (nettoyer handlers)
- [x] 3. `tests/test_main.py` — Corriger les cibles `monkeypatch.setattr` et adapter aux nouvelles signatures
- [x] 4. `tests/test_logger.py` — Ajuster les assertions
- [x] 5. `tests/test_imagemagick.py` — Ajouter `self` aux `fake_detect`
- [x] 6. `tests/test_utils.py` — Ajouter `import pytest`
- [x] 7. `pyproject.toml` — Ajouter `pytest-qt>=4.2.0`
- [x] 8. Exécuter `pytest tests/ -v` pour valider

## Corrections additionnelles découvertes en finalisant le projet

- [x] `_configure_root_logger` ne vérifiait jamais le flag `_CONFIGURED` : chaque
      appel à `get_logger()` effaçait les handlers, y compris ceux injectés par
      pytest (`caplog`), faisant échouer les tests de capture de logs.
- [x] `_should_launch_gui` renvoyait `True` dès que `--gui` était présent, même
      combiné à une vraie sous-commande CLI (ex: `--gui version`) : le filtrage
      prévu dans `main()` était donc du code mort, et `main([])` sans mock
      lançait une vraie fenêtre Qt (event loop bloquant), gelant la suite de
      tests. Corrigé pour détecter les sous-commandes CLI connues.
- [x] Fuite d'état inter-tests : un test appelant `--verbose` laissait le
      logger "skyresize" au niveau DEBUG pour le reste de la session (le
      logger racine est un singleton). Ajout d'une fixture autouse dans
      `tests/conftest.py` qui réinitialise le niveau à INFO après chaque test.

## Validation

- `pytest tests/ -v` : **191 passed**, aucune régression, plus de blocage.
- Fumée manuelle : `python -m src.main version|doctor|resize` fonctionnent
  (ImageMagick, Ghostscript, PIL, PySide6, pypdf tous détectés) ; la fenêtre
  principale de la GUI s'instancie correctement (mode offscreen).
