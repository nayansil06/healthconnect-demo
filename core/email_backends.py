"""Django email backend for Brevo's transactional email HTTP API."""

import base64
import json
import os
from email.utils import parseaddr
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.exceptions import ImproperlyConfigured


BREVO_SEND_URL = 'https://api.brevo.com/v3/smtp/email'


class BrevoEmailBackend(BaseEmailBackend):
    """Send Django EmailMessage objects through Brevo's v3 HTTP API."""

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        self.api_key = os.getenv('BREVO_API_KEY', '')
        if not self.api_key:
            raise ImproperlyConfigured('BREVO_API_KEY must be set to use the Brevo email backend.')
        if not os.getenv('BREVO_SENDER_EMAIL', ''):
            raise ImproperlyConfigured('BREVO_SENDER_EMAIL must be set to use the Brevo email backend.')

    @staticmethod
    def _recipient(address):
        name, email = parseaddr(address)
        recipient = {'email': email or address}
        if name:
            recipient['name'] = name
        return recipient

    @staticmethod
    def _attachment(attachment):
        if hasattr(attachment, 'get_payload'):
            name = attachment.get_filename()
            content = attachment.get_payload(decode=True) or b''
        else:
            name, content, _content_type = attachment
        if not name:
            raise ValueError('Brevo attachments must have a filename.')
        if isinstance(content, str):
            content = content.encode('utf-8')
        return {'name': name, 'content': base64.b64encode(content).decode('ascii')}

    def _payload(self, message):
        from_address = message.from_email or settings.DEFAULT_FROM_EMAIL
        from_name, from_email = parseaddr(from_address)
        sender = {'email': from_email or from_address}
        sender_name = os.getenv('BREVO_SENDER_NAME', '') or from_name
        if sender_name:
            sender['name'] = sender_name

        payload = {
            'sender': sender,
            'to': [self._recipient(address) for address in message.to],
            'subject': message.subject,
        }
        if message.cc:
            payload['cc'] = [self._recipient(address) for address in message.cc]
        if message.bcc:
            payload['bcc'] = [self._recipient(address) for address in message.bcc]
        if message.reply_to:
            payload['replyTo'] = self._recipient(message.reply_to[0])

        text_content = message.body if message.content_subtype == 'plain' else None
        html_content = message.body if message.content_subtype == 'html' else None
        for alternative, mimetype in message.alternatives:
            if mimetype == 'text/html':
                html_content = alternative
            elif mimetype == 'text/plain':
                text_content = alternative
        if text_content is not None:
            payload['textContent'] = text_content
        if html_content is not None:
            payload['htmlContent'] = html_content
        if message.attachments:
            payload['attachment'] = [self._attachment(item) for item in message.attachments]
        return payload

    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages:
            if not message.recipients():
                continue
            try:
                request = Request(
                    BREVO_SEND_URL,
                    data=json.dumps(self._payload(message)).encode('utf-8'),
                    headers={
                        'api-key': self.api_key,
                        'accept': 'application/json',
                        'content-type': 'application/json',
                    },
                    method='POST',
                )
                with urlopen(request, timeout=20) as response:
                    if response.status not in (200, 201, 202):
                        raise RuntimeError(f'Brevo returned unexpected HTTP status {response.status}.')
            except (HTTPError, URLError, TimeoutError, RuntimeError, ValueError) as exc:
                if self.fail_silently:
                    continue
                if isinstance(exc, HTTPError):
                    detail = f'HTTP {exc.code}'
                elif isinstance(exc, URLError):
                    detail = 'network connection failed'
                else:
                    detail = str(exc)
                raise RuntimeError(f'Brevo email request failed: {detail}') from exc
            sent += 1
        return sent
