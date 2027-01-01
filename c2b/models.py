from django.db import models

class Payment(models.Model):
    receipt = models.CharField(max_length=40, unique=True)
    reference = models.CharField(max_length=64)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    shortcode = models.CharField(max_length=7)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
