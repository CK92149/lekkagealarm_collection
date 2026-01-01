from django.contrib import admin

from .models import Device, Event, Integration, PairingCode


@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'user', 'enabled', 'paired_at', 'last_heartbeat')
    search_fields = ('name', 'token', 'user__username')
    list_filter = ('enabled', 'paired_at')


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('id', 'label', 'identifier', 'integration', 'enabled', 'created_at', 'last_event_at')
    search_fields = ('label', 'identifier', 'integration__name', 'user__username')
    list_filter = ('enabled',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('id', 'device', 'state', 'timestamp')
    list_filter = ('state', 'timestamp')
    search_fields = ('device__label', 'device__identifier')
    ordering = ('-timestamp',)


@admin.register(PairingCode)
class PairingCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'user', 'created_at', 'expires_at', 'used_at')
    search_fields = ('code', 'user__username')
    list_filter = ('expires_at',)
