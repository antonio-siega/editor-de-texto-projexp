"""Regras de realce de sintaxe para arquivos de programação.

Sem dependência do Qt: tokenize_line devolve trechos (início, tamanho, tipo) e o
estado de comentários/strings que continuam na linha seguinte. A cor de cada
tipo fica na camada de apresentação.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# Tipos de trecho reconhecidos.
keywordKind = "keyword"
controlKind = "control"
constantKind = "constant"
typeKind = "type"
functionKind = "function"
stringKind = "string"
numberKind = "number"
commentKind = "comment"
decoratorKind = "decorator"
tagKind = "tag"
attributeKind = "attribute"
propertyKind = "property"
headingKind = "heading"
emphasisKind = "emphasis"
codeKind = "code"
linkKind = "link"

# Trechos de texto corrido, onde a verificação ortográfica faz sentido. Strings ficam
# de fora: em código costumam ser chaves, caminhos e nomes técnicos ("nosniff").
proseKinds = frozenset({commentKind})


@dataclass(frozen=True)
class MultiLineRule:
    start: str
    end: str
    kind: str


@dataclass(frozen=True)
class Language:
    name: str
    rules: tuple[tuple[str, str], ...]
    multiLineRules: tuple[MultiLineRule, ...] = ()
    # Markdown é texto corrido: a ortografia vale para tudo, não só comentários e strings.
    isProse: bool = False
    pattern: re.Pattern = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        # Uma única expressão com alternativas na ordem de prioridade: assim um "#"
        # dentro de uma string não vira comentário.
        parts = [f"(?P<m{index}>{re.escape(rule.start)})" for index, rule in enumerate(self.multiLineRules)]
        parts += [f"(?P<r{index}>{regex})" for index, (regex, _kind) in enumerate(self.rules)]
        object.__setattr__(self, "pattern", re.compile("|".join(parts)))


def words(*names: str) -> str:
    return r"\b(?:" + "|".join(names) + r")\b"


doubleQuoted = r'"(?:[^"\\]|\\.)*"?'
singleQuoted = r"'(?:[^'\\]|\\.)*'?"
numberRegex = r"\b(?:0[xX][0-9a-fA-F_]+|0[bB][01_]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)[a-zA-Z]*\b"
callRegex = r"\b[A-Za-z_]\w*(?=\s*\()"
capitalizedRegex = r"\b[A-Z]\w*\b"

python = Language(
    "Python",
    rules=(
        (r"#.*", commentKind),
        (r"[rRbBuUfF]{0,2}" + doubleQuoted, stringKind),
        (r"[rRbBuUfF]{0,2}" + singleQuoted, stringKind),
        (r"@[\w.]+", decoratorKind),
        (words("if", "elif", "else", "for", "while", "try", "except", "finally", "with", "return",
               "yield", "break", "continue", "raise", "pass", "import", "from", "as", "match", "case",
               "await", "assert"), controlKind),
        (words("def", "class", "lambda", "and", "or", "not", "in", "is", "global", "nonlocal",
               "del", "async"), keywordKind),
        (words("True", "False", "None", "self", "cls"), constantKind),
        (numberRegex, numberKind),
        (callRegex, functionKind),
        (capitalizedRegex, typeKind),
    ),
    multiLineRules=(MultiLineRule('"""', '"""', stringKind), MultiLineRule("'''", "'''", stringKind)),
)

cStyleControl = words(
    "if", "else", "for", "while", "do", "switch", "case", "default", "break", "continue", "return",
    "try", "catch", "finally", "throw", "throws", "goto", "import", "export", "from", "package",
    "using", "namespace", "include", "await", "yield", "match", "loop", "defer", "go", "select",
)
cStyleKeywords = words(
    "class", "struct", "enum", "interface", "union", "trait", "impl", "fn", "func", "function",
    "def", "var", "let", "const", "static", "public", "private", "protected", "internal", "final",
    "abstract", "virtual", "override", "extends", "implements", "new", "delete", "typeof",
    "instanceof", "void", "int", "long", "short", "char", "float", "double", "bool", "boolean",
    "byte", "string", "auto", "unsigned", "signed", "mut", "pub", "mod", "use", "type", "async",
    "readonly", "declare", "of", "in", "as", "is", "where", "sizeof", "volatile", "extern",
    "inline", "template", "typename", "val", "fun", "object", "data", "sealed", "open", "echo",
)
cStyleConstants = words("true", "false", "null", "nullptr", "undefined", "nil", "this", "self", "super", "NaN")

cStyle = Language(
    "C/Java/JavaScript",
    rules=(
        (r"//.*", commentKind),
        (r"#\s*\w+", decoratorKind),  # diretivas do pré-processador
        (doubleQuoted, stringKind),
        (singleQuoted, stringKind),
        (r"`(?:[^`\\]|\\.)*`?", stringKind),
        (r"@[\w.]+", decoratorKind),
        (cStyleControl, controlKind),
        (cStyleKeywords, keywordKind),
        (cStyleConstants, constantKind),
        (numberRegex, numberKind),
        (callRegex, functionKind),
        (capitalizedRegex, typeKind),
    ),
    multiLineRules=(MultiLineRule("/*", "*/", commentKind),),
)

json = Language(
    "JSON",
    rules=(
        (r'"(?:[^"\\]|\\.)*"(?=\s*:)', propertyKind),
        (doubleQuoted, stringKind),
        (words("true", "false", "null"), constantKind),
        (r"-?" + numberRegex, numberKind),
    ),
)

css = Language(
    "CSS",
    rules=(
        (r"//.*", commentKind),
        (doubleQuoted, stringKind),
        (singleQuoted, stringKind),
        (r"[\w-]+(?=\s*:[^:{;]*[;}]?\s*$)", propertyKind),
        (r"@[\w-]+", controlKind),
        (r"#[0-9a-fA-F]{3,8}\b", numberKind),
        (r"-?\d*\.?\d+(?:px|em|rem|%|vh|vw|s|ms|pt|deg|fr)?\b", numberKind),
        (r"[.#][\w-]+", typeKind),
        (r"\b[a-z][\w-]*(?=\s*\()", functionKind),
    ),
    multiLineRules=(MultiLineRule("/*", "*/", commentKind),),
)

markup = Language(
    "XML/HTML",
    rules=(
        (r"</?[\w:.-]+|/?>", tagKind),
        (r"\b[\w:.-]+(?==)", attributeKind),
        (doubleQuoted, stringKind),
        (singleQuoted, stringKind),
        (r"&\w+;", constantKind),
    ),
    multiLineRules=(MultiLineRule("<!--", "-->", commentKind),),
)

sql = Language(
    "SQL",
    rules=(
        (r"--.*", commentKind),
        (singleQuoted, stringKind),
        (doubleQuoted, propertyKind),
        # (?i:...) e não (?i): a opção vale só para esta regra.
        (r"(?i:\b(?:select|from|where|insert|into|values|update|set|delete|create|table|alter|drop|"
         r"join|left|right|inner|outer|on|group|by|order|having|limit|offset|and|or|not|null|as|"
         r"distinct|union|all|primary|key|foreign|references|index|view|begin|commit|case|when|"
         r"then|else|end|is|in|like|between|exists|default)\b)", keywordKind),
        (numberRegex, numberKind),
        (callRegex, functionKind),
    ),
    multiLineRules=(MultiLineRule("/*", "*/", commentKind),),
)

shell = Language(
    "Shell",
    rules=(
        (r"(?:^|(?<=\s))#.*", commentKind),
        (doubleQuoted, stringKind),
        (singleQuoted, stringKind),
        (r"\$\{?[\w:]+\}?", attributeKind),
        (words("if", "then", "else", "elif", "fi", "for", "foreach", "while", "do", "done", "case",
               "esac", "in", "function", "return", "exit", "param", "switch", "break", "continue",
               "try", "catch", "finally", "throw"), controlKind),
        (words("echo", "export", "local", "source", "cd", "set", "unset", "readonly"), keywordKind),
        (r"\b[A-Z][a-z]+-[A-Z]\w+\b", functionKind),  # cmdlets do PowerShell
        (r"(?<=\s)--?[\w-]+", propertyKind),
        (numberRegex, numberKind),
    ),
)

config = Language(
    "YAML/TOML/INI",
    rules=(
        (r"(?:^|(?<=\s))[#;].*", commentKind),
        (r"^\s*\[[^\]]*\]", typeKind),
        (r"^\s*-?\s*[\w.\-\"']+\s*(?=[:=])", propertyKind),
        (doubleQuoted, stringKind),
        (singleQuoted, stringKind),
        (words("true", "false", "yes", "no", "on", "off", "null"), constantKind),
        (numberRegex, numberKind),
    ),
)

markdown = Language(
    "Markdown",
    rules=(
        (r"^\s{0,3}#{1,6}\s.*", headingKind),
        (r"`[^`]+`", codeKind),
        (r"^\s*```.*", codeKind),
        # Sem grupos numerados: as regras são unidas numa só expressão.
        (r"\*\*(?=\S).+?(?<=\S)\*\*|__(?=\S).+?(?<=\S)__", emphasisKind),
        (r"(?<![\w*])\*(?=\S)[^*]+?(?<=\S)\*(?![\w*])|(?<![\w_])_(?=\S)[^_]+?(?<=\S)_(?![\w_])", emphasisKind),
        (r"!?\[[^\]]*\]\([^)]*\)", linkKind),
        (r"^\s*(?:[-*+]|\d+[.)])\s", controlKind),
        (r"^\s*>.*", commentKind),
    ),
    isProse=True,
)

languagesBySuffix = {
    **dict.fromkeys((".py", ".pyw", ".pyi"), python),
    **dict.fromkeys((".c", ".h", ".cpp", ".hpp", ".cc", ".cxx", ".java", ".cs", ".go", ".rs", ".kt",
                     ".kts", ".swift", ".dart", ".php", ".scala", ".js", ".jsx", ".mjs", ".cjs",
                     ".ts", ".tsx", ".groovy", ".gradle"), cStyle),
    **dict.fromkeys((".json", ".jsonc"), json),
    **dict.fromkeys((".css", ".scss", ".less"), css),
    **dict.fromkeys((".xml", ".svg", ".xaml", ".vue", ".xhtml", ".csproj", ".plist"), markup),
    ".sql": sql,
    **dict.fromkeys((".sh", ".bash", ".zsh", ".ps1", ".psm1"), shell),
    **dict.fromkeys((".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".properties", ".env"), config),
    **dict.fromkeys((".md", ".markdown"), markdown),
}


def language_for_path(path: Path | None) -> Language | None:
    if path is None:
        return None
    return languagesBySuffix.get(path.suffix.lower())


@dataclass
class Token:
    start: int
    length: int
    kind: str


def tokenize_line(language: Language, text: str, state: int = 0) -> tuple[list[Token], int]:
    """Divide uma linha em trechos.

    state 0 indica que a linha começa fora de comentários/strings de várias linhas;
    state n indica que continua a regra multiLineRules[n - 1]. Devolve o estado
    em que a linha seguinte começa.
    """
    tokens: list[Token] = []
    position = 0
    if state > 0:
        rule = language.multiLineRules[state - 1]
        endIndex = text.find(rule.end)
        if endIndex < 0:
            tokens.append(Token(0, len(text), rule.kind))
            return tokens, state
        position = endIndex + len(rule.end)
        tokens.append(Token(0, position, rule.kind))

    while position < len(text):
        match = language.pattern.search(text, position)
        if match is None:
            break
        groupName = match.lastgroup or ""
        index = int(groupName[1:])
        if groupName.startswith("m"):
            rule = language.multiLineRules[index]
            endIndex = text.find(rule.end, match.end())
            if endIndex < 0:
                tokens.append(Token(match.start(), len(text) - match.start(), rule.kind))
                return tokens, index + 1
            end = endIndex + len(rule.end)
            tokens.append(Token(match.start(), end - match.start(), rule.kind))
            position = end
            continue
        if match.end() > match.start():
            tokens.append(Token(match.start(), match.end() - match.start(), language.rules[index][1]))
        position = max(match.end(), match.start() + 1)
    return tokens, 0
