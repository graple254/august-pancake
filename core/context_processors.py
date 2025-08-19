from .models import Currency, UserPreferences

def currency_context(request):
    """Add currency-related context to all templates."""
    user_currency = None
    available_currencies = Currency.objects.all()
    
    if request.user.is_authenticated:
        try:
            user_currency = request.user.userpreferences.preferred_currency
        except UserPreferences.DoesNotExist:
            # If user preferences don't exist, create with default currency
            try:
                default_currency = Currency.objects.get(code='USD')
                user_currency = default_currency
                UserPreferences.objects.create(
                    user=request.user,
                    preferred_currency=default_currency
                )
            except Currency.DoesNotExist:
                # If no USD currency exists, use the first available currency
                if available_currencies.exists():
                    user_currency = available_currencies.first()
    
    return {
        'user_currency': user_currency,
        'available_currencies': available_currencies,
    }
