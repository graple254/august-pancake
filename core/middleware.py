import requests
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from django.utils.timezone import now
from .models import Visitor


class VisitorTrackingMiddleware(MiddlewareMixin):
    def process_request(self, request):
        ip_address = self.get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        referrer = request.META.get('HTTP_REFERER', '')
        path = request.path
        method = request.method
        user = request.user if request.user.is_authenticated else None

        location = self.get_location(ip_address)

        # Get the last visit for this user or IP
        last_visit = Visitor.objects.filter(
            user=user if user else None,
            ip_address=ip_address
        ).order_by('-visit_date').first()

        if last_visit and last_visit.location == location:
            # Update only visit_date if location hasn’t changed
            last_visit.visit_date = now()
            last_visit.save(update_fields=['visit_date'])
        else:
            # Create new Visitor entry if location is new/different
            Visitor.objects.create(
                user=user,
                ip_address=ip_address,
                location=location,
                user_agent=user_agent,
                url_path=path,
                method=method,
                referrer=referrer,
                visit_date=now()
            )

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')

    def get_location(self, ip_address):
        try:
            cache_key = f"ip-location-{ip_address}"
            location = cache.get(cache_key)
            if location:
                return location

            response = requests.get(f'http://ip-api.com/json/{ip_address}', timeout=5)
            data = response.json()

            if data.get('status') == 'fail':
                return 'Unknown'

            location = f"{data.get('city')}, {data.get('country')}"
            cache.set(cache_key, location, timeout=86400)  # Cache 24h
            return location
        except requests.RequestException:
            return 'Unknown'
