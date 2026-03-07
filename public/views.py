from django.shortcuts import get_object_or_404, render
from django.http import HttpResponseRedirect
from django.contrib import messages
from admin_panel.models  import Program, Campaign, ImpactStory, Content, ContentCategory
from django.db.models import Prefetch
from django.core.paginator import Paginator

# # Create your views here.


# Home
def home(request):
    """Home page"""
    return render(request, 'public/index.html')




# About
def about(request):
    """About page"""
    return render(request, 'public/about.html')




# Programs
def programs(request):
    # Prefetch only active campaigns
    active_campaigns_qs = Campaign.objects.filter(status='active', is_active=True)

    programs = (
        Program.objects.filter(status='active')
        .select_related('category')
        .prefetch_related(
            Prefetch('campaigns', queryset=active_campaigns_qs, to_attr='active_campaigns')
        )
        .order_by('-created_at')
    )

    
    campaigns = []
    for program in programs:
        campaigns.extend(program.active_campaigns)

    # Fetch active impact stories
    stories = ImpactStory.objects.filter(is_active=True).select_related('content')

    context = {
        'programs': programs,
        'campaigns': campaigns,
        'stories': stories,
    }

    return render(request, 'public/programs.html', context)



# Media
def media(request):
    """Media gallery main page - displays only content with content_type='media'"""
    
    # Get all published media content
    media_items = Content.objects.filter(
        content_type='media',
        status='published',
        is_active=True
    ).select_related('category').order_by('-created_at')
    
    # Get featured media (most recent or manually featured - you can add a featured field later)
    featured_media = media_items.first()
    
    # Get unique categories that have media content
    categories = ContentCategory.objects.filter(
        content__in=media_items,
        is_active=True
    ).distinct()
    
    context = {
        'media_items': media_items,
        'featured_media': featured_media,
        'categories': categories,
        'page_title': 'Media Gallery',
        'page_description': 'Capturing moments of compassion, hope, and transformation across Africa.'
    }
    
    return render(request, 'public/media.html', context)



# Impact
def impact(request):
    """Impact stories and statistics"""
    return render(request, 'public/impact.html')



# Blog
def news(request):
    """Blog listing page - displays only content with content_type='blog'"""
    
    # Debug: Print to console to see what's happening
    print("="*50)
    print("BLOG VIEW CALLED")
    
    # Get all content first to see what exists
    all_content = Content.objects.all()
    print(f"Total content items: {all_content.count()}")
    
    for item in all_content:
        print(f"Item: {item.title}, Type: {item.content_type}, Status: {item.status}, Active: {item.is_active}")
    
    # Get all published blog content
    blog_posts = Content.objects.filter(
        content_type='blog',
        status='published',
        is_active=True
    ).select_related('category', 'author').order_by('-publish_date', '-created_at')
    
    print(f"Blog posts found: {blog_posts.count()}")
    print("="*50)
    
    # Get featured post (most recent)
    featured_post = blog_posts.first()
    
    # Get unique categories that have blog content
    categories = ContentCategory.objects.filter(
        content__in=blog_posts,
        is_active=True
    ).distinct()
    
    # Pagination
    paginator = Paginator(blog_posts, 9)  # Show 9 posts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'blog_posts': page_obj,
        'featured_post': featured_post,
        'categories': categories,
        'page_title': 'Blog',
        'page_description': 'Stories of hope, updates from the field, and insights into our mission across Africa.'
    }
    return render(request, 'public/news.html', context)



# Blog details
def blog_detail(request, slug):
    """Individual blog post detail page"""
    
    post = get_object_or_404(
        Content,
        slug=slug,
        content_type='blog',
        status='published',
        is_active=True
    )
    
    # Get related posts (same category, excluding current)
    related_posts = Content.objects.filter(
        content_type='blog',
        status='published',
        is_active=True,
        category=post.category
    ).exclude(id=post.id)[:3]
    
    context = {
        'post': post,
        'related_posts': related_posts,
    }
    
    return render(request, 'public/blog_detail.html', context)



# contact
def contact(request):
    """Contact page"""
    return render(request, 'public/contact.html')



# Donate
def donate(request):
    """Donation page"""
    return render(request, 'public/donate.html')

