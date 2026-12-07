"""Ponto de composição: cria as dependências concretas e monta a janela."""
import ctypes
import logging
import sys

import PySide6.QtWidgets as qt
from PySide6.QtGui import QIcon

import presentation.windows.main_window as mw
from application.app_controller import AppController
from application.settings_controller import SettingsController
from infrastructure.filesystem.file_system_service import FileSystemService
from infrastructure.filesystem.path_manager import application_icon_file
from infrastructure.persistence.json_settings_repository import JsonSettingsRepository
from infrastructure.spellcheck.spylls_service import NullSpellChecker, create_spell_checker
from infrastructure.spellcheck.dictionary_manager import DictionaryManager
from presentation.themes.theme_manager import ThemeManager
from presentation.windows.editor_integration import EditorIntegration
from presentation.windows.interface_integration import InterfaceIntegration
from presentation.windows.pdf_integration import PdfIntegration


def build_main_window(app, settingsRepository=None):
    """Monta a janela com todos os módulos integrados."""
    settingsController = SettingsController(settingsRepository or JsonSettingsRepository())
    settings = settingsController.load_settings()
    appController = AppController(settingsController, FileSystemService())

    themeManager = ThemeManager(app)
    themeManager.apply(settings.theme)

    janela = mw.MainWindow()

    # Integra o editor de texto; o corretor é carregado em segundo plano pela InterfaceIntegration.
    janela.editor_integration = EditorIntegration(janela, NullSpellChecker("Carregando dicionário..."))

    # Integra o módulo de visualização de PDFs.
    janela.pdf_integration = PdfIntegration(janela)

    # Integra explorador, barras, temas e configurações.
    janela.interface_integration = InterfaceIntegration(
        janela,
        appController,
        settingsController,
        themeManager,
        janela.editor_integration,
        janela.pdf_integration,
        spellCheckerFactory=create_spell_checker,
        availableLanguages=DictionaryManager().available_languages(),
    )
    return janela


def use_own_taskbar_icon() -> None:
    """No Windows, sem um ID próprio a barra de tarefas mostra o ícone do python.exe."""
    if sys.platform.startswith("win"):
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("IFNMG.EditorAcademico")
        except (AttributeError, OSError):
            pass


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    use_own_taskbar_icon()
    app = qt.QApplication(sys.argv)
    app.setApplicationName(mw.applicationTitle)
    app.setWindowIcon(QIcon(str(application_icon_file())))

    janela = build_main_window(app)
    janela.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
