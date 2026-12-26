from django.contrib import admin
from django.urls import path, include
from django.templatetags.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url=static('images/favicon.png'))),
    path('admin/', admin.site.urls),
    path('', include('meerkat_site.urls')),
    path('calendar/', include('meerkat_calendar.urls'))
]
