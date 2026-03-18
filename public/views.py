from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponseRedirect
from django.contrib import messages
from admin_panel.models  import Program, Campaign, ImpactStory, Content, ContentCategory
from django.db.models import Prefetch
from django.core.paginator import Paginator
from donate.models import Donation
from donate.forms import DonationForm
from django.conf import settings
from django.core.mail import send_mail
from .models import Newsletter, ContactMessage
import requests
import uuid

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
    """Contact page with form submission"""
    
    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        subject = request.POST.get('subject')
        message_text = request.POST.get('message')
        
        # Save to database
        contact_message = ContactMessage.objects.create(
            name=name,
            email=email,
            phone=phone,
            subject=subject,
            message=message_text
        )
        
        # Send auto-reply email to user
        try:
            user_subject = "Thank You for Contacting Pure Vessels Outreach"
            user_message = f"""
Dear {name},

Thank you for reaching out to Pure Vessels Outreach!

We have received your message regarding "{dict(ContactMessage.SUBJECT_CHOICES).get(subject, subject)}" and our team will review it shortly. We typically respond within 24-48 hours.

Your Message:
{message_text}

In the meantime, feel free to explore our programs and see the impact we're making across Africa at www.purevessels.org

Best regards,
Pure Vessels Outreach Team

---
This is an automated message. Please do not reply to this email.
For urgent matters, call us at +234 123 456 7890
            """
            
            send_mail(
                user_subject,
                user_message,
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=True,
            )
            
            # Send notification to admin
            admin_subject = f"New Contact Form Submission - {subject}"
            admin_message = f"""
New contact form submission received:

Name: {name}
Email: {email}
Phone: {phone}
Subject: {dict(ContactMessage.SUBJECT_CHOICES).get(subject, subject)}

Message:
{message_text}

---
Submitted at: {contact_message.created_at.strftime('%Y-%m-%d %H:%M:%S')}
            """
            
            send_mail(
                admin_subject,
                admin_message,
                settings.DEFAULT_FROM_EMAIL,
                [settings.CONTACT_EMAIL],
                fail_silently=True,
            )
            
            messages.success(request, "Thank you for your message! We'll get back to you soon.")
        except Exception as e:
            messages.success(request, "Your message has been received! We'll get back to you soon.")
        
        return redirect('contact')
    
    return render(request, 'public/contact.html')



# Donate
def donate(request):
    """Donation page with Paystack integration"""
    from admin_panel.models import Campaign
    
    # Get campaign from URL parameter
    campaign_slug = request.GET.get('campaign')
    selected_campaign = None
    if campaign_slug:
        try:
            selected_campaign = Campaign.objects.get(slug=campaign_slug, status='active')
        except Campaign.DoesNotExist:
            pass
    
    if request.method == "POST":
        form = DonationForm(request.POST)

        if form.is_valid():
            donation = form.save(commit=False)
            
            # Link to campaign if provided
            campaign_id = request.POST.get('campaign_id')
            if campaign_id:
                try:
                    donation.campaign = Campaign.objects.get(id=campaign_id)
                except Campaign.DoesNotExist:
                    pass

            reference = str(uuid.uuid4())
            donation.reference = reference
            donation.save()

            # Check payment method
            if donation.payment_method == 'paystack':
                amount = int(donation.amount) * 100  # Paystack uses kobo

                headers = {
                    "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                    "Content-Type": "application/json"
                }

                data = {
                    "email": donation.email,
                    "amount": amount,
                    "reference": reference,
                    "callback_url": request.build_absolute_uri('/donation/verify/')
                }

                try:
                    response = requests.post(
                        "https://api.paystack.co/transaction/initialize",
                        json=data,
                        headers=headers
                    )

                    res = response.json()

                    if res["status"]:
                        return redirect(res["data"]["authorization_url"])
                    else:
                        # Handle Paystack error
                        messages.error(request, f"Payment initialization failed: {res.get('message', 'Unknown error')}")
                        return render(request, "public/failed.html", {"error": res.get("message", "Payment initialization failed")})
                except Exception as e:
                    messages.error(request, f"Error: {str(e)}")
                    return render(request, "public/failed.html", {"error": str(e)})
            
            elif donation.payment_method == 'bank':
                # For bank transfer, show success page with instructions
                return render(request, "public/success.html", {"bank_transfer": True, "donation": donation})
        else:
            # Form validation errors
            messages.error(request, "Please correct the errors in the form.")
    else:
        form = DonationForm()

    return render(request, 'public/donate.html', {
        "form": form,
        "selected_campaign": selected_campaign
    })



# Verify Payment
def verify_payment(request):
    """Verify Paystack payment"""
    from admin_panel.models import Transaction, Program
    from django.utils import timezone
    
    reference = request.GET.get('reference')
    
    if not reference:
        return render(request, "public/failed.html", {"error": "No reference provided"})

    headers = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"
    }

    url = f"https://api.paystack.co/transaction/verify/{reference}"

    try:
        response = requests.get(url, headers=headers)
        res = response.json()

        if res["status"] and res["data"]["status"] == "success":
            # Update donation status
            donation = Donation.objects.get(reference=reference)
            donation.paid = True
            donation.save()

            # Create Transaction record for admin tracking
            paystack_data = res["data"]
            
            # Get program if specified
            program = None
            if donation.program:
                # Map donation program choice to actual Program
                program_mapping = {
                    'feeding': 'Feeding Program',
                    'education': 'Education Support',
                    'medical': 'Medical Outreach',
                    'orphanage': 'Orphanage Care',
                    'emergency': 'Emergency Relief',
                }
                program_title = program_mapping.get(donation.program)
                if program_title:
                    program = Program.objects.filter(title__icontains=program_title.split()[0]).first()
            
            # Create or update transaction
            Transaction.objects.update_or_create(
                reference=reference,
                defaults={
                    'gateway_reference': paystack_data.get('reference'),
                    'amount': donation.amount,
                    'currency': paystack_data.get('currency', 'NGN'),
                    'status': 'success',
                    'channel': paystack_data.get('channel'),
                    'paid_at': timezone.now(),
                    'is_verified': True,
                    'program': program,
                }
            )

            return render(request, "public/success.html", {"donation": donation})
        else:
            # Payment failed - update transaction
            try:
                donation = Donation.objects.get(reference=reference)
                Transaction.objects.update_or_create(
                    reference=reference,
                    defaults={
                        'amount': donation.amount,
                        'status': 'failed',
                        'is_verified': False,
                    }
                )
            except:
                pass
            
            return render(request, "public/failed.html", {"error": "Payment verification failed"})
    
    except Donation.DoesNotExist:
        return render(request, "public/failed.html", {"error": "Donation not found"})
    except Exception as e:
        return render(request, "public/failed.html", {"error": str(e)})



# Newsletter Subscription
def newsletter_subscribe(request):
    """Handle newsletter subscription"""
    
    if request.method == "POST":
        email = request.POST.get('email')
        
        if email:
            # Check if already subscribed
            if Newsletter.objects.filter(email=email).exists():
                messages.info(request, "You're already subscribed to our newsletter!")
            else:
                # Create subscription
                Newsletter.objects.create(email=email)
                
                # Send confirmation email
                try:
                    subject = "Welcome to Pure Vessels Outreach Newsletter!"
                    message = f"""
Dear Subscriber,

Thank you for subscribing to the Pure Vessels Outreach newsletter!

You'll now receive regular updates about:
✓ Our latest programs and campaigns
✓ Impact stories from the field
✓ Ways to get involved and make a difference
✓ Upcoming events and volunteer opportunities

We're excited to have you as part of our community working to transform lives across Africa.

Stay connected:
Website: www.purevessels.org
Facebook: @purevessels
Instagram: @purevessels
Twitter: @purevessels

Best regards,
Pure Vessels Outreach Team

---
You're receiving this email because you subscribed to our newsletter.
To unsubscribe, please contact us at info@purevessels.org
                    """
                    
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [email],
                        fail_silently=True,
                    )
                    
                    messages.success(request, "Thank you for subscribing! Check your email for confirmation.")
                except Exception as e:
                    messages.success(request, "Thank you for subscribing to our newsletter!")
        else:
            messages.error(request, "Please provide a valid email address.")
    
    return redirect('home')
