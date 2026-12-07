# Integração dos módulos

A aplicação é montada em `src/main.py` (composition root), na função
`build_main_window()`. Cada módulo é ligado à `MainWindow` por uma classe de
integração, no mesmo padrão da `PdfIntegration`:

| Classe | Arquivo | O que conecta |
|---|---|---|
| `EditorIntegration` | `presentation/windows/editor_integration.py` | `EditorWidget`, `DocumentController`, ações Novo/Abrir/Salvar/Salvar como |
| `PdfIntegration` | `presentation/windows/pdf_integration.py` | `PDFViewerWidget`, `PdfController`, menu PDF |
| `InterfaceIntegration` | `presentation/windows/interface_integration.py` | explorador, barra de ferramentas, barra de status, temas e configurações |

A `MainWindow` não foi alterada: os módulos usam os pontos de integração que
ela já oferece (`set_editor_widget`, `set_pdf_viewer_widget`,
`set_explorer_widget`, `add_close_validator`, `update_window_title` e as ações
públicas).

## Fluxos

- Explorador: `FileExplorerWidget.pdf_open_requested(path)` chama
  `PdfIntegration.open_pdf(path)`. O explorador não abre arquivos.
- Pasta de trabalho: `FileExplorerWidget.workspace_change_requested` passa
  pelo `AppController.set_workspace`, que valida a pasta, grava no JSON e
  emite `workspace_changed`.
- Tema: a ação "Alternar tema" (Ctrl+Shift+T) chama o `ThemeManager` e grava
  a escolha.
- Fechamento: editor e PDF registram validadores; se o usuário cancelar em
  qualquer um, a janela não fecha. Depois disso a geometria da janela é salva.

## Alterações no módulo de PDF

Mínimas, para ligar o explorador e o encerramento:

- `_open_pdf()` foi dividido em diálogo + `open_pdf(path)`, que o explorador usa.
- O validador de fechamento confirma anotações não salvas.
- A ação "Salvar PDF" do menu Arquivo (que já existia, desabilitada) agora
  salva o PDF e fica ativa enquanto há um PDF aberto.

## Configurações

Arquivo JSON em `%APPDATA%\EditorAcademico\settings.json` no Windows
(`~/.config/EditorAcademico/` no Linux, `~/Library/Application Support/EditorAcademico/`
no macOS). JSON inválido não impede a inicialização: os padrões são usados, o
arquivo antigo é guardado como `settings.json.invalido` e a barra de status
avisa.

## Testes

```bash
pip install -r requirements.txt
PYTHONPATH=src pytest -q
```

PowerShell: `$env:PYTHONPATH="src"; pytest -q`

## Executável

```bash
pyinstaller editor.spec
```

Gera `dist/EditorAcademico/EditorAcademico.exe`. Coloque `pt_BR.dic` e
`pt_BR.aff` em `src/resources/dictionaries/` antes, para o corretor ir junto.
