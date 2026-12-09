from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from .models import (
    Specialization, Department, Doctor, Patient, DoctorSchedule,
    ScheduleException, Appointment, AppointmentHistory,
    Payment, Notification, Review, ContactMessage, Article, McuPackage, News,
    Partner, FooterLink, FooterSection, FooterSetting, HomeArticleFeature
)

@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["name", "floor_number", "phone"]
    search_fields = ["name"]

@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ["full_name", "department", "specialization", "is_active"]
    list_filter = ["department", "specialization", "is_active"]
    search_fields = ["full_name", "title", "department__name"]

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ["full_name", "phone", "email", "date_of_birth"]
    search_fields = ["full_name", "phone", "national_id"]

@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = ["doctor", "day_of_week", "start_time", "end_time", "is_active"]
    list_filter = ["day_of_week", "is_active"]

@admin.register(ScheduleException)
class ScheduleExceptionAdmin(admin.ModelAdmin):
    list_display = ["doctor", "exception_date", "is_available"]

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ["patient_display", "doctor", "appointment_date", "status", "booked_at"]
    list_filter = ["status", "type"]
    search_fields = ["patient__full_name", "full_name", "phone"]
    exclude = ["ktp_photo"]
    readonly_fields = ["ktp_photo_link"]

    @admin.display(description="Foto KTP")
    def ktp_photo_link(self, obj):
        if not obj or not obj.pk or not obj.ktp_photo:
            return "-"
        return format_html(
            '<a href="{}" target="_blank" rel="noopener">Lihat foto KTP (khusus staf)</a>',
            reverse("backend_appointment_ktp", args=[obj.pk]),
        )

    def patient_display(self, obj):
        return obj.patient.full_name if obj.patient else obj.full_name
    patient_display.short_description = "Patient"

@admin.register(AppointmentHistory)
class AppointmentHistoryAdmin(admin.ModelAdmin):
    list_display = ["appointment", "old_status", "new_status", "changed_by", "changed_at"]



@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["appointment", "amount", "payment_method", "status", "paid_at"]
    list_filter = ["status", "payment_method"]

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["patient", "type", "channel", "is_read", "sent_at"]
    list_filter = ["is_read", "type", "channel"]

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["patient", "doctor", "rating", "is_published", "created_at"]
    list_filter = ["rating", "is_published"]

@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ["title", "is_published", "created_at"]
    list_filter = ["is_published"]
    search_fields = ["title", "content"]
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ["is_published"]

@admin.register(McuPackage)
class McuPackageAdmin(admin.ModelAdmin):
    list_display = ["title", "price_label", "order", "is_featured", "is_published", "created_at"]
    list_filter = ["is_featured", "is_published"]
    search_fields = ["title", "content", "checklist"]
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ["order", "is_featured", "is_published"]

@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "order", "is_featured", "is_active", "created_at"]
    list_filter = ["category", "is_featured", "is_active"]
    search_fields = ["name", "description"]
    list_editable = ["order", "is_featured", "is_active"]


class FooterLinkInline(admin.TabularInline):
    model = FooterLink
    extra = 1
    fields = ["label", "url", "icon", "order", "is_active", "open_new_tab"]


@admin.register(FooterSetting)
class FooterSettingAdmin(admin.ModelAdmin):
    list_display = ["site_name", "hospital_code", "show_dashboard_link", "updated_at"]

    def has_add_permission(self, request):
        return not FooterSetting.objects.exists()


@admin.register(FooterSection)
class FooterSectionAdmin(admin.ModelAdmin):
    list_display = ["title", "section_type", "order", "is_active"]
    list_filter = ["section_type", "is_active"]
    list_editable = ["order", "is_active"]
    inlines = [FooterLinkInline]


@admin.register(FooterLink)
class FooterLinkAdmin(admin.ModelAdmin):
    list_display = ["label", "section", "url", "icon", "order", "is_active", "open_new_tab"]
    list_filter = ["section", "is_active", "open_new_tab"]
    search_fields = ["label", "url", "icon"]
    list_editable = ["order", "is_active", "open_new_tab"]

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ["title", "is_published", "created_at"]
    list_filter = ["is_published"]
    search_fields = ["title", "content"]
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ["is_published"]


@admin.register(HomeArticleFeature)
class HomeArticleFeatureAdmin(admin.ModelAdmin):
    list_display = ["article", "kicker", "is_active", "updated_at"]

    def has_add_permission(self, request):
        return not HomeArticleFeature.objects.exists()

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["full_name", "subject", "email", "is_resolved", "created_at"]
    list_filter = ["is_resolved"]
    search_fields = ["full_name", "email", "subject"]
