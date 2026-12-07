"""Separação de palavras para a verificação ortográfica, sem depender de Qt."""
from __future__ import annotations

import re
from typing import Iterator

# Letras (com acentos), aceitando hífen ou apóstrofo no meio: "guarda-chuva", "d'água".
wordPattern = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")


def utf16_length(text: str) -> int:
    """Tamanho em unidades UTF-16, que é como o Qt conta posições no texto."""
    return len(text.encode("utf-16-le")) // 2


def find_words(text: str) -> Iterator[tuple[int, int, str]]:
    """Gera (início, tamanho, palavra) com posições em unidades UTF-16.

    Sem a conversão, o destaque ficaria deslocado depois de emojis.
    """
    utf16Position = 0
    pythonPosition = 0
    for match in wordPattern.finditer(text):
        start, end = match.span()
        utf16Position += utf16_length(text[pythonPosition:start])
        wordLength = utf16_length(match.group())
        yield utf16Position, wordLength, match.group()
        utf16Position += wordLength
        pythonPosition = end


def should_check(word: str) -> bool:
    """Letras soltas e siglas em maiúsculas (PDF, ABNT) não são verificadas."""
    return len(word) > 1 and not word.isupper()
