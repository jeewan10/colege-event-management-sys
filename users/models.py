import random
from datetime import timedelta

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "SUPER_USER")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)

    class Role(models.TextChoices):
        SUPER_USER = "SUPER_USER", "Super User"
        CLUB_ADMIN = "CLUB_ADMIN", "Club Admin"
        NORMAL_USER = "NORMAL_USER", "Normal User"

    class Department(models.TextChoices):
        COMPUTER_ENGINEERING = "CE", "Computer Engineering"
        ARCHITECTURE = "ARCH", "Architecture"
        CIVIL_ENGINEERING = "CIVIL", "Civil Engineering"
        ELECTRONICS = "ECA", "Electronics, Communication and Automation Engineering"
        BCA = "BCA", "BCA"
        BIT = "BIT", "BIT"

    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.NORMAL_USER
    )

    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=15)
    department = models.CharField(
        max_length=10,
        choices=Department.choices,
        null=True,
        blank=True,
    )
    semester = models.PositiveSmallIntegerField(null=True, blank=True)

    groups = models.ManyToManyField(
        "auth.Group",
        related_name="custom_user_set",
        blank=True,
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        related_name="custom_user_permissions_set",
        blank=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name", "phone_number", "department"]

    objects = UserManager()

    @property
    def is_club_admin(self):
        """Allows views to check `if user.is_club_admin` cleanly."""
        return self.role == self.Role.CLUB_ADMIN

    @is_club_admin.setter
    def is_club_admin(self, value):
        """Allows code like `user.is_club_admin = True` to alter the core role field."""
        if value:
            self.role = self.Role.CLUB_ADMIN
        elif self.role == self.Role.CLUB_ADMIN:
            self.role = self.Role.NORMAL_USER

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.SUPER_USER
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.email} ({self.full_name} - {self.get_role_display()})"


class RegistrationOTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="registration_otps")
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=25, default="REGISTER")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"OTP for {self.user.email}: {self.code}"

    @property
    def is_valid(self):
        return not self.used and timezone.now() <= self.expires_at

    @classmethod
    def create_for_user(cls, user, purpose="REGISTER"):
        code = f"{random.randint(100000, 999999)}"
        expires_at = timezone.now() + timedelta(minutes=15)
        return cls.objects.create(user=user, code=code, purpose=purpose, expires_at=expires_at)
