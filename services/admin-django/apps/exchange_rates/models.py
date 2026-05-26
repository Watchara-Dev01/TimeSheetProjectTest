import uuid
from django.db import models


class ExchangeRate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    from_currency = models.CharField(max_length=3)
    to_currency = models.CharField(max_length=3)
    rate = models.DecimalField(max_digits=20, decimal_places=10)
    effective_date = models.DateField()
    source = models.CharField(max_length=50, default="admin_manual")

    class Meta:
        db_table = "exchange_rates"
        managed = False
        unique_together = [("from_currency", "to_currency", "effective_date")]

    def __str__(self) -> str:
        return f"{self.from_currency}/{self.to_currency} = {self.rate} ({self.effective_date})"
