from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone


class Coupon(models.Model):
    PERCENTAGE = 'percentage'
    FIXED = 'fixed'
    DISCOUNT_TYPE_CHOICES = [
        (PERCENTAGE, 'Percentage (%)'),
        (FIXED, 'Fixed amount (NPR)'),
    ]

    code = models.CharField(max_length=50, unique=True, db_index=True)
    description = models.CharField(
        max_length=255, blank=True,
        help_text="Internal note about this coupon (not shown to customers).",
    )
    discount_type = models.CharField(
        max_length=20, choices=DISCOUNT_TYPE_CHOICES, default=PERCENTAGE,
    )
    discount_value = models.DecimalField(
        max_digits=10, decimal_places=2,
        help_text="Percentage value (e.g. 10 for 10% off) or fixed NPR amount.",
    )
    minimum_order_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        help_text="Minimum cart subtotal required to apply this coupon.",
    )
    maximum_discount_amount = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Cap on discount for percentage coupons (e.g. max NPR 500 off). Leave blank for no cap.",
    )
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(
        null=True, blank=True,
        help_text="Leave blank for no expiry date.",
    )
    usage_limit = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Total redemptions allowed across all customers. Leave blank for unlimited.",
    )
    per_user_limit = models.PositiveIntegerField(
        default=1,
        help_text="Maximum redemptions per customer. Set to 0 for unlimited.",
    )
    used_count = models.PositiveIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.upper().strip()
        super().save(*args, **kwargs)

    def calculate_discount(self, subtotal):
        subtotal = Decimal(str(subtotal))
        if self.discount_type == self.PERCENTAGE:
            discount = subtotal * (self.discount_value / Decimal('100'))
            if self.maximum_discount_amount:
                discount = min(discount, self.maximum_discount_amount)
        else:
            discount = min(self.discount_value, subtotal)
        return max(discount, Decimal('0.00')).quantize(Decimal('0.01'))

    @property
    def discount_display(self):
        if self.discount_type == self.PERCENTAGE:
            cap = (
                f" (max NPR {self.maximum_discount_amount:.0f})"
                if self.maximum_discount_amount
                else ""
            )
            return f"{self.discount_value:.0f}% off{cap}"
        return f"NPR {self.discount_value:.0f} off"

    @property
    def is_expired(self):
        return self.valid_until is not None and self.valid_until < timezone.now()

    @property
    def is_fully_used(self):
        return self.usage_limit is not None and self.used_count >= self.usage_limit


class CouponUsage(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name='usages')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='coupon_usages',
    )
    order = models.OneToOneField(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='coupon_usage',
    )
    discount_applied = models.DecimalField(max_digits=12, decimal_places=2)
    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-used_at']

    def __str__(self):
        return f"{self.coupon.code} · {self.user} · {self.order}"
