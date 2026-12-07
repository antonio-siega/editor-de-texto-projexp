from pathlib import Path

from domain.code_syntax import cStyle, language_for_path, markdown, python, tokenize_line


def kinds(language, text, state=0):
    tokens, nextState = tokenize_line(language, text, state)
    return [(text[token.start:token.start + token.length], token.kind) for token in tokens], nextState


def test_language_is_chosen_by_extension():
    assert language_for_path(Path("main.PY")) is python
    assert language_for_path(Path("app.ts")) is cStyle
    assert language_for_path(Path("notas.md")) is markdown
    assert language_for_path(Path("cronograma.txt")) is None
    assert language_for_path(None) is None


def test_hash_inside_string_is_not_a_comment():
    tokens, _ = kinds(python, 'texto = "a # b"  # nota')
    assert tokens == [('"a # b"', "string"), ("# nota", "comment")]


def test_python_keywords_functions_and_numbers():
    tokens, _ = kinds(python, "def media(x): return x / 2")
    assert ("def", "keyword") in tokens
    assert ("media", "function") in tokens
    assert ("return", "control") in tokens
    assert ("2", "number") in tokens


def test_block_comment_continues_on_next_line():
    tokens, state = kinds(cStyle, "int x; /* começo")
    assert tokens[-1] == ("/* começo", "comment") and state > 0
    tokens, state = kinds(cStyle, "fim */ return 1;", state)
    assert tokens[0] == ("fim */", "comment") and state == 0
    assert ("return", "control") in tokens


def test_markdown_heading_and_emphasis():
    assert kinds(markdown, "# Capítulo 1")[0] == [("# Capítulo 1", "heading")]
    tokens, _ = kinds(markdown, "um **destaque** e `código`")
    assert tokens == [("**destaque**", "emphasis"), ("`código`", "code")]
