"""WSGI config for TimeCanvas Admin."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "timecanvas_admin.settings")
application = get_wsgi_application()
