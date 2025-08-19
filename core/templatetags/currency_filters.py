from django import template
from ..models import Currency
from ..currency_utils import convert_price as convert_price_util
from ..currency_utils import format_price as format_price_util
from decimal import Decimal

register = template.Library()

@register.filter
def format_price(amount, currency):
    """Format a price with its currency symbol"""
    if not amount:
        return ""
    try:
        return format_price_util(Decimal(str(amount)), currency)
    except (ValueError, TypeError):
        return ""

@register.filter
def convert_price(amount, currencies):
    """Convert price from one currency to another"""
    if not amount or not currencies:
        return ""
    try:
        from_currency, to_currency = currencies.split(',')
        return convert_price_util(Decimal(str(amount)), Currency.objects.get(code=from_currency), Currency.objects.get(code=to_currency))
    except (ValueError, TypeError, Currency.DoesNotExist):
        return ""

@register.simple_tag
def format_converted_price(amount, from_currency, to_currency):
    """Convert and format price from one currency to another"""
    if not amount or not from_currency or not to_currency:
        return ""
    try:
        converted = convert_price_util(Decimal(str(amount)), from_currency, to_currency)
        return format_price_util(converted, to_currency)
    except (ValueError, TypeError):
        return ""
