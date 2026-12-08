from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from usuarios.views import login_view, logout_view, registrar_usuario

app_name = 'reportes'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('registrar/', registrar_usuario, name='registrar'),
    path('pacientes/', include('pacientes.urls')),
    path('odontograma/', include('odontograma.urls')),
    path('facturacion/', include('facturacion.urls')),
    path('usuarios/', include('usuarios.urls')),
    path('reportes/', include('reportes.urls')),
]