"""
Admin configuration for tasks app.
"""

from django.contrib import admin
from .models import TaskLog


@admin.register(TaskLog)
class TaskLogAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'task_type', 'status', 'progress',
        'created_by', 'created_at', 'duration_seconds'
    ]
    list_filter = ['task_type', 'status', 'created_at']
    search_fields = ['name', 'task_id']
    readonly_fields = [
        'task_id', 'created_at', 'updated_at',
        'started_at', 'completed_at', 'duration_seconds',
        'error_traceback',
    ]
