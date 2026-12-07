<div align="center">

<img src="docs/images/icone.png" width="96" alt="Ícone do Editor Acadêmico">

# Editor Acadêmico

**Um editor de texto pensado para a produção científica: escreva o seu trabalho, leia as referências em PDF e organize os arquivos da pesquisa na mesma janela.**

Feito como atividade avaliativa na disciplina de Projetos Experimentais do Bacharelado em Sistemas de Informação do **IFNMG – Campus Pirapora**.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt%206-41CD52?logo=qt&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-PDF-e5484d)
![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue)

</div>

![Editor com um capítulo aberto ao lado de um artigo em PDF, no tema escuro](docs/images/editor-pdf-dark.png)

## Sobre o projeto

Quem escreve um TCC, um artigo ou um relatório de pesquisa costuma alternar o tempo todo entre o editor de texto, o leitor de PDF e o gerenciador de arquivos. O **Editor Acadêmico** junta essas três coisas numa interface única e sem distrações, inspirada nos editores de código modernos, como o VS Code e o Zed.

Na lateral fica o **explorador** com a pasta do trabalho. No centro, o **editor** com formatação e verificação ortográfica em português. Ao lado, o **visualizador de PDF**, onde dá para grifar trechos e fazer anotações nas referências enquanto o texto é escrito.

## Funcionalidades

### Editor de texto
- Formatação: negrito, itálico, sublinhado, tachado, fonte, tamanho e alinhamento (esquerda, centro, direita e justificado).
- Documentos formatados são salvos em **HTML**; arquivos `.txt`, `.md` e de código abrem como texto simples, com fonte monoespaçada.
- **Verificação ortográfica em português do Brasil**: palavras erradas sublinhadas em vermelho, sugestões no botão direito, "Adicionar ao dicionário" e "Ignorar".
- **Números de linha**, que podem ser desligados em *Exibir → Números de linha*.
- **Cores de sintaxe** para arquivos de programação (Python, C/C++, Java, C#, JavaScript/TypeScript, Go, Rust, JSON, CSS, XML, SQL, shell/PowerShell, YAML/TOML/INI) e para Markdown.
- Aviso de alterações não salvas (●) na aba e na barra de título, com confirmação antes de fechar.

### Leitura de PDFs
- Visualização com navegação entre páginas e zoom de 50% a 300%.
- Seleção e cópia de texto, **grifos** e **notas** nas páginas.
- As anotações ficam gravadas no próprio PDF ao salvar.

### Organização e aparência
- **Explorador de arquivos** da pasta de trabalho, com filtro por nome e ícones coloridos por tipo de arquivo e por pasta.
- **Temas claro e escuro**, alternados com um clique.
- Barra de atividades lateral, barra de status com número de palavras e página do PDF, e modo tela cheia.
- **Configurações persistentes**: tema, pasta de trabalho, fonte e tamanho padrão, idioma do dicionário, números de linha e tamanho da janela são lembrados entre as sessões.

## Capturas de tela

<table>
  <tr>
    <td width="50%"><img src="docs/images/editor-pdf-light.png" alt="Tema claro com editor e PDF"></td>
    <td width="50%"><img src="docs/images/codigo-dark.png" alt="Arquivo Python com cores de sintaxe"></td>
  </tr>
  <tr>
    <td align="center"><sub>Tema claro: capítulo do trabalho e referência em PDF</sub></td>
    <td align="center"><sub>Arquivo de código com cores de sintaxe e números de linha</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/configuracoes.png" width="440" alt="Janela de configurações"><br>
  <sub>Configurações</sub>
</p>

## Como executar

É necessário ter o **Python 3.10 ou mais recente**.

```bash
# 1. Clonar o repositório
git clone https://github.com/antonio-siega/editor-de-texto-projexp.git
cd editor-de-texto-projexp

# 2. Criar e ativar um ambiente virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux e macOS

# 3. Instalar as dependências
pip install -r requirements.txt

# 4. Abrir o editor
python src/main.py
```

Na primeira vez, use **Abrir pasta** no explorador para escolher a pasta do seu trabalho.

### Gerar o executável

```bash
pyinstaller editor.spec
```

O programa fica em `dist/EditorAcademico/`, já com o ícone, os temas e o dicionário pt_BR.

## Atalhos de teclado

| Ação | Atalho |
|---|---|
| Novo documento | `Ctrl+N` |
| Abrir documento | `Ctrl+O` |
| Salvar / Salvar como | `Ctrl+S` / `Ctrl+Shift+S` |
| Abrir PDF | `Ctrl+Shift+O` |
| Negrito / Itálico / Sublinhado | `Ctrl+B` / `Ctrl+I` / `Ctrl+U` |
| Tachado | `Ctrl+Shift+X` |
| Mostrar ou esconder o explorador | `Ctrl+Shift+E` |
| Alternar tema claro/escuro | `Ctrl+Shift+T` |
| Números de linha | `Ctrl+Alt+L` |
| Configurações | `Ctrl+,` |
| Tela cheia | `F11` |

## Arquitetura

O código segue uma arquitetura em camadas, em que cada camada só depende das camadas internas:

```
src/
├── main.py              # ponto de entrada: monta a janela e liga os módulos
├── domain/              # modelos e regras sem dependência de interface (documento, configurações, sintaxe)
├── application/         # controladores que coordenam os casos de uso (documentos, PDF, configurações)
├── infrastructure/      # acesso a arquivos, PyMuPDF, Spylls e configurações em JSON
├── presentation/        # interface PySide6: janela, widgets, diálogos, temas e ícones
└── resources/           # ícone do programa e dicionário pt_BR
```

Cada módulo (editor, PDF e interface) é ligado à janela principal por uma classe de integração. Os detalhes estão em [`docs/integration-guide.md`](docs/integration-guide.md).

| Tecnologia | Uso |
|---|---|
| [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6) | Interface gráfica |
| [PyMuPDF](https://pymupdf.readthedocs.io/) | Renderização e anotação de PDFs |
| [Spylls](https://github.com/zverok/spylls) | Verificação ortográfica (Hunspell em Python puro) |
| [pytest](https://docs.pytest.org/) | Testes automatizados |
| [PyInstaller](https://pyinstaller.org/) | Geração do executável |

## Testes

```bash
pytest -q
```

Os testes de unidade cobrem os modelos, os controladores, a leitura e gravação de arquivos, o serviço de PDF, o corretor ortográfico e as regras de cores de sintaxe. Os testes de integração montam a janela completa, sem exibi-la na tela.

## Documentação

| Documento | Conteúdo |
|---|---|
| [`docs/integration-guide.md`](docs/integration-guide.md) | Como os módulos se conectam, temas, ícones e configurações |
| [`docs/pdf-module-integration.md`](docs/pdf-module-integration.md) | Integração do módulo de PDF |
| [`EDITOR_MODULE_README.md`](EDITOR_MODULE_README.md) | Módulo do editor e do corretor ortográfico |
| [`PDF_MODULE_README.md`](PDF_MODULE_README.md) | Módulo de PDF |
| [`responsabilidades.md`](responsabilidades.md) | Divisão do trabalho entre as frentes da equipe |
| [`especificacao_tecnica_editor_academico-1.pdf`](especificacao_tecnica_editor_academico-1.pdf) | Especificação técnica do projeto |

## Equipe

O desenvolvimento foi dividido em cinco frentes, descritas em [`responsabilidades.md`](responsabilidades.md):

1. **Interface gráfica**: janela principal, explorador, menus e temas.
2. **Editor de texto**: edição, formatação e salvamento.
3. **Gerenciamento de PDFs**: visualização, grifos e anotações.
4. **Ortografia e configurações**: corretor e preferências do usuário.
5. **Integração e qualidade**: arquitetura, testes e executável.

## Licença

Distribuído sob a licença MIT. Veja [`LICENSE`](LICENSE).

O dicionário pt_BR vem do projeto VERO (LibreOffice), sob as licenças LGPLv3 e MPL. Os detalhes estão em [`src/resources/dictionaries/`](src/resources/dictionaries/).
