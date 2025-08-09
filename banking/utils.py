import uuid
import datetime
from io import BytesIO
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa


def render_to_pdf(template_src, context_dict={}):
    template = get_template(template_src)
    html = template.render(context_dict)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("ISO-8859-1")), result)
    if not pdf.err:
        return HttpResponse(result.getvalue(), content_type='application/pdf')
    return None


def generate_transaction_id():
    return f"TXN-{uuid.uuid4().hex[:10].upper()}"


def generate_customer_info_pdf(customer):
    context = {
        'customer': customer,
        'accounts': customer.accounts.all(),
        'date': datetime.datetime.now()
    }
    pdf = render_to_pdf('pdf/customer_info.html', context)
    return pdf


def generate_transfer_pdf(transaction):
    context = {
        'transaction': transaction,
        'date': datetime.datetime.now()
    }
    pdf = render_to_pdf('pdf/transfer_info.html', context)
    return pdf


def generate_audit_trail_pdf(user):
    from .models import AuditTrail
    audits = AuditTrail.objects.filter(user=user).order_by('-timestamp')

    context = {
        'user': user,
        'audits': audits,
        'date': datetime.datetime.now()
    }
    pdf = render_to_pdf('pdf/audit_trail.html', context)
    return pdf