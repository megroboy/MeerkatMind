from django.conf import settings
from django.middleware.locale import LocaleMiddleware
from django.utils import translation
from django.utils.translation.trans_real import parse_accept_lang_header


# Prefer Russian for these browser languages, including their script variants.
RUSSIAN_FALLBACK = {'az', 'be', 'hy', 'kk', 'ky', 'mo', 'tg', 'tk', 'uk', 'uz'}


def prefers_russian(tag):
    language, *subtags = tag.split('-')
    return language in RUSSIAN_FALLBACK or (language == 'ro' and 'md' in subtags[:2])


class SiteLocaleMiddleware(LocaleMiddleware):
    def process_request(self, request):
        # The source strings are Russian. Use English only as the visitor fallback.
        language = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
        if language not in dict(settings.LANGUAGES):
            language = 'en'
            for tag, quality in parse_accept_lang_header(request.META.get('HTTP_ACCEPT_LANGUAGE', '')):
                if tag == '*':
                    break
                if quality:
                    if prefers_russian(tag):
                        language = 'ru'
                        break
                    try:
                        language = translation.get_supported_language_variant(tag)
                    except LookupError:
                        continue
                    break
        translation.activate(language)
        request.LANGUAGE_CODE = translation.get_language()
