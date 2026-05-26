"""URL configuration for TimeCanvas Admin."""

from django.contrib import admin
from django.urls import path

admin.site.site_header = "TimeCanvas Admin"
admin.site.site_title = "TimeCanvas"
admin.site.index_title = "Master Data Management"

urlpatterns = [
    path("admin/", admin.site.urls),
]
