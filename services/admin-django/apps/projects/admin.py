"""Django Admin configuration for Projects, SOW, BillingRate with CSV import."""

from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from .models import Project, SOW, BillingRate


class ProjectResource(resources.ModelResource):
    class Meta:
        model = Project
        import_id_fields = ["code"]
        fields = ("code", "name", "client_name", "primary_pm_user_id", "status")


class SOWResource(resources.ModelResource):
    class Meta:
        model = SOW
        fields = ("id", "project", "version", "total_budget_hours", "start_date", "end_date", "currency", "status", "categories")


class BillingRateResource(resources.ModelResource):
    class Meta:
        model = BillingRate
        fields = ("id", "user_id", "project", "hourly_rate", "currency", "effective_from", "effective_to", "role_label")


@admin.register(Project)
class ProjectAdmin(ImportExportModelAdmin):
    resource_class = ProjectResource
    list_display = ("code", "name", "client_name", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("code", "name", "client_name")


@admin.register(SOW)
class SOWAdmin(ImportExportModelAdmin):
    resource_class = SOWResource
    list_display = ("project", "version", "total_budget_hours", "currency", "status", "start_date", "end_date")
    list_filter = ("status", "currency")
    search_fields = ("project__code", "project__name")


@admin.register(BillingRate)
class BillingRateAdmin(ImportExportModelAdmin):
    resource_class = BillingRateResource
    list_display = ("project", "user_id", "hourly_rate", "currency", "effective_from", "effective_to")
    list_filter = ("currency",)
