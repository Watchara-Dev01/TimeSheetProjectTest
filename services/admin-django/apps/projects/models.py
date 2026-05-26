"""Django models for master data — maps to same tables as Coordinator.

managed = True for tables Django owns (projects, sows, billing_rates).
"""

import uuid
from django.db import models


class Project(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    client_name = models.CharField(max_length=255)
    primary_pm_user_id = models.UUIDField()
    status = models.CharField(max_length=20, default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "projects"
        managed = False  # Alembic manages the schema

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"


class SOW(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, db_column="project_id")
    version = models.IntegerField()
    total_budget_hours = models.DecimalField(max_digits=10, decimal_places=2)
    start_date = models.DateField()
    end_date = models.DateField()
    currency = models.CharField(max_length=3)
    status = models.CharField(max_length=20, default="draft")
    categories = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sows"
        managed = False
        unique_together = [("project", "version")]

    def __str__(self) -> str:
        return f"SOW v{self.version} for {self.project}"


class BillingRate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user_id = models.UUIDField()
    project = models.ForeignKey(Project, on_delete=models.CASCADE, db_column="project_id")
    hourly_rate = models.DecimalField(max_digits=15, decimal_places=4)
    currency = models.CharField(max_length=3)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    role_label = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "billing_rates"
        managed = False

    def __str__(self) -> str:
        return f"{self.role_label or 'Rate'} — {self.hourly_rate} {self.currency}"
