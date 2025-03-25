import uuid
from django.db import models
from django.contrib.auth.models import User
from products.models import Product
from django.utils import timezone

class ReviewEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    time = models.DateTimeField(default=timezone.now)
    review_text = models.TextField()

    def __str__(self):
        return f"{self.user.username} - {self.product.nama}"
