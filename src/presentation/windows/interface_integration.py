"""Liga explorador, barra de atividades, barra de status, temas e configurações à janela."""
from __future__ import annotations

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMessageBox

from presentation.dialogs.settings_dialog import SettingsDialog
from presentation.spellcheck.spell_checker_loader import SpellCheckerLoader
from presentation.themes.icons import themed_icon
from presentation.widgets.file_explorer_widget import FileExplorerWidget
from presentation.widgets.status_bar_widget import StatusBarWidget
from presentation.widgets.toolbar_widget import ToolbarWidget


class InterfaceIntegration:
    def __init__(
        self,
        window,
        appController,
        settingsController,
        themeManager,
        editorIntegration,
        pdfIntegration,
        spellCheckerFactory,
        availableLanguages: list[str],
    ) -> None:
        self.window = window
        self.appController = appController
        self.settingsController = settingsController
        self.themeManager = themeManager
        self.editorIntegration = editorIntegration
        self.pdfIntegration = pdfIntegration
        self.availableLanguages = availableLanguages
        self.spellCheckerLoader = SpellCheckerLoader(spellCheckerFactory, self.window)
        self.spellCheckerLoader.loaded.connect(self.on_spell_checker_loaded)

        self.statusBarWidget = StatusBarWidget()
        self.window.setStatusBar(self.statusBarWidget)

        self.explorer = FileExplorerWidget()
        self.window.set_explorer_widget(self.explorer)

        self.create_actions()
        self.create_toolbar()
        self.connect_signals()
        self.apply_settings(self.settingsController.get_settings())
        self.load_spell_checker()
        self.restore_session()

        # Registrado por último: só roda se editor e PDF já liberaram o fechamento.
        self.window.add_close_validator(self.save_window_state)

    # ---------- montagem ----------

    def create_actions(self) -> None:
        self.workspaceAction = QAction(themed_icon("folder-open"), "Abrir &pasta de trabalho...", self.window)
        self.workspaceAction.triggered.connect(self.explorer.choose_workspace)

        self.toggleExplorerAction = QAction(themed_icon("files"), "&Explorador de arquivos", self.window)
        self.toggleExplorerAction.setCheckable(True)
        self.toggleExplorerAction.setChecked(True)
        self.toggleExplorerAction.setShortcut(QKeySequence("Ctrl+Shift+E"))
        self.toggleExplorerAction.toggled.connect(self.explorer.setVisible)

        self.settingsAction = QAction(themed_icon("settings"), "&Configurações...", self.window)
        self.settingsAction.setShortcut(QKeySequence("Ctrl+,"))
        self.settingsAction.triggered.connect(self.open_settings)

        self.lineNumbersAction = QAction("&Números de linha", self.window)
        self.lineNumbersAction.setCheckable(True)
        self.lineNumbersAction.setShortcut(QKeySequence("Ctrl+Alt+L"))
        self.lineNumbersAction.toggled.connect(self.set_line_numbers)
        self.window.viewMenu.insertAction(self.window.fullScreenAction, self.lineNumbersAction)

        toolsMenu = self.window.menuBar().addMenu("&Ferramentas")
        toolsMenu.addAction(self.workspaceAction)
        toolsMenu.addAction(self.toggleExplorerAction)
        toolsMenu.addSeparator()
        toolsMenu.addAction(self.settingsAction)

    def create_toolbar(self) -> None:
        window = self.window
        for action, iconName in (
            (window.newAction, "file-plus"),
            (window.openAction, "file"),
            (window.saveAction, "save"),
            (self.pdfIntegration.open_action, "book"),
            (window.toggleThemeAction, "theme"),
        ):
            action.setIcon(themed_icon(iconName))
        self.toolbar = ToolbarWidget(
            [self.toggleExplorerAction, self.workspaceAction, window.newAction, self.pdfIntegration.open_action],
            [window.toggleThemeAction, self.settingsAction],
            window,
        )
        window.addToolBar(Qt.ToolBarArea.LeftToolBarArea, self.toolbar)

    def connect_signals(self) -> None:
        self.explorer.workspace_change_requested.connect(self.appController.set_workspace)
        self.explorer.pdf_open_requested.connect(self.pdfIntegration.open_pdf)
        self.explorer.document_open_requested.connect(self.editorIntegration.open_document)
        self.appController.workspace_changed.connect(self.show_workspace)
        self.appController.operation_failed.connect(self.show_error)
        self.settingsController.operation_failed.connect(self.statusBarWidget.show_message)

        self.window.toggleThemeAction.triggered.connect(self.toggle_theme)

        editor = self.editorIntegration.editor
        editor.text_changed.connect(lambda: self.statusBarWidget.set_word_count(editor.word_count()))
        self.statusBarWidget.set_word_count(editor.word_count())
        documentController = self.editorIntegration.controller
        documentController.document_loaded.connect(lambda document: self.appController.remember_document(document.path))
        documentController.document_loaded.connect(
            lambda document: self.statusBarWidget.set_document_info(document.is_plain_text)
        )
        self.statusBarWidget.set_document_info(documentController.document.is_plain_text)
        documentController.document_saved.connect(self.appController.remember_document)

        pdfController = self.pdfIntegration.controller
        pdfController.page_rendered.connect(lambda _page, _image: self.update_pdf_status())
        pdfController.pdf_modified.connect(self.update_pdf_status)
        pdfController.pdf_saved.connect(lambda _path: self.update_pdf_status())
        pdfController.pdf_closed.connect(self.statusBarWidget.clear_pdf_state)

    # ---------- comportamento ----------

    def show_workspace(self, folder: str) -> None:
        self.explorer.set_workspace(folder)
        self.toggleExplorerAction.setChecked(True)

    def toggle_theme(self) -> None:
        themeName = self.themeManager.toggle()
        self.settingsController.update_setting("theme", themeName)
        self.settingsController.save_settings()

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settingsController.get_settings(), self.availableLanguages, self.window)
        if not dialog.exec():
            return
        previousLanguage = self.settingsController.get_settings().spell_language
        values = dialog.changed_values()
        workspacePath = values.pop("workspace_path")
        for key, value in values.items():
            self.settingsController.update_setting(key, value)
        self.settingsController.save_settings()

        settings = self.settingsController.get_settings()
        if settings.spell_language != previousLanguage:
            self.load_spell_checker()
        self.apply_settings(settings)
        if workspacePath and workspacePath != settings.workspace_path:
            self.appController.set_workspace(workspacePath)
        self.statusBarWidget.show_message("Configurações salvas")

    def apply_settings(self, settings) -> None:
        if settings.theme != self.themeManager.currentTheme:
            self.themeManager.apply(settings.theme)
        editor = self.editorIntegration.editor
        editor.set_default_font(settings.default_font_family, settings.default_font_size)
        editor.set_spellcheck_enabled(settings.spellcheck_enabled)
        editor.set_line_numbers_enabled(settings.show_line_numbers)
        self.lineNumbersAction.blockSignals(True)
        self.lineNumbersAction.setChecked(settings.show_line_numbers)
        self.lineNumbersAction.blockSignals(False)

    def set_line_numbers(self, enabled: bool) -> None:
        self.editorIntegration.editor.set_line_numbers_enabled(enabled)
        self.settingsController.update_setting("show_line_numbers", enabled)
        self.settingsController.save_settings()

    def load_spell_checker(self) -> None:
        language = self.settingsController.get_settings().spell_language
        self.statusBarWidget.show_message(f"Carregando dicionário {language}...")
        self.spellCheckerLoader.load(language)

    def on_spell_checker_loaded(self, language: str, spellChecker) -> None:
        settings = self.settingsController.get_settings()
        if language != settings.spell_language:
            return  # o idioma mudou enquanto este dicionário carregava
        editor = self.editorIntegration.editor
        editor.set_spell_checker(spellChecker)
        editor.set_spellcheck_enabled(settings.spellcheck_enabled)
        if spellChecker.is_available():
            self.statusBarWidget.show_message(f"Dicionário {language} carregado")
        else:
            self.statusBarWidget.show_message(f"Verificação ortográfica indisponível: {spellChecker.reason}", 10000)

    def restore_session(self) -> None:
        geometry = self.settingsController.get_settings().window_geometry or {}
        if geometry.get("geometry"):
            self.window.restoreGeometry(QByteArray.fromHex(geometry["geometry"].encode()))
        if geometry.get("splitter"):
            self.window.mainSplitter.restoreState(QByteArray.fromHex(geometry["splitter"].encode()))
        workspace = self.appController.workspace_path()
        if workspace:
            self.show_workspace(str(workspace))
        lastDocument = self.appController.document_to_reopen()
        if lastDocument:
            self.editorIntegration.open_document(lastDocument)
        if self.settingsController.loadWarning:
            self.statusBarWidget.show_message(self.settingsController.loadWarning, 10000)

    def save_window_state(self) -> bool:
        self.appController.save_window_geometry({
            "geometry": self.window.saveGeometry().toHex().data().decode(),
            "splitter": self.window.mainSplitter.saveState().toHex().data().decode(),
        })
        return True

    def update_pdf_status(self) -> None:
        document = self.pdfIntegration.controller.document
        if document is None:
            self.statusBarWidget.clear_pdf_state()
            return
        self.statusBarWidget.set_pdf_state(
            document.current_page + 1, document.page_count, document.zoom, document.is_modified
        )

    def show_error(self, message: str) -> None:
        QMessageBox.warning(self.window, "Editor de Texto Acadêmico", message)
