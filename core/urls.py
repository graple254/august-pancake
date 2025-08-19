from django.urls import path
from . views import *

urlpatterns = [
    path('signup/', signup_view, name='signup'),
    path('create-password/', create_password_view, name='create_password'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('', home_view, name='home'),
    path("item/<int:item_id>/", item_detail_view, name="item_detail"),
    path("profile/", profile_view, name="profile"),
]