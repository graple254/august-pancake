# admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *
from django.utils.html import format_html


"""
====================================================================
Admin: VisitorAdmin
Purpose:
    - Track all visits to the platform.
    - Show useful metadata like user, IP, location, URL, method, referrer, and visit date.
    - Keep logs read-only to prevent tampering.
====================================================================
"""

@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'location', 'url_path', 'method', 'referrer', 'visit_date')
    list_filter = ('method', 'visit_date')
    search_fields = ('ip_address', 'location', 'url_path', 'referrer')
    readonly_fields = ('ip_address', 'location', 'url_path', 'method', 'referrer', 'visit_date')  # Make logs immutable


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'email_verified')
    search_fields = ('user__email',)

"""
====================================================================
Admin: CategoryAdmin
Purpose:
    - Lets staff create, edit, and delete categories.
    - Provides quick search by name for convenience.
====================================================================
"""
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)  # Show category name in the list view
    search_fields = ('name',)  # Allow admin to search by name

"""
====================================================================
Admin: CurrencyAdmin
Purpose:
    - Manage available currencies in the system
    - Display currency code, name, and symbol
    - Allow quick filtering and search
====================================================================
"""
@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'symbol_display')
    search_fields = ('code', 'name')
    ordering = ('code',)

    def symbol_display(self, obj):
        return format_html('<span style="font-size: 1.2em;">{}</span>', obj.symbol)
    symbol_display.short_description = 'Symbol'

"""
====================================================================
Admin: ExchangeRateAdmin
Purpose:
    - Monitor and manage currency exchange rates
    - Show last update time and rate values
    - Allow filtering by currencies
====================================================================
"""
@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    list_display = ('from_currency', 'to_currency', 'rate', 'last_updated')
    list_filter = ('from_currency', 'to_currency', 'last_updated')
    search_fields = ('from_currency__code', 'to_currency__code')
    ordering = ('from_currency', 'to_currency')
    readonly_fields = ('last_updated',)

"""
====================================================================
Admin: UserPreferencesAdmin
Purpose:
    - Manage user currency preferences
    - Link to user accounts
    - Quick view of preferred currencies
====================================================================
"""
@admin.register(UserPreferences)
class UserPreferencesAdmin(admin.ModelAdmin):
    list_display = ('user', 'preferred_currency')
    list_filter = ('preferred_currency',)
    search_fields = ('user__username', 'user__email')
    raw_id_fields = ('user',)

"""
====================================================================
Admin: ItemAdmin
Purpose:
    - Central place for managing user-listed items.
    - Includes inline display of number_of_images.
    - Adds filtering by category, condition, trade status, availability, and creation date.
====================================================================
"""

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'category', 'condition', 'is_for_trade', 'status', 'created_at')
    list_filter = ('category', 'condition', 'is_for_trade', 'status', 'created_at')
    search_fields = ('title', 'owner__username')
    readonly_fields = ('number_of_images', 'created_at')

"""
====================================================================
Admin: TradeRequestAdmin
Purpose:
    - Manage incoming and outgoing trade offers between users.
    - Filter by status to quickly find pending/accepted/rejected trades.
====================================================================
"""
@admin.register(TradeRequest)
class TradeRequestAdmin(admin.ModelAdmin):
    list_display = ('offered_item', 'requested_item', 'sender', 'receiver', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('offered_item__title', 'requested_item__title', 'sender__username', 'receiver__username')


