from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', blank=True, null=True)
    email_verified = models.BooleanField(default=False, blank=True, null=True)

    def __str__(self):
        return f"Profile for {self.user.email}"

    class Meta:
        verbose_name = "Profile"
        verbose_name_plural = "Profiles"


class Visitor(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="visits")
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    url_path = models.CharField(max_length=500, blank=True, null=True)
    method = models.CharField(max_length=10, blank=True, null=True)
    referrer = models.URLField(blank=True, null=True)
    visit_date = models.DateTimeField(default=timezone.now, blank=True, null=True)

    def is_authenticated(self):
        return self.user is not None


"""
====================================================================
Model: Category
Purpose:
    - Represents a logical grouping of items in the marketplace.
    - Helps users filter or search for items more easily.
    - Examples: "Electronics", "Clothing", "Books", "Furniture".
Relationships:
    - Has a one-to-many relationship with Item (one category can have many items).
Special Considerations:
    - Categories are short and simple; no parent-child nesting for now.
Future Expansion:
    - Could add subcategories or a category hierarchy later.
====================================================================
"""
class Category(models.Model):
    CATEGORY_CHOICES = [
        ('electronics', 'Electronics'),
        ('fashion', 'Fashion'),
        ('home_appliances', 'Home Appliances'),
        ('books', 'Books'),
        ('toys', 'Toys'),
        ('sports', 'Sports & Outdoors'),
        ('beauty', 'Beauty & Personal Care'),
        ('general', 'General Merchandise'),
        ('automotive', 'Automotive'),
        ('health', 'Health & Wellness'),
        ('furniture', 'Furniture'),
        ('stationery', 'Stationery'),
        ('gaming', 'Gaming'),
        ('jewelry', 'Jewelry & Watches'),
        ('pet_supplies', 'Pet Supplies'),
    ]

    name = models.CharField(max_length=50, choices=CATEGORY_CHOICES, unique=True)

    def __str__(self):
        return self.get_name_display()


"""
====================================================================
Model: Item
Purpose:
      - Represents an item that a user owns and wants to sell or trade.
      - Stores essential details like title, description, condition, and price.
Relationships:
      - Belongs to a User (owner/seller).
      - Belongs to a Category.
      - Can be linked to TradeRequests.
Special Considerations:
      - Require at least 4 images (support up to 5). The number_of_images field
        is auto-calculated and clearly labeled.
Future Expansion:
      - Add location-based filtering for easier item discovery.
      - Add image gallery or multiple photo uploads.
====================================================================
"""

class Currency(models.Model):
    code = models.CharField(max_length=3, unique=True)  # ISO 4217 currency code (e.g., USD, EUR, GBP)
    name = models.CharField(max_length=50)  # Full name of currency
    symbol = models.CharField(max_length=5)  # Currency symbol (e.g., $, €, £)
    
    def __str__(self):
        return f"{self.code} ({self.symbol})"
    
    class Meta:
        verbose_name_plural = "Currencies"


class ExchangeRate(models.Model):
    from_currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='rates_from')
    to_currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='rates_to')
    rate = models.DecimalField(max_digits=20, decimal_places=10)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('from_currency', 'to_currency')
    
    def __str__(self):
        return f"{self.from_currency.code} to {self.to_currency.code}: {self.rate}"


class UserPreferences(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    preferred_currency = models.ForeignKey(Currency, on_delete=models.SET_DEFAULT, default=1)  # Default to first currency (e.g., USD)
    
    def __str__(self):
        return f"{self.user.username}'s preferences - Currency: {self.preferred_currency.code}"


class Item(models.Model):
      STATUS_CHOICES = [
          ('available', 'Available'),
          ('unavailable', 'Unavailable'),
      ]

      owner = models.ForeignKey(User, on_delete=models.CASCADE)  # The user who listed the item
      category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)  # Item category
      title = models.CharField(max_length=100)  # Short name of the item
      description = models.TextField()  # Full description
      condition = models.CharField(max_length=20)  # Example: "New", "Like New", "Used"
      price_currency = models.ForeignKey(Currency, on_delete=models.PROTECT, null=True, blank=True)  # Currency of the listed price
      price_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # Amount in the listed currency
      is_for_trade = models.BooleanField(default=False)  # True if available for swapping
      contact_phone_number = models.CharField(max_length=15, blank=True, null=True)  # Contact phone number
      location = models.CharField(max_length=100, blank=True, null=True)  # Optional location for item pickup
      status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')  # Item status

      # Support up to 5 images. At least 4 images are required (validated on save).
      image1 = models.ImageField(upload_to="items/", blank=True, null=True)
      image2 = models.ImageField(upload_to="items/", blank=True, null=True)
      image3 = models.ImageField(upload_to="items/", blank=True, null=True)
      image4 = models.ImageField(upload_to="items/", blank=True, null=True)
      image5 = models.ImageField(upload_to="items/", blank=True, null=True)

      # Clearly labeled field that stores the calculated number of images.
      number_of_images = models.PositiveSmallIntegerField(
            default=0,
            editable=False,
            verbose_name="number_of_images (auto-calculated, minimum 4 required)"
      )

      created_at = models.DateTimeField(auto_now_add=True)  # Timestamp when listed

      def clean(self):
            super().clean()
            images = [self.image1, self.image2, self.image3, self.image4, self.image5]
            count = sum(1 for img in images if img)
            # Enforce a minimum of 4 images
            if count < 4:
                  raise ValidationError({
                        "number_of_images": f"At least 4 images are required; currently {count}."
                  })
            # Update the calculated field before saving
            self.number_of_images = count

      def save(self, *args, **kwargs):
            # Ensure validation and number_of_images are set
            self.full_clean()
            super().save(*args, **kwargs)

      def __str__(self):
            return self.title


"""
====================================================================
Model: TradeRequest
Purpose:
    - Represents a proposal from one user to trade an item with another user.
    - Allows swapping items instead of purchasing.
Relationships:
    - Links two Item objects (offered_item and requested_item).
    - Has a sender (the proposer) and a receiver (the item owner).
Special Considerations:
    - Status tracking to manage offer lifecycle: Pending, Accepted, Rejected.
Future Expansion:
    - Add expiration date for offers.
    - Allow counter-offers for negotiation.
====================================================================
"""
class TradeRequest(models.Model):
      STATUS_PENDING = "PENDING"
      STATUS_ACCEPTED = "ACCEPTED"
      STATUS_REJECTED = "REJECTED"

      STATUS_CHOICES = [
            (STATUS_PENDING, "Pending"),
            (STATUS_ACCEPTED, "Accepted"),
            (STATUS_REJECTED, "Rejected"),
      ]

      offered_item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="offers_made")  # The item being offered
      requested_item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="offers_received")  # The item wanted
      sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trade_requests_sent")  # User making the offer
      receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trade_requests_received")  # Owner of requested item
      status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)  # Offer state with choices
      created_at = models.DateTimeField(auto_now_add=True)  # Timestamp

      def __str__(self):
            return f"Trade: {self.sender} offers {self.offered_item} for {self.requested_item} ({self.status})"



