from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import LoanProduct


class StaticViewSitemap(Sitemap):
    """Sitemap for static pages"""
    priority = 0.5
    changefreq = 'weekly'

    def items(self):
        return ['lesedi_home', 'personal_loan', 'cash_advances', 'pay_day_loan', 'about_us', 'contact']

    def location(self, item):
        return reverse(item)


class LoanProductSitemap(Sitemap):
    """Sitemap for loan products"""
    changefreq = 'monthly'
    priority = 0.8

    def items(self):
        return LoanProduct.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse('loan_product_detail', kwargs={'slug': obj.slug})
