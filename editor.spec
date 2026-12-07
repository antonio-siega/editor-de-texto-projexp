# -*- mode: python ; coding: utf-8 -*-
# Gera o executável: pyinstaller editor.spec
# Resultado: dist/EditorAcademico/EditorAcademico.exe

from pathlib import Path

projectRoot = Path(SPECPATH)
sourceDir = projectRoot / "src"

# Folha de estilo dos temas e imagens usadas por ela.
dataFiles = [
    (str(themeFile), "presentation/themes")
    for themeFile in (sourceDir / "presentation" / "themes").glob("*")
    if themeFile.suffix.lower() in (".qss", ".svg")
]
dataFiles.append((str(sourceDir / "resources" / "icons" / "app.ico"), "resources/icons"))
# Dicionários pt_BR.dic e pt_BR.aff, quando presentes.
for dictionaryFile in (sourceDir / "resources" / "dictionaries").glob("*"):
    if dictionaryFile.suffix.lower() in (".dic", ".aff"):
        dataFiles.append((str(dictionaryFile), "resources/dictionaries"))

analysis = Analysis(
    [str(sourceDir / "main.py")],
    pathex=[str(sourceDir)],
    binaries=[],
    datas=dataFiles,
    hiddenimports=["pymupdf", "spylls.hunspell", "PySide6.QtSvg"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "PyQt5", "PyQt6"],
    noarchive=False,
)
pythonArchive = PYZ(analysis.pure)

executable = EXE(
    pythonArchive,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="EditorAcademico",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(sourceDir / "resources" / "icons" / "app.ico"),
)

collection = COLLECT(
    executable,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    name="EditorAcademico",
)
