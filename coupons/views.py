from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .services import CouponError, clear_session_coupon, set_session_coupon, validate_coupon


@require_POST
def apply_coupon(request):
    next_url = request.POST.get('next', '/checkout/')
    code = request.POST.get('coupon_code', '').strip()

    try:
        subtotal = Decimal(request.POST.get('subtotal', '0'))
    except InvalidOperation:
        subtotal = Decimal('0')

    try:
        coupon, discount = validate_coupon(code, request.user, subtotal)
        set_session_coupon(request, coupon, discount)
        messages.success(
            request,
            f'Coupon "{coupon.code}" applied — {coupon.discount_display}.',
        )
    except CouponError as exc:
        messages.error(request, str(exc))

    return redirect(next_url)


@require_POST
def remove_coupon(request):
    clear_session_coupon(request)
    messages.info(request, "Coupon removed.")
    return redirect(request.POST.get('next', '/checkout/'))
