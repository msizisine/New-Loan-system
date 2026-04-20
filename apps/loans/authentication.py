from django.contrib.auth.backends import ModelBackend
from django.conf import settings
from django.shortcuts import redirect


class StaffAuthBackend(ModelBackend):
    """
    Custom authentication backend that redirects staff users to the staff dashboard
    """
    
    def get_user_permissions(self, user_obj, obj=None):
        """
        Return a set of permission strings the user `user_obj` has from their
        `user_permissions`.
        """
        return super().get_user_permissions(user_obj, obj)
    
    def get_all_permissions(self, user_obj, obj=None):
        """
        Return a set of permission strings the user `user_obj` has, including both
        user permissions and group permissions.
        """
        return super().get_all_permissions(user_obj, obj)
    
    def has_perm(self, user_obj, perm, obj=None):
        """
        Return `True` if `user_obj` has the permission `perm`. `obj` is a model
        instance, and `perm` is a permission string in the format
        `"<app_label>.<permission_codename>"`. If `obj` is passed in, this method
        won't check for a permission for the model instance.
        """
        return super().has_perm(user_obj, perm, obj)
    
    def has_module_perms(self, user_obj, app_label):
        """
        Return `True` if `user_obj` has any permissions in the given app_label.
        """
        return super().has_module_perms(user_obj, app_label)
    
    def user_can_authenticate(self, user):
        """
        Reject users with is_active=False. Custom user models that don't have
        an "is_active" field are allowed.
        """
        return super().user_can_authenticate(user)
