"""Carrega o dicionário em segundo plano para a janela abrir sem esperar (o pt_BR leva alguns segundos)."""
from __future__ import annotations

import logging
import threading
from typing import Callable

from PySide6.QtCore import QObject, Signal

from domain.interfaces.spell_checker import SpellChecker

logger = logging.getLogger(__name__)


class SpellCheckerLoader(QObject):
    # Emitido na thread da interface (conexão enfileirada do Qt): (idioma, corretor).
    loaded = Signal(str, object)

    def __init__(self, spellCheckerFactory: Callable[[str], SpellChecker], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.spellCheckerFactory = spellCheckerFactory

    def load(self, language: str) -> None:
        threading.Thread(target=self.run, args=(language,), daemon=True).start()

    def run(self, language: str) -> None:
        spellChecker = self.spellCheckerFactory(language)
        try:
            self.loaded.emit(language, spellChecker)
        except RuntimeError:
            # A janela foi fechada antes de o dicionário terminar de carregar.
            logger.debug("Corretor de %s descartado: carregador já destruído.", language)
