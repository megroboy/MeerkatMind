#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import secrets
import sys
from pathlib import Path


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'meerkatmind.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    # Bootstrap a persistent key only for local management commands.
    if not os.environ.get('DJANGO_SECRET_KEY'):
        key_file = Path(__file__).resolve().with_name('.django-secret-key')
        if not key_file.exists():
            try:
                with open(key_file, 'x', encoding='ascii', opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
                    stream.write(secrets.token_urlsafe(64))
            except FileExistsError:
                pass

    args = sys.argv.copy()
    if args[1:2] == ['runserver'] and not {'--nostatic', '--insecure'}.intersection(args):
        # Serve development assets on loopback without enabling Django debug pages.
        address = next((arg for arg in args[2:] if not arg.startswith('-')), '')
        if not address or address.isdecimal() or address.startswith(('127.0.0.1:', '[::1]:', 'localhost:')):
            args.append('--insecure')
    execute_from_command_line(args)


if __name__ == '__main__':
    main()
