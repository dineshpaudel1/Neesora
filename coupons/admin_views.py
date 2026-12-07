from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.admin_access import designated_admin_required

from .forms import CouponManagementForm
from .models import Coupon, CouponUsage


@designated_admin_required
@require_GET
def coupon_list(request):
    coupons = Coupon.objects.all()
    now = timezone.now()

    query = request.GET.get('q', '').strip()
    if query:
        coupons = coupons.filter(code__icontains=query)

    status = request.GET.get('status', '').strip()
    if status == 'active':
        coupons = coupons.filter(is_active=True)
    elif status == 'inactive':
        coupons = coupons.filter(is_active=False)
    elif status == 'expired':
        coupons = coupons.filter(valid_until__lt=now)

    page_obj = Paginator(coupons.order_by('-created_at'), 20).get_page(request.GET.get('page'))
    return render(request, 'admin/coupons/list.html', {
        'page_title': 'Coupons',
        'active_section': 'coupons',
        'coupons': page_obj,
        'page_obj': page_obj,
        'search_query': query,
        'selected_status': status,
        'now': now,
    })


@designated_admin_required
@require_http_methods(['GET', 'POST'])
def coupon_create(request):
    form = CouponManagementForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        coupon = form.save()
        messages.success(request, f'Coupon "{coupon.code}" was created.')
        return redirect('myadmin:coupons')
    return render(request, 'admin/coupons/form.html', {
        'page_title': 'Add coupon',
        'active_section': 'coupons',
        'form': form,
        'is_create': True,
    })


@designated_admin_required
@require_http_methods(['GET', 'POST'])
def coupon_edit(request, coupon_id):
    coupon = get_object_or_404(Coupon, pk=coupon_id)
    form = CouponManagementForm(request.POST or None, instance=coupon)
    if request.method == 'POST' and form.is_valid():
        coupon = form.save()
        messages.success(request, f'Coupon "{coupon.code}" was updated.')
        return redirect('myadmin:coupons')
    usage_count = CouponUsage.objects.filter(coupon=coupon).count()
    return render(request, 'admin/coupons/form.html', {
        'page_title': f'Edit {coupon.code}',
        'active_section': 'coupons',
        'form': form,
        'coupon': coupon,
        'usage_count': usage_count,
        'is_create': False,
    })


@designated_admin_required
@require_http_methods(['GET', 'POST'])
def coupon_delete(request, coupon_id):
    coupon = get_object_or_404(Coupon, pk=coupon_id)
    if request.method == 'POST':
        code = coupon.code
        coupon.delete()
        messages.success(request, f'Coupon "{code}" was deleted.')
        return redirect('myadmin:coupons')
    return render(request, 'admin/coupons/delete.html', {
        'page_title': 'Delete coupon',
        'active_section': 'coupons',
        'coupon': coupon,
    })


@designated_admin_required
@require_POST
def coupon_toggle(request, coupon_id):
    coupon = get_object_or_404(Coupon, pk=coupon_id)
    coupon.is_active = not coupon.is_active
    coupon.save(update_fields=['is_active', 'updated_at'])
    verb = "activated" if coupon.is_active else "deactivated"
    messages.success(request, f'Coupon "{coupon.code}" was {verb}.')
    return redirect('myadmin:coupons')
