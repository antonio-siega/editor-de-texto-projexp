# Módulo do Editor de Texto e Corretor Ortográfico

Arquivos novos para o editor (Integrante 1), organizados na mesma estrutura
`src/` e no mesmo padrão de integração do módulo de PDF.

## O que está incluído

- `EditorWidget` com QTextEdit: negrito, itálico, sublinhado, tachado, fonte,
  tamanho e alinhamentos (esquerda, centro, direita, justificado).
- Contrato da especificação: `get_html()`, `set_html(html)`, sinal
  `document_modified(bool)` e métodos `set_bold`, `set_italic`, `set_underline`,
  `set_strikeout`, `set_font_family`, `set_font_size` e `set_alignment`.
- `DocumentController` com `new_document`, `open_document`, `save_document`,
  `save_document_as`, `mark_modified` e os sinais `document_loaded`,
  `document_saved` e `operation_failed`.
- `HtmlDocumentRepository` com `load`, `save` e `exists`, em UTF-8 e com
  gravação atômica.
- Verificação ortográfica com Spylls (Hunspell em Python puro, instala no
  Windows sem compilar): sublinhado vermelho, sugestões no botão direito,
  "Adicionar ao dicionário" (vale para a sessão, como define a especificação)
  e "Ignorar".
- `EditorIntegration`, que liga o editor às ações Novo, Abrir, Salvar e
  Salvar como da `MainWindow` e pede confirmação antes de fechar com
  alterações não salvas.
- Testes unitários em `tests/unit/`.

## Instalação

```bash
pip install -r requirements-editor.txt
```

O dicionário `pt_BR` (LibreOffice/VERO) já está em
`src/resources/dictionaries/`. Sem ele, ou sem o Spylls instalado, o editor
funciona normalmente, só sem a verificação ortográfica.

## Testes

```bash
PYTHONPATH=src pytest -q tests/unit
```

No Windows (PowerShell):

```powershell
$env:PYTHONPATH="src"; pytest -q tests/unit
```

## Integração

Feita em `src/main.py`, no mesmo formato da integração de PDF:

```python
from presentation.windows.editor_integration import EditorIntegration

janela.editor_integration = EditorIntegration(janela)
```

Nenhum arquivo dos outros integrantes foi alterado, exceto as duas linhas
acima no `main.py`.

## Decisões

- Documentos salvos em `.html` (extensão adicionada automaticamente).
- Os atalhos de formatação só valem com o foco no editor, para não
  conflitar com o painel de PDF.
- Siglas em maiúsculas (PDF, ABNT) e letras soltas não são verificadas.
- Palavras com hífen são aceitas quando todas as partes estão corretas.
