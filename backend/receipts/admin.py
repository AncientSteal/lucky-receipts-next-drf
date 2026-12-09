from django.contrib import admin
from .models import Receipt
from django import forms
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import connection
from django.utils.functional import cached_property


class ApproximateCountPaginator(Paginator):
    @cached_property
    def count(self):
        if self.object_list.query.where:
            return super().count

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT reltuples::bigint FROM pg_class WHERE relname = %s",
                [self.object_list.model._meta.db_table]
            )
            row = cursor.fetchone()
            estimate = max(0, row[0]) if row else 0

        if estimate == 0:
            return super().count

        return estimate


class ReceiptAdminForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        reject_reason = cleaned_data.get('reject_reason')

        if status in ['rejected'] and not reject_reason:
            raise ValidationError({
                'reject_reason': "При переводе чека в статус ошибки необходимо обязательно указать причину отказа!"
            })

        return cleaned_data


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    form = ReceiptAdminForm
    paginator = ApproximateCountPaginator
    show_full_result_count = False
    list_select_related = ['user']
    list_display = ("id", "user", "amount", "status", "purchase_date", "registration_date", "reject_reason")
    list_filter = ("status", "purchase_date", "registration_date")
    search_fields = ("fn", "fd", "fp", "user__username")

    fieldsets = (
        ('Инфо о пользователе', {
            "fields": ("user",)
        }),
        ('Реквизиты чека', {
            "fields": ("fn", "fd", "fp", "purchase_date", "amount")
        }),
        ('Модерация', {
            "fields": ("status", "reject_reason")
        }),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
