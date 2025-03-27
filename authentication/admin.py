from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model
from authentication.models import Profile, OTP, BankCard

User = get_user_model()

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'role', 'display_name')
    list_filter = ('role',)
    search_fields = ('user__username', 'phone_number', 'display_name')
