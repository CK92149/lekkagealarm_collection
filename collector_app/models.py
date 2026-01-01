import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Integration(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='integrations')
    name = models.CharField(max_length=255, blank=True)
    token = models.CharField(max_length=128, unique=True, db_index=True)
    paired_at = models.DateTimeField(auto_now_add=True)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ['-paired_at']

    def __str__(self):
        return self.name or f"Integration {self.id}"

    @staticmethod
    def generate_token() -> str:
        return secrets.token_hex(20)


class Device(models.Model):
    integration = models.ForeignKey(Integration, on_delete=models.CASCADE, related_name='devices')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='devices')
    identifier = models.CharField(max_length=255)
    label = models.CharField(max_length=255, blank=True)
    enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_event_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('integration', 'identifier')
        ordering = ['label', 'identifier']

    def __str__(self):
        return self.label or self.identifier


class Event(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='events')
    timestamp = models.DateTimeField(default=timezone.now)
    state = models.CharField(max_length=64)
    data = models.JSONField(blank=True, null=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp']),
            models.Index(fields=['device', 'timestamp']),
        ]

    def __str__(self):
        return f"{self.device} - {self.state} @ {self.timestamp.isoformat()}"


class PairingCode(models.Model):
    code = models.CharField(max_length=32, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='pairing_codes')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.code

    @staticmethod
    def generate_code(length: int = 8) -> str:
        alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        return ''.join(secrets.choice(alphabet) for _ in range(length))

    @classmethod
    def create_for_user(cls, user, lifetime_minutes: int = 60):
        expires_at = timezone.now() + timedelta(minutes=lifetime_minutes)
        code = cls.generate_code()
        while cls.objects.filter(code=code).exists():
            code = cls.generate_code()
        return cls.objects.create(user=user, code=code, expires_at=expires_at)

    def is_valid(self) -> bool:
        return self.used_at is None and self.expires_at >= timezone.now()
