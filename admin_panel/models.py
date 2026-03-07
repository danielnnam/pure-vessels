from django.db import models
from django.contrib.auth.models import AbstractUser
from django.urls import reverse
from django.utils.text import slugify
from django.conf import settings
# Custom User Model
class CustomUsers(AbstractUser):
    """
    Custom User Model
    - Email is the login field
    - Username auto-generated from email if not provided
    - Supports staff & superuser roles
    """

    username = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )
    email = models.EmailField(
        unique=True
    )
    phone_number = models.CharField(
        max_length=20,
        unique=False
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_joined']
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        if not self.username and self.email:
            self.username = self.email.split('@')[0]
        super().save(*args, **kwargs)




class ContentCategory(models.Model):
    CONTENT_TYPE_CHOICES = [
        ('blog', 'Blog'),
        ('media', 'Media'),
        ('program', 'Program'),
    ]

    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPE_CHOICES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_content_type_display()})"




# Program Model
def program_image_path(instance, filename):
    return f"programs/{instance.slug}/{filename}"


class Program(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    )

    title = models.CharField(
        max_length=200,
        unique=True
    )

    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True,
        db_index=True
    )

    description = models.TextField(
        help_text="Full program details"
    )

    featured_image = models.ImageField(
        upload_to=program_image_path,
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='draft'
    )

    category = models.ForeignKey(
        'ContentCategory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='programs'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Program"
        verbose_name_plural = "Programs"
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            count = 1
            while Program.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{count}"
                count += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('program_detail', kwargs={'slug': self.slug})

    def __str__(self):
        return self.title



class Content(models.Model):
    CONTENT_TYPE_CHOICES = [
        ('blog', 'Blog'),
        ('media', 'Media'),
        ('program', 'Program'),
        ('story', 'Impact Story'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
    ]

    title = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPE_CHOICES)
    category = models.ForeignKey(
        ContentCategory, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        limit_choices_to=models.Q(is_active=True)
    )
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    short_description = models.TextField(blank=True)
    body = models.TextField(blank=True)
    featured_image = models.ImageField(upload_to='content/images/', blank=True, null=True)
    featured_video = models.FileField(upload_to='content/videos/', blank=True, null=True)
    is_active = models.BooleanField(default=True)  # For admin to hide/show content without deleting
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    publish_date = models.DateTimeField(null=True, blank=True)  # Optional: schedule publish

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Auto-generate slug
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def is_draft(self):
        return self.status == 'draft'

    @property
    def is_published(self):
        return self.status == 'published'



class ImpactStory(models.Model):
    content = models.OneToOneField(
        Content,
        on_delete=models.CASCADE,
        related_name='story',
        null=True,
        blank=True
    )

    person_name = models.CharField(max_length=255)
    person_location = models.CharField(max_length=255, blank=True)
    person_picture = models.ImageField(upload_to='impact_stories/', blank=True, null=True)
    story_text = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.person_name} ({self.person_location})"




class Transaction(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('abandoned', 'Abandoned'),
        ('reversed', 'Reversed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    program = models.ForeignKey(
        Program,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    # your internal reference
    reference = models.CharField(max_length=150, unique=True)

    # paystack reference
    gateway_reference = models.CharField(max_length=150, blank=True, null=True)

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default="NGN")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    channel = models.CharField(max_length=50, blank=True, null=True)

    paid_at = models.DateTimeField(null=True, blank=True)

    is_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reference} - {self.status}"
    



# -----------------------------
# DONATION CAMPAIGN
# -----------------------------
def campaign_image_path(instance, filename):
    return f"campaigns/{instance.slug}/{filename}"


class Campaign(models.Model):

    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('paused', 'Paused'),
    )

    program = models.ForeignKey(
        Program,
        on_delete=models.CASCADE,
        related_name='campaigns'
    )

    title = models.CharField(max_length=255)

    slug = models.SlugField(
        unique=True,
        blank=True
    )

    description = models.TextField()

    featured_image = models.ImageField(
        upload_to=campaign_image_path,
        blank=True,
        null=True
    )

    target_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    amount_raised = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            count = 1
            while Campaign.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{count}"
                count += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def progress_percent(self):
        if self.target_amount == 0:
            return 0
        return (self.amount_raised / self.target_amount) * 100
