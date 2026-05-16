"""Pilnuje, żeby każdy tekst miał tłumaczenie angielskie i aktualny plik .mo."""

import re
from pathlib import Path

from django.conf import settings

CATALOG = Path(settings.BASE_DIR) / "locale" / "en" / "LC_MESSAGES"


def _entries():
    text = (CATALOG / "django.po").read_text(encoding="utf8")
    return [block for block in re.split(r"\n\s*\n", text) if "msgid" in block][1:]


def test_every_message_has_english_translation():
    untranslated = [
        block
        for block in _entries()
        if re.search(r'^msgstr(\[\d\])? ""\Z', block.strip(), flags=re.M)
        and not re.search(r'^msgstr(\[\d\])? "\S', block, flags=re.M)
    ]
    assert untranslated == []


def test_no_fuzzy_translations():
    assert not any("#, fuzzy" in block for block in _entries())


def test_compiled_catalog_is_newer_than_source():
    assert (CATALOG / "django.mo").stat().st_mtime >= (CATALOG / "django.po").stat().st_mtime - 1
