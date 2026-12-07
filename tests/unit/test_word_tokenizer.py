from domain.word_tokenizer import find_words, should_check


def test_find_words_handles_accents_hyphen_and_apostrophe():
    words = [word for _start, _length, word in find_words("Ação, guarda-chuva e d’água 123")]
    assert words == ["Ação", "guarda-chuva", "e", "d’água"]


def test_positions_are_in_utf16_units():
    # O emoji ocupa duas unidades UTF-16, como no Qt.
    positions = [(start, length) for start, length, _word in find_words("Olá 😀 mundo")]
    assert positions == [(0, 3), (7, 5)]


def test_acronyms_and_single_letters_are_not_checked():
    assert not should_check("PDF")
    assert not should_check("a")
    assert should_check("palavra")
