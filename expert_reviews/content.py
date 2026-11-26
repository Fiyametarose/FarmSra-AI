"""Offline display translations for explicitly provisioned local demo messages.

Canonical database text is never changed. Missing/stale/private demo metadata
falls back to the original message; this is not automatic user-text translation.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.utils.translation import get_language


@lru_cache(maxsize=2)
def _catalogue(path, modified, size):
    with Path(path).open(encoding='utf-8') as source:
        return json.load(source)


def _configured_catalogue():
    loopback = {'localhost','127.0.0.1','::1'}
    if (not settings.DEBUG or not getattr(settings,'LOCAL_DEMO_PRESENTATION',False)
            or not settings.ALLOWED_HOSTS or not set(settings.ALLOWED_HOSTS) <= loopback
            or urlsplit(settings.APP_BASE_URL).hostname not in loopback):
        return {}
    configured = getattr(settings,'LOCAL_DEMO_TRANSLATIONS_FILE','')
    if not configured:
        return {}
    try:
        path = Path(configured)
        stat = path.stat()
        if stat.st_size > 5_000_000:
            return {}
        return _catalogue(str(path),stat.st_mtime_ns,stat.st_size)
    except (OSError,ValueError,TypeError,AttributeError):
        return {}


def message_display(message, language=None):
    original = {'text':message.body, 'translated':False, 'original_language':None}
    try:
        row = _configured_catalogue().get('messages',{}).get(str(message.pk),{})
        if (row.get('sender_id') != str(message.sender_id)
                or row.get('referral_id') != str(message.referral_id)
                or row.get('canonical_sha256') != hashlib.sha256(message.body.encode('utf-8')).hexdigest()):
            return original
        language = str(language or get_language() or 'en').split('-')[0]
        text = row.get('translations',{}).get(language)
        if not isinstance(text,str) or not text.strip():
            return original
        return {'text':text, 'translated':text!=message.body, 'original_language':'en'}
    except (OSError,ValueError,TypeError,AttributeError):
        return original


def record_display(record, field, language=None):
    value = str(getattr(record,field,'') or '')
    original = {'text':value,'translated':False,'original_language':None}
    try:
        key=record._meta.label+':'+str(record.pk)
        row=_configured_catalogue().get('records',{}).get(key,{})
        if not row.get('identity') or any(str(getattr(record,k,None))!=v for k,v in row['identity'].items()):
            return original
        entry=row.get('fields',{}).get(field,{})
        if entry.get('canonical_sha256')!=hashlib.sha256(value.encode('utf-8')).hexdigest():
            return original
        language=str(language or get_language() or 'en').split('-')[0]
        text=entry.get('translations',{}).get(language)
        if not isinstance(text,str) or not text.strip():return original
        return {'text':text,'translated':text!=value,'original_language':'en'}
    except (OSError,ValueError,TypeError,AttributeError):
        return original
