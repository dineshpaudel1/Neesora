from django import forms

from .models import Coupon


class CouponManagementForm(forms.ModelForm):
    class Meta:
        model = Coupon
        fields = [
            'code', 'description', 'discount_type', 'discount_value',
            'minimum_order_amount', 'maximum_discount_amount',
            'is_active', 'valid_from', 'valid_until',
            'usage_limit', 'per_user_limit',
        ]
        widgets = {
            'valid_from': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
            ),
            'valid_until': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
            ),
            'description': forms.TextInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'admin-input')
        if self.instance.pk:
            if self.instance.valid_from:
                self.initial['valid_from'] = self.instance.valid_from.strftime('%Y-%m-%dT%H:%M')
            if self.instance.valid_until:
                self.initial['valid_until'] = self.instance.valid_until.strftime('%Y-%m-%dT%H:%M')

    def clean_code(self):
        return self.cleaned_data['code'].upper().strip()

    def clean_discount_value(self):
        value = self.cleaned_data.get('discount_value')
        discount_type = self.cleaned_data.get('discount_type')
        if value is None:
            return value
        if value <= 0:
            raise forms.ValidationError("Discount value must be greater than 0.")
        if discount_type == Coupon.PERCENTAGE and value > 100:
            raise forms.ValidationError("Percentage discount cannot exceed 100%.")
        return value

    def clean(self):
        cleaned = super().clean()
        valid_from = cleaned.get('valid_from')
        valid_until = cleaned.get('valid_until')
        if valid_from and valid_until and valid_until <= valid_from:
            self.add_error('valid_until', "Expiry date must be after the start date.")
        return cleaned
