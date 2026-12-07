"""Caminhos usados pela aplicação, inclusive dentro do executável do PyInstaller."""
from __future__ import annotations

import os
import sys
from pathlib import Path

applicationDirName = "EditorAcademico"


def user_config_dir() -> Path:
    """Pasta de configuração do usuário (nunca a pasta de instalação)."""
    if sys.platform.startswith("win"):
        baseDir = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        baseDir = Path.home() / "Library" / "Application Support"
    else:
        baseDir = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return baseDir / applicationDirName


def settings_file() -> Path:
    return user_config_dir() / "settings.json"
