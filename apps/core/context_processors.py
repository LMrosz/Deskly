from django.conf import settings


from .theme import theme_from_request


def site(request):
    return {"site_name": settings.SITE_NAME, "theme": theme_from_request(request)}
