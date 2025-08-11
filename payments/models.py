from django.db import models
from django.conf import settings


class Payment(models.Model):
	user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments')
	amount_cents = models.PositiveIntegerField()
	currency = models.CharField(max_length=10, default='USD')
	provider = models.CharField(max_length=50)
	provider_ref = models.CharField(max_length=255, blank=True)
	status = models.CharField(max_length=30, default='pending')
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def __str__(self):
		return f"Payment {self.id} {self.amount_cents/100:.2f} {self.currency}"
