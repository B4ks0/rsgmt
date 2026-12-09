from datetime import date, timedelta, time

import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import AppointmentForm, BackendSlideForm, validate_image_upload
from .models import Appointment, Department, Doctor, DoctorSchedule, News, ScheduleException, Slide

# Saat DEBUG=False, settings mengaktifkan SECURE_SSL_REDIRECT; matikan untuk test client (HTTP).
NO_SSL_REDIRECT = override_settings(SECURE_SSL_REDIRECT=False)


class AppointmentFormTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Umum")
        self.other_department = Department.objects.create(name="Gigi")
        self.doctor = Doctor.objects.create(full_name="dr. Aktif", department=self.department)
        self.other_doctor = Doctor.objects.create(full_name="dr. Lain", department=self.other_department)
        tomorrow = date.today() + timedelta(days=1)
        self.valid_date = tomorrow
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=tomorrow.weekday(),
            start_time=time(8, 0),
            end_time=time(12, 0),
            is_active=True,
        )

    def form_data(self, **overrides):
        data = {
            "full_name": "Pasien QA",
            "national_id": "1234567890123456",
            "phone": "081234567890",
            "email": "qa@example.com",
            "is_new_patient": "True",
            "department": str(self.department.id),
            "doctor": str(self.doctor.id),
            "preferred_date": self.valid_date.isoformat(),
            "message": "Keluhan QA",
            "consent": "on",
        }
        data.update(overrides)
        return data

    def test_valid_appointment_form_accepts_matching_schedule(self):
        form = AppointmentForm(data=self.form_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_rejects_doctor_from_different_department(self):
        form = AppointmentForm(data=self.form_data(doctor=str(self.other_doctor.id)))

        self.assertFalse(form.is_valid())
        self.assertIn("doctor", form.errors)

    def test_rejects_date_outside_doctor_schedule(self):
        unscheduled_date = self.valid_date + timedelta(days=1)
        form = AppointmentForm(data=self.form_data(preferred_date=unscheduled_date.isoformat()))

        self.assertFalse(form.is_valid())
        self.assertIn("preferred_date", form.errors)

    def test_rejects_unavailable_schedule_exception(self):
        ScheduleException.objects.create(
            doctor=self.doctor,
            exception_date=self.valid_date,
            is_available=False,
        )

        form = AppointmentForm(data=self.form_data())

        self.assertFalse(form.is_valid())
        self.assertIn("preferred_date", form.errors)


@NO_SSL_REDIRECT
class DoctorAvailabilityApiTests(TestCase):
    def test_malformed_doctor_id_returns_json_error(self):
        response = self.client.get(
            reverse("get_doctor_available_dates"),
            {"doctor_id": "not-a-uuid"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], False)


@NO_SSL_REDIRECT
class AppointmentPrivacyTests(AppointmentFormTests):
    """NIK harus tepat 16 angka, persetujuan data wajib, dan foto KTP tidak ada di form publik."""

    def test_accepts_exactly_16_digit_nik(self):
        form = AppointmentForm(data=self.form_data(national_id="1234567890123456"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["national_id"], "1234567890123456")

    def test_rejects_nik_that_is_not_16_digits(self):
        for bad in ["123456789012345", "12345678901234567", "12345678901234AB", "1234-5678-9012-3456", ""]:
            with self.subTest(nik=bad):
                form = AppointmentForm(data=self.form_data(national_id=bad))
                self.assertFalse(form.is_valid())
                self.assertIn("national_id", form.errors)

    def test_consent_checkbox_is_required(self):
        data = self.form_data()
        data.pop("consent")
        form = AppointmentForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("consent", form.errors)

    def test_public_form_does_not_offer_ktp_upload(self):
        self.assertNotIn("ktp_photo", AppointmentForm().fields)

    def test_public_view_rejects_submission_without_consent(self):
        data = self.form_data()
        data.pop("consent")
        response = self.client.post(reverse("appointment_create"), data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 0)


def _image_bytes(fmt, size=(10, 10)):
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, format=fmt)
    return buf.getvalue()


class ImageUploadValidationTests(TestCase):
    def _slide_form(self, upload):
        return BackendSlideForm(data={"order": 0, "is_active": "on"}, files={"image": upload})

    def test_accepts_small_png_and_jpg(self):
        for name, fmt, ctype in [("a.png", "PNG", "image/png"), ("a.jpg", "JPEG", "image/jpeg")]:
            with self.subTest(name=name):
                form = self._slide_form(SimpleUploadedFile(name, _image_bytes(fmt), content_type=ctype))
                self.assertTrue(form.is_valid(), form.errors)

    def test_rejects_other_formats(self):
        form = self._slide_form(SimpleUploadedFile("a.gif", _image_bytes("GIF"), content_type="image/gif"))
        self.assertFalse(form.is_valid())
        self.assertIn("image", form.errors)

    def test_rejects_gif_content_with_png_extension(self):
        form = self._slide_form(SimpleUploadedFile("a.png", _image_bytes("GIF"), content_type="image/png"))
        self.assertFalse(form.is_valid())

    def test_rejects_files_larger_than_2mb(self):
        big = SimpleUploadedFile("big.png", b"0" * (2 * 1024 * 1024 + 1), content_type="image/png")
        with self.assertRaises(Exception):
            validate_image_upload(big)


DASHBOARD_URLS = [
    ("backend_dashboard", []),
    ("backend_patient_list", []),
    ("backend_doctor_list", []),
    ("backend_payment_list", []),
    ("backend_queue_list", []),
    ("backend_news_list", []),
    ("backend_article_list", []),
    ("backend_contact_list", []),
    ("backend_department_list", []),
    ("backend_facility_list", []),
    ("backend_slide_list", []),
    ("backend_footer_list", []),
    ("backend_appointment_add", []),
    ("backend_appointment_ktp", ["00000000-0000-0000-0000-000000000000"]),
]


@NO_SSL_REDIRECT
class DashboardAccessTests(TestCase):
    def test_dashboard_pages_redirect_anonymous_users_to_login(self):
        login_url = reverse("backend_login")
        for name, args in DASHBOARD_URLS:
            with self.subTest(url=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response["Location"].startswith(login_url), response["Location"])

    def test_dashboard_pages_redirect_non_staff_users(self):
        user = get_user_model().objects.create_user("pasien", password="x-Not-Staff-123")
        self.client.force_login(user)
        for name, args in DASHBOARD_URLS:
            with self.subTest(url=name):
                response = self.client.get(reverse(name, args=args))
                self.assertEqual(response.status_code, 302)

    def test_login_page_is_public(self):
        self.assertEqual(self.client.get(reverse("backend_login")).status_code, 200)

    def test_delete_and_status_endpoints_reject_get(self):
        staff = get_user_model().objects.create_user("staf", password="x-Staff-123", is_staff=True)
        self.client.force_login(staff)
        uid = "00000000-0000-0000-0000-000000000000"
        for name, args in [
            ("backend_appointment_delete", [uid]),
            ("backend_update_status", [uid]),
            ("backend_queue_assign", [uid]),
            ("backend_doctor_delete", [uid]),
            ("backend_news_delete", [1]),
            ("backend_department_delete", [1]),
            ("backend_slide_delete", [1]),
        ]:
            with self.subTest(url=name):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 405)


@NO_SSL_REDIRECT
class KtpPhotoAccessTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.appt = Appointment.objects.create(full_name="Dummy", national_id="1234567890123456")
        self.appt.ktp_photo.save("dummy.png", SimpleUploadedFile("dummy.png", _image_bytes("PNG")))
        self.url = reverse("backend_appointment_ktp", args=[self.appt.pk])

    def test_anonymous_cannot_view_ktp(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_staff_can_view_ktp_without_caching(self):
        staff = get_user_model().objects.create_user("staf", password="x-Staff-123", is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertIn("no-store", response["Cache-Control"])
        response.close()


@NO_SSL_REDIRECT
class NewsDetailEscapingTests(TestCase):
    def test_news_content_is_escaped(self):
        news = News.objects.create(
            title="Uji XSS", slug="uji-xss", is_published=True,
            content="Paragraf <script>alert(1)</script>\nbaris dua",
        )
        response = self.client.get(reverse("news_detail", args=[news.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<script>alert(1)</script>", html=False)
        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")


@NO_SSL_REDIRECT
class QueueCheckPrivacyTests(TestCase):
    def test_partial_phone_number_returns_nothing(self):
        Appointment.objects.create(full_name="Dummy", phone="081234567890", status="requested")
        response = self.client.get(reverse("queue_check"), {"phone": "08"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["result"], [])
        self.assertNotContains(response, "Dummy")


@NO_SSL_REDIRECT
class LogoutTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user("staf", password="x-Staff-123", is_staff=True)
        self.client.force_login(self.staff)

    def test_logout_rejects_get_and_keeps_session(self):
        response = self.client.get(reverse("backend_logout"))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.client.get(reverse("backend_dashboard")).status_code, 200)

    def test_logout_via_post_ends_session(self):
        response = self.client.post(reverse("backend_logout"))
        self.assertRedirects(response, reverse("backend_login"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("backend_dashboard")).status_code, 302)

    def test_dashboard_logout_is_a_csrf_protected_form(self):
        html = self.client.get(reverse("backend_dashboard")).content.decode()
        self.assertIn('action="%s"' % reverse("backend_logout"), html)
        self.assertIn("csrfmiddlewaretoken", html)
        self.assertNotIn('href="%s"' % reverse("backend_logout"), html)


@NO_SSL_REDIRECT
class SlideDownloadTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.addCleanup(self.override.disable)
        staff = get_user_model().objects.create_user("staf", password="x-Staff-123", is_staff=True)
        self.client.force_login(staff)

    def _download(self, slide):
        return self.client.get(reverse("backend_slide_download", args=[slide.pk]))

    def test_downloads_uploaded_slide_image(self):
        slide = Slide.objects.create(order=0)
        slide.image.save("banner.png", SimpleUploadedFile("banner.png", _image_bytes("PNG")))
        response = self._download(slide)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertIn("attachment", response["Content-Disposition"])
        response.close()

    def test_rejects_external_url(self):
        slide = Slide.objects.create(order=0, image_url="http://169.254.169.254/latest/meta-data/")
        self.assertEqual(self._download(slide).status_code, 404)

    def test_rejects_files_outside_slides_storage(self):
        for name in ["news/other.png", "slides/../../outside.png", "/etc/passwd"]:
            with self.subTest(name=name):
                slide = Slide.objects.create(order=0)
                Slide.objects.filter(pk=slide.pk).update(image=name)
                slide.refresh_from_db()
                self.assertEqual(self._download(slide).status_code, 404)
