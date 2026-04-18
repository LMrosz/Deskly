from django.contrib.staticfiles import finders


def test_project_stylesheet_is_found():
    assert finders.find("css/deskly.css")
