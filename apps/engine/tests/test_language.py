from app.services.language import detect_language


def test_latin_text_is_english_ltr():
    assert detect_language("This is an English sentence with ordinary Latin letters.") == (
        "en",
        "ltr",
    )


def test_twenty_percent_arabic_script_is_urdu_rtl():
    text = "ا" * 20 + "a" * 80

    assert detect_language(text) == ("ur", "rtl")


def test_just_below_twenty_percent_arabic_script_is_english_ltr():
    text = "ا" * 19 + "a" * 81

    assert detect_language(text) == ("en", "ltr")


def test_arabic_script_only_is_urdu_rtl():
    assert detect_language("یہ ایک اردو جملہ ہے") == ("ur", "rtl")


def test_digits_punctuation_and_empty_text_are_undetermined_ltr():
    assert detect_language("") == ("und", "ltr")
    assert detect_language("12345 !!! ... 67890") == ("und", "ltr")
    assert detect_language("۱۲۳۴۵ ؟؟؟") == ("und", "ltr")
