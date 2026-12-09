"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.http import Http404
from django.urls import include, path, re_path

admin.site.site_header = "Backend RS Gunung Maria Tomohon"
admin.site.site_title = "Admin Portal RS Gunung Maria"
admin.site.index_title = "Selamat Datang di Sistem Manajemen Rumah Sakit"

urlpatterns = [
    path('admin/', admin.site.urls),
    path("", include("hospital.urls")),
]

# File upload (/media/) HANYA disajikan oleh Django saat DEBUG=True (pengembangan lokal).
# Di produksi, web server boleh menyajikan /media/ untuk gambar publik (berita, dokter, slide, dll.),
# tetapi /media/ktp_photos/ WAJIB diblokir; foto KTP hanya bisa dilihat staf lewat
# /dashboard/appointments/<id>/ktp/ (lihat hospital.views.backend_appointment_ktp).
if settings.DEBUG:
    def _ktp_media_blocked(request, path=""):
        raise Http404("Foto KTP tidak disajikan secara publik.")

    urlpatterns += [
        re_path(r"^%sktp_photos/(?P<path>.*)$" % settings.MEDIA_URL.lstrip("/"), _ktp_media_blocked),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
