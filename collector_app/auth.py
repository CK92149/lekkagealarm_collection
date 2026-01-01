from typing import Optional, Tuple

from django.contrib.auth.models import AnonymousUser
from django.utils.translation import gettext_lazy as _
from rest_framework import authentication, exceptions

from .models import Integration


class IntegrationTokenAuthentication(authentication.BaseAuthentication):
    keyword = 'Token'

    def authenticate(self, request) -> Optional[Tuple[object, Integration]]:
        auth_header = authentication.get_authorization_header(request).split()
        if not auth_header:
            return None
        if auth_header[0].decode().lower() != self.keyword.lower():
            return None
        if len(auth_header) != 2:
            raise exceptions.AuthenticationFailed(_('Invalid token header. Expected "Token <token>".'))
        key = auth_header[1].decode()
        try:
            integration = Integration.objects.select_related('user').get(token=key)
        except Integration.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed(_('Invalid token.')) from exc
        if not integration.enabled:
            raise exceptions.AuthenticationFailed(_('Integration disabled.'))
        if not integration.user.is_active:
            raise exceptions.AuthenticationFailed(_('User inactive or deleted.'))
        request.integration = integration
        return integration.user, integration

    def authenticate_header(self, request):
        return self.keyword


class OptionalIntegrationTokenAuthentication(IntegrationTokenAuthentication):
    def authenticate(self, request):
        try:
            return super().authenticate(request)
        except exceptions.AuthenticationFailed:
            return None

    def authenticate_header(self, request):
        return self.keyword
