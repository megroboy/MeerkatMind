from django.contrib import admin
from django.urls import path, include
from django.templatetags.static import static
from django.views.generic import RedirectView
from django.views.i18n import JavaScriptCatalog, set_language

urlpatterns = [
    path('language/', set_language, name='set_language'),
    path('translations.js', JavaScriptCatalog.as_view(), name='js-catalog'),
    path('favicon.ico', RedirectView.as_view(url=static('images/favicon.png'))),
    path('admin/', admin.site.urls),
    path('', include('meerkat_site.urls')),
    path('calendar/', include('meerkat_calendar.urls'))
]
