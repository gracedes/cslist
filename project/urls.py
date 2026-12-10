# File: urls.py
# Author: Grace Desrochers (gracedes@bu.edu), 12/9/2026
# Descriptions: url direction for the project

from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # main feed
    path('', views.WatchlistFeed.as_view(), name='feed'),
    # item detail
    path('item/search/', views.search_items, name='search_items'),
    path('item/<int:pk>/', views.ItemView.as_view(), name='item'),
    # watchlist detail + creation + owner actions
    path('watchlist/new/', views.CreateWatchlistView.as_view(), name='create_watchlist'),
    path('watchlist/<int:pk>/', views.WatchlistView.as_view(), name='watchlist'),
    path('watchlist/<int:pk>/add/', views.add_item_to_watchlist, name='add_item_to_watchlist'),
    path('watchlist/<int:pk>/item/<int:item_pk>/remove/', views.remove_item, name='remove_item'),
    path('watchlist/<int:pk>/edit/', views.EditWatchlistView.as_view(), name='edit_watchlist'),
    path('watchlist/<int:pk>/delete/', views.DeleteWatchlistView.as_view(), name='delete_watchlist'),
    path('watchlist/<int:pk>/like/', views.toggle_like, name='toggle_like'),
    path('watchlist/<int:pk>/comment/', views.post_comment, name='post_comment'),
    # search
    path('search/', views.SearchView.as_view(), name='search'),
    # profile detail + creation
    path('profile/<int:pk>/', views.ProfileView.as_view(), name='profile'),
    path('profile/new/', views.CreateProfileView.as_view(), name='create_profile'),
    path('profile/<int:pk>/edit/', views.EditProfileView.as_view(), name='edit_profile'),
    # login and logout
    path('login/', auth_views.LoginView.as_view(template_name='project/login.html', next_page='feed'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='feed'), name='logout'),
]