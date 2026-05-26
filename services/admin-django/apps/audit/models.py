"""Read-only Audit Log model — maps to immutable audit_logs table."""

import uuid
from django.db import models


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    occurred_at = models.DateTimeField()
    actor_user_id = models.UUIDField(null=True, blank=True)
    actor_kind = models.CharField(max_length=20)
    event_type = models.CharField(max_length=100)
    target_kind = models.CharField(max_length=50)
    target_id = models.UUIDField()
    previous_state = models.JSONField(null=True, blank=True)
    new_state = models.JSONField(null=True, blank=True)
    correlation_id = models.CharField(max_length=100)
    extra = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "audit_logs"
        managed = False  # Immutable — no Django migrations
        ordering = ["-occurred_at"]

    def __str__(self) -> str:
        return f"{self.event_type} on {self.target_kind}:{self.target_id}"
