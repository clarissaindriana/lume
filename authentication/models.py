# models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class Profile(models.Model):
    ROLE_CHOICES = [
        ('user', 'User'),
        ('seller', 'Seller'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    display_name = models.CharField(max_length=255, null=True, blank=True)

class OTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)
    
    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=5)
    
    def __str__(self):
        return f"{self.user.username} - {self.otp_code}"


class BankCard(models.Model):
    BANK_CHOICES = [
        ('bca', 'Bank Central Asia (BCA)'),
        ('mandiri', 'Bank Mandiri'),
        ('bni', 'Bank Negara Indonesia (BNI)'),
        ('bri', 'Bank Rakyat Indonesia (BRI)'),
        ('btn', 'Bank Tabungan Negara (BTN)'),
        ('cimb', 'CIMB Niaga'),
        ('other', 'Other Bank')
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='bank_card')
    card_holder_name = models.CharField(max_length=100)
    card_number = models.CharField(max_length=16, unique=True)
    bank = models.CharField(max_length=20, choices=BANK_CHOICES)
    expiry_date = models.DateField()
    cvv = models.CharField(max_length=4)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.card_holder_name} - {self.bank} Card"

    def mask_card_number(self):
        """
        Mask the card number for display purposes
        """
        return f"**** **** **** {self.card_number[-4:]}"



