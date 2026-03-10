from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.http import HttpResponseForbidden
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .forms import ContentForm, UserForm
import json
from .models import *
from django.contrib.auth import authenticate, login, logout
from django.utils.text import slugify
from django.db.models import Max
from django.contrib.auth import update_session_auth_hash
# Create your views here.



def admin_dashboard(request):
    return render(request, 'admin/admin_dashboard.html')

def generate_unique_slug(model, name):
    base_slug = slugify(name)
    slug = base_slug
    counter = 1
    while model.objects.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
    return slug


# views.py


def is_admin(user):
    """Check if user is admin (staff or superuser)"""
    return user.is_staff or user.is_superuser


# Dashboard
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    from donate.models import Donation

    # ======================
    # USERS
    # ======================
    total_users = CustomUsers.objects.count()
    active_users = CustomUsers.objects.filter(is_active=True).count()
    staff_users = CustomUsers.objects.filter(is_staff=True).count()

    # ======================
    # PROGRAMS
    # ======================
    total_programs = Program.objects.count()
    active_programs = Program.objects.filter(status='active').count()
    draft_programs = Program.objects.filter(status='draft').count()

    # ======================
    # CAMPAIGNS
    # ======================
    total_campaigns = Campaign.objects.count()
    active_campaigns = Campaign.objects.filter(status='active').count()
    completed_campaigns = Campaign.objects.filter(status='completed').count()

    # ======================
    # TRANSACTIONS
    # ======================
    total_transactions = Transaction.objects.count()
    successful_transactions = Transaction.objects.filter(status='success').count()
    pending_transactions = Transaction.objects.filter(status='pending').count()
    failed_transactions = Transaction.objects.filter(status='failed').count()

    # ======================
    # DONATIONS
    # ======================
    total_donations = Donation.objects.count()
    paid_donations = Donation.objects.filter(paid=True).count()
    unpaid_donations = Donation.objects.filter(paid=False).count()
    total_donation_amount = sum(d.amount for d in Donation.objects.filter(paid=True))

    context = {
        # Users
        "total_users": total_users,
        "active_users": active_users,
        "staff_users": staff_users,

        # Programs
        "total_programs": total_programs,
        "active_programs": active_programs,
        "draft_programs": draft_programs,

        # Campaigns
        "total_campaigns": total_campaigns,
        "active_campaigns": active_campaigns,
        "completed_campaigns": completed_campaigns,

        # Transactions
        "total_transactions": total_transactions,
        "successful_transactions": successful_transactions,
        "pending_transactions": pending_transactions,
        "failed_transactions": failed_transactions,

        # Donations
        "total_donations": total_donations,
        "paid_donations": paid_donations,
        "unpaid_donations": unpaid_donations,
        "total_donation_amount": total_donation_amount,
    }

    return render(request, 'admin/admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def user_list(request):
    user = request.user
    # USER LIST
    if request.user.is_superuser:
        users = CustomUsers.objects.all().order_by("-date_joined")
    else:
        users = CustomUsers.objects.filter(is_superuser=False).order_by("-date_joined")

    user_instance = None

    # Pagination: 5 users per page
    paginator = Paginator(users, 5)
    page_number = request.GET.get("page")  # ?page=1
    users = paginator.get_page(page_number)

    # EDIT MODE via hidden input
    if request.method == "POST":
        user_id = request.POST.get("user_id")

        if user_id:
            user_instance = get_object_or_404(CustomUsers, id=user_id)

            # 🚫 Staff cannot edit superusers
            if user_instance.is_superuser and not request.user.is_superuser:
                messages.error(request, "You cannot edit a superuser.")
                return redirect("admin_users")

        form = UserForm(
            request.POST,
            instance=user_instance,
            request_user=request.user
        )

        if form.is_valid():
            try:
                form.save()
                messages.success(request, "User updated successfully." if user_id else "User created successfully.", extra_tags="users")
            except Exception as e:
                messages.error(request, f"Error: {str(e)}", extra_tags="users")
            return redirect("admin_users")

    else:
        form = UserForm(request_user=request.user)

    if user.is_superuser:
        total_users = CustomUsers.objects.count()
        active_users = CustomUsers.objects.filter(is_active=True).count()
        staff_users = CustomUsers.objects.filter(is_staff=True).count()
        inactive_users = CustomUsers.objects.filter(is_active=False).count()
    else:
        total_users = CustomUsers.objects.filter(is_superuser=False).count()
        active_users = CustomUsers.objects.filter(is_superuser=False, is_active=True).count()
        staff_users = CustomUsers.objects.filter(is_superuser=False, is_staff=True).count()
        inactive_users = CustomUsers.objects.filter(is_superuser=False, is_active=False).count()

    context = {
        "users": users,
        "form": form,
        'current_user': user,
        'user_count': total_users,
        'active_count': active_users,
        'staff_count': staff_users,
        'inactive_count': inactive_users,
    }
    return render(request, "admin/users_list.html", context)


@login_required
def cms_user_delete(request, user_id):
    user = get_object_or_404(CustomUsers, id=user_id)

    # Permissions
    if request.user.is_staff and not request.user.is_superuser:
        if user.is_superuser:
            return HttpResponseForbidden("Not allowed")
    if request.user == user:
        return HttpResponseForbidden("You cannot delete yourself")
    
    if request.method == "POST":
        user.delete()
        messages.success(request, "User deleted successfully.")
        return redirect("admin_users")

    return render(
        request,
        "admin/partials/user_delete_modal.html",
        {"user": user}
    )





# programs/

@login_required
@user_passes_test(is_admin)
def program_list(request):

    if request.method == 'POST':
        action = request.POST.get('action')
        program_id = request.POST.get('program_id')

        if action == 'create':
            Program.objects.create(
                title=request.POST.get('title'),
                description=request.POST.get('description'),
                featured_image=request.FILES.get('featured_image'),
                category_id=request.POST.get('category'),
                status=request.POST.get('status', 'draft'),
            )
            messages.success(request, "Program created successfully.")
            return redirect('admin_programs')

        if action == 'edit' and program_id:
            program = get_object_or_404(Program, id=program_id)
            program.title = request.POST.get('title')
            program.description = request.POST.get('description')
            program.category_id = request.POST.get('category')
            program.status = request.POST.get('status')

            if request.FILES.get('featured_image'):
                program.featured_image = request.FILES.get('featured_image')

            program.save()
            messages.success(request, "Program updated successfully.")
            return redirect('admin_programs')

        if action == 'delete' and program_id:
            program = get_object_or_404(Program, id=program_id)
            program.delete()
            messages.success(request, "Program deleted successfully.")
            return redirect('admin_programs')

    # =========================
    # LIST + PAGINATION
    # =========================
    programs_qs = Program.objects.select_related('category')

    paginator = Paginator(programs_qs, 5)
    page_number = request.GET.get('page', 1)
    programs = paginator.get_page(page_number)

    # =========================
    # METRICS
    # =========================
    total_programs = Program.objects.count()
    active_programs = Program.objects.filter(status='active').count()
    inactive_programs = Program.objects.filter(status='inactive').count()
    draft_programs = Program.objects.filter(status='draft').count()

    categories = ContentCategory.objects.filter(content_type__in=['program', 'media'])

    context = {
        'programs': programs,
        'categories': categories,

        'total_programs': total_programs,
        'active_programs': active_programs,
        'inactive_programs': inactive_programs,
        'draft_programs': draft_programs,
    }

    return render(request, 'admin/programs.html', context)



@login_required
@user_passes_test(is_admin)
def category_list(request):
    # =========================
    # Handle POST Actions
    # =========================
    if request.method == 'POST':
        action = request.POST.get('action')
        category_id = request.POST.get('category_id')

        if action == 'create':
            name = request.POST.get('name')
            description = request.POST.get('description', '')
            content_type = request.POST.get('content_type')  # NEW
            if content_type not in ['program', 'blog', 'media']:
                messages.error(request, "Invalid content type.")
                return redirect('admin_categories')

            slug = generate_unique_slug(ContentCategory, name)
            ContentCategory.objects.create(
                name=name,
                description=description,
                content_type=content_type,
                slug=slug
            )
            messages.success(request, "Category created successfully.")
            return redirect('admin_categories')

        if action == 'edit' and category_id:
            category = get_object_or_404(ContentCategory, id=category_id)
            category.name = request.POST.get('name')
            category.description = request.POST.get('description', '')
            content_type = request.POST.get('content_type')  # NEW
            if content_type not in ['program', 'blog', 'media']:
                messages.error(request, "Invalid content type.")
                return redirect('admin_categories')

            category.content_type = content_type
            category.save()
            messages.success(request, "Category updated successfully.")
            return redirect('admin_categories')

        if action == 'toggle' and category_id:
            category = get_object_or_404(ContentCategory, id=category_id)
            category.is_active = not category.is_active
            category.save()
            messages.success(request, "Category status updated.")
            return redirect('admin_categories')

        if action == 'delete' and category_id:
            category = get_object_or_404(ContentCategory, id=category_id)
            if category.programs.exists():
                messages.error(
                    request,
                    "Cannot delete category with programs. Please uncategorize programs first."
                )
            else:
                category.delete()
                messages.success(request, "Category deleted successfully.")
            return redirect('admin_categories')

    # =========================
    # GET Request: List + Pagination
    # =========================
    categories_qs = ContentCategory.objects.all().order_by('name')

    # Stats
    total_categories = categories_qs.count()
    active_categories = categories_qs.filter(is_active=True, programs__isnull=False).distinct().count()
    empty_categories = categories_qs.filter(programs__isnull=True).count()
    total_posts = Program.objects.count()

    # Pagination (5 per page)
    paginator = Paginator(categories_qs, 5)
    page_number = request.GET.get('page', 1)
    categories_page = paginator.get_page(page_number)

    context = {
        'categories': categories_page,       # paginated
        'total_categories': total_categories,
        'active_categories': active_categories,
        'empty_categories': empty_categories,
        'categories_counts': {
            'empty': empty_categories,
            'totalPosts': total_posts
        },
        'inactive_categories': categories_qs.filter(is_active=False).count(),
    }
    return render(request, 'admin/categories.html', context)




def user_login(request):
    if request.user.is_authenticated:
        return redirect('admin_dashboard')  # redirect if already logged in

    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Authenticate with custom user model
        user = authenticate(request, email=email, password=password)

        if user is not None:
            if user.is_active:
                login(request, user)
                return redirect('admin_dashboard')
            else:
                messages.error(request, "This account is inactive.")
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "admin/login.html")
    




# -----------------------------
# CONTENT LIST
# -----------------------------
def content_list(request):
    contents_qs = Content.objects.all().order_by('-created_at')

    # Metrics (use full queryset, NOT paginated)
    total = contents_qs.count()
    published = contents_qs.filter(status='published').count()
    drafts = contents_qs.filter(status='draft').count()
    inactive = contents_qs.filter(is_active=False).count()

    # PAGINATION
    paginator = Paginator(contents_qs, 5)  # 10 per page
    page_number = request.GET.get('page')
    contents = paginator.get_page(page_number)

    context = {
        'contents': contents,  # paginated
        'total_contents': total,
        'published_contents': published,
        'draft_contents': drafts,
        'inactive_contents': inactive,
    }

    return render(request, 'admin/content_list.html', context)

# -----------------------------
# CREATE / EDIT CONTENT
# -----------------------------
def content_create(request, pk=None):
    content = get_object_or_404(Content, pk=pk) if pk else None

    if request.method == "POST":
        form = ContentForm(request.POST, request.FILES, instance=content)
        data = request.POST.copy()

        # AUTO TITLE FOR STORY BEFORE FORM VALIDATION
        if data.get("content_type") == "story" and not data.get("title"):
            person = data.get("person_name")
            data["title"] = f"Impact Story - {person}" if person else "Impact Story"

        form = ContentForm(data, request.FILES, instance=content)
        if form.is_valid():
            content = form.save(commit=False)
            content.is_active = bool(request.POST.get('is_active'))
            if request.POST.get('remove_image'):
                content.featured_image.delete(save=False)  # Delete file
                content.featured_image = None
            content.save()

            # HANDLE STORY
            if content.content_type == 'story':
                ImpactStory.objects.update_or_create(
                    content=content,
                    defaults={
                        'person_name': request.POST.get('person_name'),
                        'person_location': request.POST.get('location'),   # FIXED
                        'story_text': request.POST.get('story_text'),
                        'person_picture': request.FILES.get('featured_image'),  # also check this 👇
                    }
                )

            messages.success(request, "Content saved successfully.")
            return redirect('content_list')

        else:
            messages.error(request, "Please fix the errors.")
        print(form.errors)
    else:
        form = ContentForm(instance=content)

    categories = ContentCategory.objects.filter(is_active=True)

    return render(request, 'admin/content_form.html', {
        'form': form,
        'categories': categories,
        'content': content
    })

   

# -----------------------------
# DELETE CONTENT
# -----------------------------
def content_delete(request, pk):
    content = get_object_or_404(Content, pk=pk)

    if request.method == 'POST':
        content.delete()
        messages.success(request, f'Content "{content.title}" deleted successfully.')
        return redirect('content_list')

    # If someone accesses via GET, just redirect back to the content list
    messages.warning(request, "Invalid request for deleting content.")
    return redirect('content_list')






# -----------------------------
# TRANSACTION LISTS
# -----------------------------
def transaction_list(request):
    from donate.models import Donation
    
    transactions = Transaction.objects.select_related('user', 'program').all().order_by('-created_at')

    # filters
    status = request.GET.get('status')
    if status:
        transactions = transactions.filter(status=status)

    # metrics
    total = transactions.count()
    success = transactions.filter(status='success').count()
    pending = transactions.filter(status='pending').count()
    failed = transactions.filter(status='failed').count()
    
    # Calculate total volume from successful transactions
    total_volume = sum(t.amount for t in Transaction.objects.filter(status='success'))

    # Add donation info to each transaction
    transactions_with_donations = []
    for txn in transactions:
        try:
            donation = Donation.objects.get(reference=txn.reference)
            txn.donor_name = donation.full_name
            txn.donor_email = donation.email
            txn.donor_phone = donation.phone
        except Donation.DoesNotExist:
            txn.donor_name = txn.user.username if txn.user else "Unknown"
            txn.donor_email = txn.user.email if txn.user else ""
            txn.donor_phone = ""
        transactions_with_donations.append(txn)

    # pagination
    paginator = Paginator(transactions_with_donations, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'transactions': page_obj,
        'total_transactions': total,
        'successful_transactions': success,
        'pending_transactions': pending,
        'failed_transactions': failed,
        'total_volume': total_volume,
        'current_status': status,
    }

    return render(request, 'admin/transactions_list.html', context)




@login_required
@user_passes_test(lambda u: u.is_staff)
def campaign_list(request):
    campaigns = Campaign.objects.select_related('program').all()

    # =====================
    # CREATE / EDIT
    # =====================
    if request.method == "POST":
        campaign_id = request.POST.get("campaign_id")

        if campaign_id:  # EDIT
            campaign = get_object_or_404(Campaign, id=campaign_id)
        else:  # CREATE
            campaign = Campaign()

        campaign.title = request.POST.get("title")
        campaign.program_id = request.POST.get("program")
        campaign.target_amount = request.POST.get("target_amount")
        campaign.status = request.POST.get("status")

        # Handle image upload
        if 'image' in request.FILES:  # match the input name
            campaign.featured_image = request.FILES['image']

        try:
            campaign.save()
            messages.success(request, "Campaign saved successfully.", extra_tags="campaign")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}", extra_tags="campaign")
        return redirect('campaign_list')

    # =====================
    # DELETE
    # =====================
    delete_id = request.GET.get("delete")
    if delete_id:
        campaign = get_object_or_404(Campaign, id=delete_id)
        campaign.delete()
        messages.success(request, "Campaign deleted.", extra_tags="campaign")
        return redirect('campaign_list')

    # =====================
    # METRICS
    # =====================
    total_campaigns = campaigns.count()
    active_campaigns = campaigns.filter(status='active').count()
    completed_campaigns = campaigns.filter(status='completed').count()
    draft_campaigns = campaigns.filter(status='draft').count()

    # =====================
    # PAGINATION
    # =====================
    paginator = Paginator(campaigns, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        "campaigns": page_obj, 
        'total_campaigns': total_campaigns,
        'active_campaigns': active_campaigns,
        'completed_campaigns': completed_campaigns,
        'draft_campaigns': draft_campaigns,
        'programs': Program.objects.all(),
        'page_obj': page_obj,
    }

    return render(request, 'admin/campaigns_list.html', context)



@login_required
def profile_settings(request):
    user = request.user

    if request.method == "POST":

        # =========================
        # PROFILE UPDATE
        # =========================
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        user.phone_number = request.POST.get("phone_number")

        if request.FILES.get("profile_image"):
            user.profile_image = request.FILES.get("profile_image")

        # =========================
        # PASSWORD UPDATE
        # =========================
        old_password = request.POST.get("old_password")
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")

        if new_password:
            if not user.check_password(old_password):
                messages.error(request, "Old password is incorrect.", extra_tags="profile")
                return redirect("profile_settings")

            if new_password != confirm_password:
                messages.error(request, "Passwords do not match.", extra_tags="profile")
                return redirect("profile_settings")

            user.set_password(new_password)
            user.save()

            update_session_auth_hash(request, user)

            messages.success(request, "Password updated successfully.", extra_tags="profile")
            return redirect("profile_settings")

        user.save()
        messages.success(request, "Profile updated successfully.", extra_tags="profile")
        return redirect("profile_settings")

    return render(request, "admin/profile_settings.html", {
        "user": user
    })

@login_required
def user_logout(request):
    logout(request)
    return redirect('user_login')



# -----------------------------
# DONATIONS LIST
# -----------------------------
@login_required
@user_passes_test(is_admin)
def donation_list(request):
    from donate.models import Donation
    
    donations = Donation.objects.all().order_by('-created_at')

    # Filters
    status_filter = request.GET.get('status')
    payment_method = request.GET.get('payment_method')
    program_filter = request.GET.get('program')

    if status_filter == 'paid':
        donations = donations.filter(paid=True)
    elif status_filter == 'unpaid':
        donations = donations.filter(paid=False)

    if payment_method:
        donations = donations.filter(payment_method=payment_method)

    if program_filter:
        donations = donations.filter(program=program_filter)

    # Metrics
    total_donations = Donation.objects.count()
    paid_donations = Donation.objects.filter(paid=True).count()
    unpaid_donations = Donation.objects.filter(paid=False).count()
    total_amount = sum(d.amount for d in Donation.objects.filter(paid=True))
    
    # Payment method breakdown
    paystack_donations = Donation.objects.filter(payment_method='paystack').count()
    bank_donations = Donation.objects.filter(payment_method='bank').count()

    # Pagination
    paginator = Paginator(donations, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'donations': page_obj,
        'total_donations': total_donations,
        'paid_donations': paid_donations,
        'unpaid_donations': unpaid_donations,
        'total_amount': total_amount,
        'paystack_donations': paystack_donations,
        'bank_donations': bank_donations,
        'current_status': status_filter,
        'current_payment_method': payment_method,
        'current_program': program_filter,
    }

    return render(request, 'admin/donations_list.html', context)


# -----------------------------
# DONATION DETAIL
# -----------------------------
@login_required
@user_passes_test(is_admin)
def donation_detail(request, donation_id):
    from donate.models import Donation
    
    donation = get_object_or_404(Donation, id=donation_id)
    
    context = {
        'donation': donation,
    }
    
    return render(request, 'admin/donation_detail.html', context)
