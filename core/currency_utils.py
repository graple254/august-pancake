from decimal import Decimal
from django.core.cache import cache
from django.conf import settings
import requests
from .models import Currency, ExchangeRate
from datetime import timedelta
from django.utils import timezone

EXCHANGE_RATE_CACHE_TIME = 60 * 60  # 1 hour in seconds
EXCHANGE_RATE_API_KEY = settings.EXCHANGE_RATE_API_KEY  # Add this to your settings.py

def get_exchange_rate(from_currency: Currency, to_currency: Currency) -> Decimal:
    """Get exchange rate between two currencies, using cache when possible."""
    
    # Check cache first
    cache_key = f'exchange_rate_{from_currency.code}_{to_currency.code}'
    rate = cache.get(cache_key)
    
    if rate is not None:
        return Decimal(str(rate))
    
    # Try to get from database
    try:
        rate_obj = ExchangeRate.objects.get(
            from_currency=from_currency,
            to_currency=to_currency,
            last_updated__gte=timezone.now() - timedelta(hours=1)
        )
        rate = rate_obj.rate
        cache.set(cache_key, str(rate), EXCHANGE_RATE_CACHE_TIME)
        return rate
    except ExchangeRate.DoesNotExist:
        pass
    
    # If not in cache or DB (or too old), fetch from API
    try:
        url = f"https://v6.exchangerate-api.com/v6/{EXCHANGE_RATE_API_KEY}/pair/{from_currency.code}/{to_currency.code}"
        response = requests.get(url)
        data = response.json()
        
        if response.status_code == 200 and 'conversion_rate' in data:
            rate = Decimal(str(data['conversion_rate']))
            
            # Update or create in database
            ExchangeRate.objects.update_or_create(
                from_currency=from_currency,
                to_currency=to_currency,
                defaults={'rate': rate}
            )
            
            # Update cache
            cache.set(cache_key, str(rate), EXCHANGE_RATE_CACHE_TIME)
            return rate
            
    except Exception as e:
        # Log the error and fall back to database value if exists
        print(f"Error fetching exchange rate: {e}")
        try:
            rate_obj = ExchangeRate.objects.get(
                from_currency=from_currency,
                to_currency=to_currency
            )
            return rate_obj.rate
        except ExchangeRate.DoesNotExist:
            raise ValueError(f"Could not get exchange rate for {from_currency.code} to {to_currency.code}")

def convert_price(amount: Decimal, from_currency: Currency, to_currency: Currency) -> Decimal:
    """Convert an amount from one currency to another."""
    if from_currency == to_currency:
        return amount
    
    rate = get_exchange_rate(from_currency, to_currency)
    return (amount * rate).quantize(Decimal('0.01'))

def format_price(amount: Decimal, currency: Currency) -> str:
    """Format a price with its currency symbol."""
    if currency.symbol in ['$', '£', '€']:
        return f"{currency.symbol}{amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency.symbol}"
