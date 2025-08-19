from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib import messages
from django.conf import settings
from django.urls import reverse
from .models import Profile, Currency, UserPreferences
from .utils import generate_token, verify_token
from .email_service import *
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from decimal import Decimal

from .models import*

#Remember to create a password recovery or lost password feature later

def signup_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered.")
            return redirect("signup")
        
        # Generate a unique username from email
        username_base = email.split('@')[0]
        username = username_base
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{username_base}{counter}"
            counter += 1
        
        # Create User and Profile
        user = User.objects.create(
            username=username,
            email=email,
            is_active=False  # Inactive until email verification
        )
        Profile.objects.create(user=user)
        
        # Send password creation email
        token = generate_token(email)
        link = f"{request.scheme}://{request.get_host()}/create-password/?token={token}"
        send_password_creation_email(email, link)
        messages.success(request, "Check your email for a password creation link.")
        return redirect("login")
    
    return render(request, "auth/signup.html")

def create_password_view(request):
    token = request.GET.get("token")
    email = verify_token(token)
    if not email:
        return render(request, "auth/invalid_token.html")

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        messages.error(request, "User not found.")
        return render(request, "auth/invalid_token.html")

    if request.method == "POST":
        password = request.POST.get("password")
        confirm = request.POST.get("confirm_password")
        if password == confirm:
            user.password = make_password(password)
            user.is_active = True  # Activate user after password set
            user.save()
            user.profile.email_verified = True
            user.profile.save()
            messages.success(request, "Password set successfully. You can now log in.")
            return redirect("login")
        else:
            messages.error(request, "Passwords do not match.")
    
    return render(request, "auth/create_password.html")

def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        try:
            user = User.objects.get(email=email)
            user = authenticate(request, username=user.username, password=password)
        except User.DoesNotExist:
            user = None

        if user:
            login(request, user)
            # Create a confirmation link (optional — e.g., to profile)
            confirmation_link = request.build_absolute_uri(reverse("home"))
            # Send confirmation email
            send_login_confirmation_email(user.email, confirmation_link)
            return redirect("home")
        
        messages.error(request, "Invalid credentials")
    
    return render(request, "auth/login.html")

def logout_view(request):
    logout(request)
    return redirect("login")



"""
====================================================================
View: Home
Purpose:
    - Display available items in the marketplace.
    - Filter items by location, category, and trade/sell preference.
    - Use visitor's location for "near me" filtering.
    - Allow users to list new items directly from home page.
Relationships:
    - Fetches all categories for filter options.
    - Uses Visitor model for location-based filtering.
    - Retrieves items with related category and owner.
    - Creates new items with user's current location.
====================================================================
"""
def home_view(request):
    # Handle item creation
    if request.method == "POST" and request.user.is_authenticated:
        # Get user's current location from their most recent visit
        latest_visit = Visitor.objects.filter(
            user=request.user
        ).order_by('-visit_date').first()
        
        try:
            # Get uploaded images
            images = request.FILES.getlist('images')
            if len(images) < 4 or len(images) > 5:
                messages.error(request, "Please upload 4-5 images.")
                return redirect('home')
            
            # Get user's preferred currency or default to USD
            user_currency = getattr(request.user.userpreferences, 'preferred_currency', 
                                  Currency.objects.get(code='USD'))
            
            # Get the user's currency or default to USD
            try:
                user_currency = request.user.userpreferences.preferred_currency
            except UserPreferences.DoesNotExist:
                user_currency = Currency.objects.get(code='USD')
                UserPreferences.objects.create(
                    user=request.user,
                    preferred_currency=user_currency
                )

            # Create item instance but don't save yet
            price = request.POST.get("price")
            item = Item(
                owner=request.user,
                title=request.POST.get("title"),
                description=request.POST.get("description"),
                category_id=request.POST.get("category"),
                price_amount=Decimal(price) if price else None,
                price_currency=user_currency if price else None,
                is_for_trade=request.POST.get("exchange_type") in ["trade", "both"],
                location=latest_visit.location if latest_visit else None,
                status='available',
                condition=request.POST.get("condition", "Used"),  # Default to "Used" if not specified
                contact_phone_number=request.POST.get("contact_phone_number")
            )
            
            # Assign images to the corresponding fields
            for i, image in enumerate(images, 1):
                setattr(item, f'image{i}', image)
            
            # This will run validation (including the minimum 4 images requirement)
            # and calculate number_of_images automatically
            item.save()
            
            messages.success(request, "Item listed successfully!")
            return redirect('home')
            
        except ValidationError as e:
            messages.error(request, str(e))
            return redirect('home')
        except Exception as e:
            messages.error(request, f"Error creating listing: {str(e)}")
            return redirect('home')

    # Get parameters for filtering
    query = request.GET.get("q")
    category_id = request.GET.get("category")
    trade_type = request.GET.get("trade_type")  # 'trade' or 'sell'
    near_me = request.GET.get("near_me") == "true"

    # Get all categories for dropdown and filtering
    categories = Category.objects.all()
    
    # Get base queryset of available items
    items = Item.objects.select_related("category", "owner").filter(
        status='available'
    ).order_by("-created_at")

    # Get current user's location from their most recent visit
    user_location = None
    if request.user.is_authenticated:
        latest_visit = Visitor.objects.filter(
            user=request.user
        ).order_by('-visit_date').first()
        if latest_visit:
            user_location = latest_visit.location

    # Apply search filter
    if query:
        items = items.filter(
            Q(title__icontains=query) | 
            Q(description__icontains=query) | 
            Q(location__icontains=query)
        )

    # Apply category filter
    if category_id:
        items = items.filter(category_id=category_id)

    # Apply trade/sell filter
    if trade_type:
        if trade_type == "trade":
            items = items.filter(is_for_trade=True)
        elif trade_type == "sell":
            items = items.filter(price__isnull=False)
        elif trade_type == "both":
            items = items.filter(is_for_trade=True, price__isnull=False)

    # Apply location filter
    if near_me and user_location:
        items = items.filter(location=user_location)

    categories = Category.objects.all()

    # Context data
    context = {
        "items": items,
        "categories": categories,
        "user_location": user_location,
        "selected_category": category_id,
        "selected_trade_type": trade_type,
        "near_me": near_me,
    }

    return render(request, "marketplace/home.html", context)


"""
====================================================================
View: Single Item
Purpose:
    - Show the full details of a specific item.
    - Allow logged-in users to make a trade request by offering their own item.
Relationships:
    - Fetches the Item by ID.
    - Related owner, category, and trade offers are accessible.
    - Creates TradeRequest linking offered and requested items.
====================================================================
"""
@login_required
def item_detail_view(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    
    # Get existing trade request if any
    existing_request = None
    if request.user.is_authenticated:
        existing_request = TradeRequest.objects.filter(
            sender=request.user,
            requested_item=item,
            status=TradeRequest.STATUS_PENDING
        ).first()
    
    # Handle trade request submission
    if request.method == "POST" and request.user.is_authenticated:
        if request.user == item.owner:
            messages.error(request, "You cannot trade request your own item.")
            return redirect("item_detail", item_id=item_id)
            
        offered_item_id = request.POST.get("offered_item")
        
        if not offered_item_id:
            messages.error(request, "Please select an item to offer for trade.")
            return redirect("item_detail", item_id=item_id)
            
        try:
            offered_item = Item.objects.get(id=offered_item_id, owner=request.user)
            
            # Create trade request if one doesn't exist
            if not existing_request:
                TradeRequest.objects.create(
                    offered_item=offered_item,
                    requested_item=item,
                    sender=request.user,
                    receiver=item.owner,
                    status=TradeRequest.STATUS_PENDING
                )
                messages.success(request, "Trade request sent successfully!")
            else:
                messages.info(request, "You already have a pending trade request for this item.")
                
        except Item.DoesNotExist:
            messages.error(request, "Invalid item selected for trade.")
            
        return redirect("item_detail", item_id=item_id)
    
    # Get user's items available for trade
    user_items = []
    if request.user.is_authenticated and request.user != item.owner:
        user_items = Item.objects.filter(
            owner=request.user,
            status='available',
            is_for_trade=True
        ).exclude(id=item_id)

    # Get user's preferred currency
    user_currency = None
    if request.user.is_authenticated:
        try:
            user_currency = request.user.userpreferences.preferred_currency
        except UserPreferences.DoesNotExist:
            # If user preferences don't exist, create with default USD
            try:
                user_currency = Currency.objects.get(code='USD')
                UserPreferences.objects.create(
                    user=request.user,
                    preferred_currency=user_currency
                )
            except Currency.DoesNotExist:
                pass

    context = {
        "item": item,
        "user_items": user_items,
        "existing_request": existing_request,
        "user_currency": user_currency,
    }
    
    return render(request, "marketplace/item_detail.html", context)


"""
====================================================================
View: Profile
Purpose:
    - Show a logged-in user their own listed items.
    - Display trade requests they’ve received from others.
Relationships:
    - Retrieves items owned by request.user.
    - Retrieves TradeRequests where request.user is the receiver.
Special Considerations:
    - Requires login.
====================================================================
"""
@login_required
def profile_view(request):
    if request.method == "POST":
        # Handle currency preference updates
        if request.POST.get("form_type") == "currency_preference":
            try:
                currency_id = request.POST.get("preferred_currency")
                preferences, created = UserPreferences.objects.get_or_create(
                    user=request.user,
                    defaults={'preferred_currency_id': currency_id}
                )
                if not created:
                    preferences.preferred_currency_id = currency_id
                    preferences.save()
                messages.success(request, "Currency preference updated successfully!")
            except Exception as e:
                messages.error(request, f"Error updating currency preference: {str(e)}")
            return redirect('profile')

        # Handle item status updates
        if "item_id" in request.POST:
            item_id = request.POST.get("item_id")
            new_status = request.POST.get("status")
            
            try:
                item = Item.objects.get(id=item_id, owner=request.user)
                if new_status in ['available', 'unavailable']:
                    item.status = new_status
                    item.save()
                    messages.success(request, f"Item status updated to {new_status}")
                else:
                    messages.error(request, "Invalid status value")
            except Item.DoesNotExist:
                messages.error(request, "Item not found")
            
            return redirect('profile')
        
        # Handle trade request actions
        if "trade_request_id" in request.POST:
            trade_request_id = request.POST.get("trade_request_id")
            action = request.POST.get("action")
            
            try:
                trade_request = TradeRequest.objects.get(
                    id=trade_request_id,
                    receiver=request.user,
                    status=TradeRequest.STATUS_PENDING
                )
                
                if action == "accept":
                    # Mark the trade request as accepted
                    trade_request.status = TradeRequest.STATUS_ACCEPTED
                    trade_request.save()
                    
                    # Notify users that they can proceed with the trade
                    messages.success(
                        request, 
                        f"Trade request accepted! You can now contact {trade_request.sender.username} "
                        f"at their registered phone number: {trade_request.sender.item_set.first().contact_phone_number}"
                    )
                    
                elif action == "reject":
                    trade_request.status = TradeRequest.STATUS_REJECTED
                    trade_request.save()
                    messages.success(request, "Trade request rejected successfully!")
                    
                else:
                    messages.error(request, "Invalid action")
                
            except TradeRequest.DoesNotExist:
                messages.error(request, "Trade request not found or already processed")
            
            return redirect('profile')

    user_items = Item.objects.filter(owner=request.user).order_by("-created_at")
    
    # Get both received and sent trade requests
    received_requests = TradeRequest.objects.filter(
        receiver=request.user
    ).select_related(
        "offered_item", 
        "requested_item", 
        "sender"
    ).order_by("-created_at")

    sent_requests = TradeRequest.objects.filter(
        sender=request.user
    ).select_related(
        "offered_item", 
        "requested_item", 
        "receiver"
    ).order_by("-created_at")

    # Count items by status
    status_counts = {
        'total': user_items.count(),
        'available': user_items.filter(status='available').count(),
        'unavailable': user_items.filter(status='unavailable').count(),
    }

    return render(request, "marketplace/profile.html", {
        "user_items": user_items,
        "received_requests": received_requests,
        "sent_requests": sent_requests,
        "status_counts": status_counts,
    })

