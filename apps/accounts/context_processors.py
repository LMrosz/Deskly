from .decorators import can_manage_office


def permissions(request):
    return {"can_manage_office": can_manage_office(request.user)}
