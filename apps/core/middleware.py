from django.conf import settings
from django.utils import translation


class LanguageMiddleware:
    """Język interfejsu z ciasteczka; bez wyboru zawsze domyślny (polski).

    Celowo nie patrzymy na nagłówek Accept-Language przeglądarki – angielski
    włącza się tylko po świadomym wyborze w przełączniku.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
        if language not in dict(settings.LANGUAGES):
            language = settings.LANGUAGE_CODE
        translation.activate(language)
        request.LANGUAGE_CODE = language
        response = self.get_response(request)
        response.headers.setdefault("Content-Language", language)
        translation.deactivate()
        return response
