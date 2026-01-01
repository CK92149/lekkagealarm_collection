import csv
from datetime import datetime
import json
import secrets

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .auth import IntegrationTokenAuthentication
from .models import Device, Event, Integration, PairingCode


def parse_timestamp(value):
    if not value:
        return timezone.now()
    if isinstance(value, datetime):
        ts = value
    else:
        try:
            ts = datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return timezone.now()
    if timezone.is_naive(ts):
        ts = timezone.make_aware(ts, timezone=timezone.utc)
    return ts


class PairIntegrationView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        code = request.data.get('code')
        name = request.data.get('device_name') or ''
        if not code:
            return Response({'success': False, 'error': 'Pairing code required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            pairing = PairingCode.objects.select_related('user').get(code=code)
        except PairingCode.DoesNotExist:
            return Response({'success': False, 'error': 'Invalid pairing code.'}, status=status.HTTP_404_NOT_FOUND)
        if not pairing.is_valid():
            return Response({'success': False, 'error': 'Pairing code expired or used.'}, status=status.HTTP_400_BAD_REQUEST)
        token = Integration.generate_token()
        integration = Integration.objects.create(user=pairing.user, name=name, token=token)
        pairing.used_at = timezone.now()
        pairing.save(update_fields=['used_at'])
        return Response({'success': True, 'token': integration.token, 'integration_id': integration.id})


class EventIngestView(APIView):
    authentication_classes = [IntegrationTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        integration: Integration = request.integration
        payload = request.data or {}
        identifier = payload.get('device_id') or payload.get('sensor_id')
        state = payload.get('state')
        data = payload.get('data')
        timestamp_value = parse_timestamp(payload.get('timestamp'))

        if not identifier or not state:
            return Response({'success': False, 'error': 'device_id and state are required.'}, status=status.HTTP_400_BAD_REQUEST)

        device, created = Device.objects.get_or_create(
            integration=integration,
            user=integration.user,
            identifier=identifier,
            defaults={'label': identifier},
        )
        device.last_event_at = timestamp_value
        device.save(update_fields=['last_event_at'])

        Event.objects.create(device=device, state=state, timestamp=timestamp_value, data=data)
        return Response({'success': True, 'created_device': created})


class HeartbeatView(APIView):
    authentication_classes = [IntegrationTokenAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        integration: Integration = request.integration
        integration.last_heartbeat = timezone.now()
        integration.save(update_fields=['last_heartbeat'])
        return Response({'success': True, 'integration_id': integration.id})


class DevicesListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        devices = Device.objects.filter(user=request.user).select_related('integration')
        data = [
            {
                'id': device.id,
                'label': device.label,
                'identifier': device.identifier,
                'enabled': device.enabled,
                'integration': device.integration.name or f"Integration {device.integration_id}",
                'last_event_at': device.last_event_at,
            }
            for device in devices
        ]
        return Response({'results': data})


class EventsListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        events = Event.objects.filter(device__user=request.user).select_related('device')[:500]
        data = [
            {
                'id': event.id,
                'device': str(event.device),
                'state': event.state,
                'timestamp': event.timestamp,
                'data': event.data,
            }
            for event in events
        ]
        return Response({'results': data})


@login_required
def dashboard(request):
    events = (
        Event.objects.filter(device__user=request.user)
        .select_related('device')
        .order_by('-timestamp')[:200]
    )
    devices = Device.objects.filter(user=request.user)
    return render(request, 'dashboard.html', {'events': events, 'devices': devices})


@login_required
def devices(request):
    devices_qs = Device.objects.filter(user=request.user).select_related('integration')
    integrations = Integration.objects.filter(user=request.user)
    active_codes = PairingCode.objects.filter(user=request.user, used_at__isnull=True, expires_at__gte=timezone.now())

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_device':
            device = get_object_or_404(devices_qs, pk=request.POST.get('device_id'))
            device.label = request.POST.get('label', device.label)
            device.enabled = bool(request.POST.get('enabled'))
            device.save(update_fields=['label', 'enabled'])
            messages.success(request, 'Device updated successfully.')
            return redirect('devices')
        if action == 'toggle_device':
            device = get_object_or_404(devices_qs, pk=request.POST.get('device_id'))
            device.enabled = not device.enabled
            device.save(update_fields=['enabled'])
            messages.success(request, f"Device {'enabled' if device.enabled else 'disabled'}.")
            return redirect('devices')

    return render(
        request,
        'devices.html',
        {'devices': devices_qs, 'integrations': integrations, 'active_codes': active_codes},
    )


@login_required
def generate_pairing_code(request):
    if request.method != 'POST':
        return redirect('devices')
    code = PairingCode.create_for_user(request.user)
    messages.success(request, f'Pairing code generated: {code.code} (expires at {code.expires_at:%Y-%m-%d %H:%M UTC}).')
    return redirect('devices')


@login_required
def export_events(request):
    events = Event.objects.filter(device__user=request.user).select_related('device').order_by('-timestamp')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="events.csv"'
    writer = csv.writer(response)
    writer.writerow(['timestamp', 'device', 'state', 'data'])
    for event in events:
        writer.writerow([
            event.timestamp.isoformat(),
            event.device.label or event.device.identifier,
            event.state,
            json.dumps(event.data) if event.data is not None else '',
        ])
    return response
