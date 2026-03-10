from django.urls import path
from . import views


urlpatterns = [
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('users/', views.user_list, name='admin_users'),
    path('users/delete/<int:user_id>/', views.cms_user_delete, name='cms_user_delete'),

    # programs
    path('programs/', views.program_list, name='admin_programs'),


    # Categories
    path("categories/", views.category_list, name="admin_categories"),


    # Contents
    path('contents/', views.content_list, name='content_list'),
    path('contents/create/', views.content_create, name='content_create'),
    path('admin_panel/contents/<int:pk>/edit/', views.content_create, name='content_edit'),
    path('contents/<int:pk>/delete/', views.content_delete, name='content_delete'),


    # Transactions
    path('transactions/', views.transaction_list, name='transaction_list'),

    # Donations
    path('donations/', views.donation_list, name='donation_list'),
    path('donations/<int:donation_id>/', views.donation_detail, name='donation_detail'),

    # Campaigns
    path('campaigns/', views.campaign_list, name='campaign_list'),

    # Profile settings
    path("settings/profile/", views.profile_settings, name="profile_settings"),


    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),
]

