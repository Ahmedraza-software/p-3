from django.contrib.auth.models import AbstractUser
from django.db import models

# ---------- User Model ----------
class User(AbstractUser):
    ROLE_CHOICES = (
        ("admin", "Admin"),
        ("user", "User"),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="user")

    def __str__(self):
        return f"{self.username} ({self.role})"


# ---------- Group Model ----------
class Group(models.Model):
    name = models.CharField(max_length=255, unique=True)
    members = models.ManyToManyField(User, related_name="custom_groups", blank=True)

    def __str__(self):
        return self.name 


# ---------- Group Sales Record ----------
class GroupSalesRecord(models.Model):
    group = models.ForeignKey(
        Group, on_delete=models.CASCADE, related_name="sales", null=True, blank=True
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="sales"
    )
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    call_center = models.CharField(max_length=255, blank=True, null=True)
    disposition = models.CharField(max_length=255, blank=True, null=True)
    verifier = models.CharField(max_length=255, blank=True, null=True)
    compliance_manager = models.CharField(max_length=255, blank=True, null=True)
    date_time = models.DateTimeField(blank=True, null=True)
    sale = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username if self.user else self.phone} - {self.sale} ({self.group.name if self.group else 'No Group'})"
