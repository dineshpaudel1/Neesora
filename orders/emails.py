from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse


def send_order_confirmation_email(order):
    """
    Send an order confirmation email to the customer.
    Silently skips if no email address is available.
    Silently fails if SMTP is not configured — never blocks order completion.
    """
    recipient = order.email
    if not recipient and order.user_id:
        try:
            recipient = order.user.email
        except Exception:
            pass
    if not recipient:
        return

    site_url = settings.SITE_URL.rstrip('/')
    if order.user_id:
        path = reverse('orders:order_detail', kwargs={'order_number': order.order_number})
    else:
        path = reverse('orders:confirmation', kwargs={
            'order_number': order.order_number,
            'access_token': order.guest_access_token,
        })

    context = {
        'order': order,
        'site_name': settings.SITE_NAME,
        'site_url': site_url,
        'site_currency': settings.CURRENCY_CODE,
        'site_email': settings.SITE_EMAIL,
        'site_phone': settings.SITE_PHONE,
        'site_address': settings.SITE_ADDRESS,
        'track_url': f"{site_url}{path}",
    }

    subject = f"Order confirmed – {order.order_number} | {settings.SITE_NAME}"
    text_body = render_to_string('emails/order_confirmation.txt', context)
    html_body = render_to_string('emails/order_confirmation.html', context)

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient],
    )
    msg.attach_alternative(html_body, 'text/html')
    msg.send(fail_silently=True)
