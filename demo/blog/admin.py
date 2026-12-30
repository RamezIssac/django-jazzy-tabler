from decimal import Decimal

from django import forms
from django.contrib import admin

from jazzy_tabler.widgets import JazzySelect

from .models import Author, Category, Comment, Post, Sponsorship, SponsorshipLine, Tag


class PostInlineForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = "__all__"
        widgets = {"status": JazzySelect}


class PostInline(admin.TabularInline):
    """Tabular inline: the tabular template, a foreign key select with related links and select2."""

    model = Post
    form = PostInlineForm
    fields = ("title", "author", "status", "is_featured", "published_at")
    extra = 1


class AuthoredPostInline(admin.TabularInline):
    """Tabular inline whose foreign key is an autocomplete field (select2 "admin-autocomplete" theme)."""

    model = Post
    fields = ("title", "category", "status", "views", "published_at")
    autocomplete_fields = ["category"]
    extra = 1


class CommentInlineForm(forms.ModelForm):
    """A comment's text box two rows high."""

    class Meta:
        """The text field's widget with rows=2."""

        model = Comment
        fields = "__all__"
        widgets = {"text": admin.widgets.AdminTextareaWidget(attrs={"rows": 2})}


class CommentInline(admin.StackedInline):
    """Stacked inline: exercises the stacked inline template."""

    model = Comment
    form = CommentInlineForm
    fields = ("author_name", "text")
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    inlines = [PostInline]


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("name", "email")
    search_fields = ("name", "email")
    inlines = [AuthoredPostInline]


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "author", "status", "is_featured", "views", "published_at")
    list_filter = ("status", "is_featured", "category", "published_at")
    search_fields = ("title", "body")
    date_hierarchy = "published_at"
    autocomplete_fields = ["category"]
    filter_horizontal = ["tags"]
    list_per_page = 10
    inlines = [CommentInline]


class SponsorshipLineInline(admin.TabularInline):
    """Tabular inline: decimal inputs, a read-only total, no delete column for saved lines, a cap on the lines."""

    model = SponsorshipLine
    fields = ("description", "quantity", "price", "total")
    readonly_fields = ("total",)
    extra = 1
    max_num = 5
    can_delete = False

    def total(self, line: SponsorshipLine) -> Decimal:
        """The line's quantity times its price."""
        return line.quantity * line.price


@admin.register(Sponsorship)
class SponsorshipAdmin(admin.ModelAdmin):
    """Several fields on one line: two selects, a select with a date and time, a decimal with a number and a
    checkbox, a text with a number whose label is long."""

    list_display = ("title", "sponsor", "amount", "starts_at")
    fields = ("title", ("sponsor", "category"), ("post", "starts_at"), ("amount", "slots", "is_paid"),
              ("reference", "tax_rate"))
    autocomplete_fields = ["category"]
    inlines = [SponsorshipLineInline]
