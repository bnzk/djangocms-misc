"""Settings that need to be set in order to run the tests."""
import logging
import os

DEBUG = True

logging.getLogger("factory").setLevel(logging.WARN)

SITE_ID = 1
CMS_CONFIRM_VERSION4 = True

# from selenium.webdriver.firefox import webdriver
# from selenium.webdriver.phantomjs import webdriver
# SELENIUM_WEBDRIVER = webdriver

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

APP_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "db.sqlite",
    }
}

X_FRAME_OPTIONS = "SAMESITE"

LANGUAGE_CODE = "en"
LANGUAGES = (
    (
        "en",
        "English",
    ),
    (
        "de",
        "Deutsch",
    ),
    (
        "fr",
        "Frentsch",
    ),
)

# enable this if you think cache might screw something up.
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
#     }
# }

ROOT_URLCONF = "djangocms_misc.tests.urls"

MEDIA_ROOT = os.path.join(APP_ROOT, "tests/test_app_media")
MEDIA_URL = "/media/"
STATIC_URL = "/static/"
STATIC_ROOT = os.path.join(APP_ROOT, "../test_app_static")
STATICFILES_DIRS = (os.path.join(APP_ROOT, "static"),)

# own settings!
DJANGOCMS_MISC_UNTRANSLATED_PLACEHOLDERS = "en"
DJANGOCMS_MISC_GET_FROM_PAGE_CONTENT = {
    "video_id": {
        "placeholders": ("Inhalt",),
        "plugins": {
            "YoutubeVideoPlugin": ["video_id"],
        },
    },
    "image": {
        "placeholders": ("Inhalt",),
        "plugins": {
            "ImagePlugin": ("image", "preview_image"),
            "HeaderPlugin": ("image",),
        },
    },
    "text": {
        "placeholders": ("translated_placeholder", "untranslated_placeholder"),
        "plugins": {
            "TestPlugin": ("field1",),
        },
    },
}

CMS_PLACEHOLDER_CONF = {
    "translated_placeholder": {
        "language_fallback": False,
    },
    "untranslated_placeholder": {
        "language_fallback": False,
        # 'untranslated': True,  # legacy version
        "untranslated": "en",
    },
    "editmode_fallback_placeholder": {
        "language_fallback": True,
        "editmode_language_fallback": True,
    },
}

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # 'DIRS': [],
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",
                "django.template.context_processors.request",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "sekizai.context_processors.sekizai",
                "cms.context_processors.cms_settings",
                "djangocms_misc.basic.context_processors.get_env",
            ],
            "loaders": [
                "django.template.loaders.filesystem.Loader",
                "django.template.loaders.app_directories.Loader",
                # 'django.template.loaders.eggs.Loader',
            ],
        },
    },
]

CMS_TEMPLATES = (("base.html", "Default"),)

CMS_PERMISSION = True

COVERAGE_REPORT_HTML_OUTPUT_DIR = os.path.join(os.path.join(APP_ROOT, "tests/coverage"))
COVERAGE_MODULE_EXCLUDES = [
    "tests$",
    "settings$",
    "urls$",
    "locale$",
    "migrations",
    "fixtures",
    "admin$",
    "django_extensions",
]

EXTERNAL_APPS = [
    # modeltranslation must come before any app whose admin uses TranslationAdmin,
    # so its ready() registers translations before admin autodiscovery runs
    # (djangocms-versioning >=2.5 triggers admin.autodiscover() from cms ready()).
    "modeltranslation",
    # 'django.contrib.admindocs',
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django.contrib.sites",
    # cms
    "sekizai",
    "treebeard",
    "cms",
    "djangocms_versioning",
    "djangocms_alias",
    "djangocms_link",
    "djangocms_text_ckeditor",
    "djangocms_admin_style",
    "menus",
    "filer",
    # 'hvad',
    # 'ckeditor',
    "easy_thumbnails",
    "django.contrib.admin",
]

INTERNAL_APPS = [
    "djangocms_misc.global_untranslated_placeholder",
    "djangocms_misc.basic",
    "djangocms_misc.admin_style",
    "djangocms_misc.alternate_toolbar",
    "djangocms_misc.tests.test_app",
]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "cms.middleware.user.CurrentUserMiddleware",
    "cms.middleware.page.CurrentPageMiddleware",
    "cms.middleware.toolbar.ToolbarMiddleware",
    "djangocms_misc.global_untranslated_placeholder.middleware.EditModeDefaultLanguageMiddleware",
    "cms.middleware.language.LanguageCookieMiddleware",
    # Uncomment the next line for simple clickjacking protection:
    "djangocms_misc.basic.middleware.RedirectFirstSubpageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

INSTALLED_APPS = INTERNAL_APPS + EXTERNAL_APPS
COVERAGE_MODULE_EXCLUDES += EXTERNAL_APPS

SECRET_KEY = "foobarXXXxxsvXY"
