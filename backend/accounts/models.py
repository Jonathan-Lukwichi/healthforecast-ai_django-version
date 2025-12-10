"""
User models for HealthForecast AI.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model with role-based access control.

    Roles:
    - admin: Full access - data upload, model training, all features
    - user: Read-only dashboard and forecast viewing
    """

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        USER = 'user', 'User'

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.USER,
        help_text="User role determining access level"
    )
    organization = models.CharField(
        max_length=255,
        blank=True,
        help_text="Organization or hospital name"
    )
    department = models.CharField(
        max_length=255,
        blank=True,
        help_text="Department within the organization"
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text="Contact phone number"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'
        ordering = ['-created_at']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def is_admin(self) -> bool:
        """Check if user has admin role."""
        return self.role == self.Role.ADMIN

    @property
    def can_upload_data(self) -> bool:
        """Check if user can upload datasets."""
        return self.is_admin

    @property
    def can_train_models(self) -> bool:
        """Check if user can train ML models."""
        return self.is_admin

    @property
    def can_manage_users(self) -> bool:
        """Check if user can manage other users."""
        return self.is_admin or self.is_superuser
