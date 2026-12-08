"""Gera o executável do Editor Acadêmico com PyInstaller.

Uso (na raiz do repositório, com o ambiente virtual ativado):
    python build_exe.py

Resultado: dist/EditorAcademico/EditorAcademico.exe
As configurações de empacotamento ficam em editor.spec.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

projectRoot = Path(__file__).resolve().parent
specFile = projectRoot / "editor.spec"
outputFolder = projectRoot / "dist" / "EditorAcademico"


def check_dependencies() -> bool:
    """Confirma que as bibliotecas do projeto estão no Python que executa o build."""
    requiredModules = {"PyInstaller": "pyinstaller", "PySide6": "PySide6", "pymupdf": "PyMuPDF", "spylls": "spylls"}
    missingPackages = [
        packageName
        for moduleName, packageName in requiredModules.items()
        if importlib.util.find_spec(moduleName) is None
    ]
    if missingPackages:
        print("Pacotes ausentes: " + ", ".join(missingPackages))
        print("Instale as dependências com: python -m pip install -r requirements.txt")
        return False
    return True


def build_executable() -> int:
    """Executa o PyInstaller com o editor.spec, recriando build/ e dist/ do zero."""
    command = [sys.executable, "-m", "PyInstaller", str(specFile), "--clean", "--noconfirm"]
    return subprocess.run(command, cwd=projectRoot).returncode


def main() -> int:
    if not check_dependencies():
        return 1
    exitCode = build_executable()
    if exitCode == 0:
        print(f"\nExecutável gerado em: {outputFolder / 'EditorAcademico.exe'}")
        print("Para distribuir, copie a pasta inteira, não apenas o .exe.")
    else:
        print("\nO PyInstaller terminou com erro. Veja as mensagens acima.")
    return exitCode


if __name__ == "__main__":
    sys.exit(main())
