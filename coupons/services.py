from decimal import Decimal

from django.utils import timezone

from .models import Coupon, CouponUsage

SESSION_KEY = 'applied_coupon'


class CouponError(Exception):
    pass


def validate_coupon(code, user, subtotal):
    """
    Validate a coupon code against the current user and subtotal.
    Returns (coupon, discount_amount) on success.
    Raises CouponError with a user-facing message on failure.
    """
    code = code.upper().strip()
    if not code:
        raise CouponError("Please enter a coupon code.")

    try:
        coupon = Coupon.objects.get(code=code, is_active=True)
    except Coupon.DoesNotExist:
        raise CouponError("This coupon code is not valid.")

    now = timezone.now()
    if coupon.valid_from > now:
        raise CouponError("This coupon is not yet active.")
    if coupon.valid_until and coupon.valid_until < now:
        raise CouponError("This coupon has expired.")
    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        raise CouponError("This coupon has reached its usage limit.")

    subtotal = Decimal(str(subtotal))
    if subtotal < coupon.minimum_order_amount:
        raise CouponError(
            f"This coupon requires a minimum order of NPR {coupon.minimum_order_amount:.2f}."
        )

    if user.is_authenticated and coupon.per_user_limit:
        user_usage = CouponUsage.objects.filter(coupon=coupon, user=user).count()
        if user_usage >= coupon.per_user_limit:
            raise CouponError("You have already used this coupon.")

    discount = coupon.calculate_discount(subtotal)
    return coupon, discount


def get_session_coupon(request):
    """
    Return the coupon stored in the session, re-fetching from DB.
    Returns (coupon_data_dict, coupon_object_or_None).
    coupon_data_dict is None if no coupon in session.
    """
    data = request.session.get(SESSION_KEY)
    if not data:
        return None, None
    try:
        coupon = Coupon.objects.get(pk=data['coupon_id'], is_active=True)
        return data, coupon
    except (Coupon.DoesNotExist, KeyError):
        clear_session_coupon(request)
        return None, None


def set_session_coupon(request, coupon, discount_amount):
    request.session[SESSION_KEY] = {
        'coupon_id': coupon.pk,
        'code': coupon.code,
        'discount_amount': str(discount_amount),
        'discount_display': coupon.discount_display,
    }


def clear_session_coupon(request):
    request.session.pop(SESSION_KEY, None)
