from django.contrib.staticfiles import finders


def _stylesheet():
    with open(finders.find("css/deskly.css"), encoding="utf8") as file:
        return file.read()


def test_project_stylesheet_is_found():
    assert finders.find("css/deskly.css")


def test_dark_theme_follows_system_and_manual_choice():
    css = _stylesheet()

    assert "@media (prefers-color-scheme: dark)" in css
    assert ':root:not([data-theme="light"])' in css
    assert ':root[data-theme="dark"]' in css
