from django.contrib.auth.decorators import user_passes_test


def can_manage_office(user):
    return user.is_authenticated and (user.is_staff or user.is_office_manager)


office_manager_required = user_passes_test(can_manage_office)
