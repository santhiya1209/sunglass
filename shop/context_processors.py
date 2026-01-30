from .models import FooterSettings, LegalPage

def footer_context(request):
    try:
        footer_settings = FooterSettings.objects.get()
    except FooterSettings.DoesNotExist:
        footer_settings = None

    legal_pages = LegalPage.objects.all()

    return {
        'footer_settings': footer_settings,
        'legal_pages': legal_pages,
    }
