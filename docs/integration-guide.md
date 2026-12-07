# Integração dos módulos

A aplicação é montada em `src/main.py` (composition root), na função
`build_main_window()`. Cada módulo é ligado à `MainWindow` por uma classe de
integração, no mesmo padrão da `PdfIntegration`:

| Classe | Arquivo | O que conecta |
|---|---|---|
| `EditorIntegration` | `presentation/windows/editor_integration.py` | `EditorWidget`, `DocumentController`, ações Novo/Abrir/Salvar/Salvar como |
| `PdfIntegration` | `presentation/windows/pdf_integration.py` | `PDFViewerWidget`, `PdfController`, menu PDF |
| `InterfaceIntegration` | `presentation/windows/interface_integration.py` | explorador, barra de atividades, barra de status, temas e configurações |

Os módulos usam os pontos de integração da `MainWindow` (`set_editor_widget`,
`set_pdf_viewer_widget`, `set_explorer_widget`, `add_close_validator`,
`update_window_title`, as ações públicas e `viewMenu`, onde a interface
acrescenta a opção "Números de linha").

Ícones: o ícone do sistema fica em `src/resources/icons/app.ico` (janela,
barra de tarefas e executável). Os ícones coloridos de arquivos e pastas do
explorador são desenhados em `presentation/themes/file_icons.py`; para um
novo tipo, basta incluir a extensão em `fileTypes` ou a pasta em `folderColors`.

Realce de sintaxe: arquivos de código e Markdown abertos como texto recebem
cores conforme a extensão. As regras ficam em `domain/code_syntax.py` (sem Qt,
testadas em `tests/unit/test_code_syntax.py`) e as cores em `syntaxColors`
(`theme_manager.py`). O `SpellHighlighter` aplica as duas coisas, porque um
documento do Qt aceita um único realce; em código, o corretor só verifica
comentários e strings.

## Fluxos

- Explorador: mostra todos os arquivos da pasta de trabalho. Ao ativar um
  arquivo (duplo clique ou Enter), `pdf_open_requested(path)` chama
  `PdfIntegration.open_pdf(path)` e `document_open_requested(path)` chama
  `EditorIntegration.open_document(path)`. O explorador não abre arquivos.
  Isso amplia a seção 6.7 da especificação, que previa só PDFs no MVP.
- Documentos: `.html`/`.htm` abrem com formatação; os demais arquivos de texto
  UTF-8 (`.txt`, `.md`, código) abrem como texto simples
  (`Document.content_format == "text"`) e são salvos sem HTML. Arquivos
  binários ou acima de 20 MB mostram um aviso.
- Pasta de trabalho: `FileExplorerWidget.workspace_change_requested` passa
  pelo `AppController.set_workspace`, que valida a pasta, grava no JSON e
  emite `workspace_changed`.
- Tema: a ação "Alternar tema" (Ctrl+Shift+T) chama o `ThemeManager` e grava
  a escolha. Os dois temas usam a mesma folha `presentation/themes/theme.qss`;
  as cores ficam em `theme_manager.themeColors`. Os ícones
  (`presentation/themes/icons.py`) são desenhados na cor do tema atual.
- Barra de atividades: o `ToolbarWidget` fica na lateral esquerda, só com
  ícones, como nos editores de código; as ações continuam nos menus.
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
pytest -q
```

O `pytest.ini` já coloca `src` no caminho de importação.

## Executável

```bash
pyinstaller editor.spec
```

Gera `dist/EditorAcademico/EditorAcademico.exe`. Coloque `pt_BR.dic` e
`pt_BR.aff` em `src/resources/dictionaries/` antes, para o corretor ir junto.
