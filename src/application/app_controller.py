"""Coordenação geral: pasta de trabalho, último documento e estado da janela."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from application.settings_controller import SettingsController
from infrastructure.filesystem.file_system_service import FileSystemService


class AppController(QObject):
    workspace_changed = Signal(str)
    operation_failed = Signal(str)

    def __init__(
        self,
        settingsController: SettingsController,
        fileSystemService: FileSystemService,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.settingsController = settingsController
        self.fileSystemService = fileSystemService

    def workspace_path(self) -> Path | None:
        savedPath = self.settingsController.get_settings().workspace_path
        return Path(savedPath) if self.fileSystemService.is_valid_folder(savedPath) else None

    def set_workspace(self, folder: Path | str) -> bool:
        if not self.fileSystemService.is_valid_folder(folder):
            self.operation_failed.emit(f"Pasta inválida: {folder}")
            return False
        folderPath = str(Path(folder))
        self.settingsController.update_setting("workspace_path", folderPath)
        self.settingsController.save_settings()
        self.workspace_changed.emit(folderPath)
        return True

    def workspace_pdfs(self) -> list[Path]:
        workspace = self.workspace_path()
        if workspace is None:
            return []
        try:
            return self.fileSystemService.list_pdfs(workspace)
        except OSError as error:
            self.operation_failed.emit(f"Não foi possível listar a pasta: {error}")
            return []

    def remember_document(self, path: Path | str | None) -> None:
        self.settingsController.update_setting("last_document_path", str(path) if path else None)
        self.settingsController.save_settings()

    def document_to_reopen(self) -> Path | None:
        lastPath = self.settingsController.get_settings().last_document_path
        return Path(lastPath) if lastPath and Path(lastPath).is_file() else None

    def save_window_geometry(self, geometry: dict) -> None:
        self.settingsController.update_setting("window_geometry", geometry)
        self.settingsController.save_settings()
