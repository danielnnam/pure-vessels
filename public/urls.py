from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    
    path('about/', views.about, name='about'),
    
    path('programs/', views.programs, name='programs'),

    path('media/', views.media, name='media'),

    path('impact/', views.impact, name='impact'),

    path('blog/', views.news, name='news'),

    path('blog/<slug:slug>/', views.blog_detail, name='blog_detail'),
    
    path('contact/', views.contact, name='contact'),
    
    path('donate/', views.donate, name='donate'),
    
    path('donation/verify/', views.verify_payment, name='verify_payment'),
    
    path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
]