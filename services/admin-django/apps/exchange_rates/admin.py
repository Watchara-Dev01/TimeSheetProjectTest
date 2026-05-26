from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from .models import ExchangeRate


class ExchangeRateResource(resources.ModelResource):
    class Meta:
        model = ExchangeRate
        import_id_fields = ["from_currency", "to_currency", "effective_date"]
        fields = ("from_currency", "to_currency", "rate", "effective_date", "source")


@admin.register(ExchangeRate)
class ExchangeRateAdmin(ImportExportModelAdmin):
    resource_class = ExchangeRateResource
    list_display = ("from_currency", "to_currency", "rate", "effective_date", "source")
    list_filter = ("from_currency", "to_currency")
    search_fields = ("from_currency", "to_currency")
