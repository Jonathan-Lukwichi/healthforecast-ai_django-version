"""
Custom permissions for HealthForecast AI.
"""

from rest_framework import permissions


class IsAdminRole(permissions.BasePermission):
    """
    Permission that only allows users with admin role.
    """
    message = "Admin access required."

    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'admin'
        )


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Permission that allows read access to all authenticated users,
    but write access only to admins.
    """
    message = "Admin access required for write operations."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Allow read-only methods for all authenticated users
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write operations require admin role
        return request.user.role == 'admin'


class CanUploadData(permissions.BasePermission):
    """
    Permission that allows data upload operations.
    """
    message = "Data upload permission required."

    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.can_upload_data
        )


class CanTrainModels(permissions.BasePermission):
    """
    Permission that allows model training operations.
    """
    message = "Model training permission required."

    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.can_train_models
        )
