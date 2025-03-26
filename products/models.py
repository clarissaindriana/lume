import uuid
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Avg  

class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE) 
    product_name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    product_image = models.URLField(blank=True, null=True)
    brand = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.product_name
    
    @property
    def average_rating(self):
        avg = self.ratings.aggregate(average=Avg('score'))['average']
        return round(avg, 1) if avg is not None else 0
    
    @property
    def total_ratings(self):
        return self.ratings.count()