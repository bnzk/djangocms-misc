"""
Regression tests: djangocms-alias content under the untranslated addon.

djangocms-alias resolves AliasContent by ``get_language()``. Under the addon
alias content only exists in the default language, so before the
``Alias.get_content`` patch a non-default-language page rendered every alias
empty — while the surrounding (swapped) page placeholder rendered fine.
Found in production: an alias-embedded event block visible on /de/ (default)
but silently missing on /en/.
"""
from cms.api import add_plugin, create_page, create_page_content
from cms.models import PageContent
from cms.utils.placeholder import get_placeholder_from_slot
from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.utils import translation
from djangocms_alias.models import Alias, AliasContent, Category

from djangocms_misc.tests.test_app.cms_plugins import TestPlugin

ALIAS_TEXT = "alias text from default language"


def _get_pagecontent(page, language):
    return PageContent.admin_manager.filter(page=page, language=language).first()


def _publish(content, user):
    content.versions.first().publish(user)


class AliasUntranslatedTests(TestCase):
    """Test settings: LANGUAGE_CODE / DJANGOCMS_MISC_UNTRANSLATED_PLACEHOLDERS = en."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_superuser(
            username="fred",
            password="test",
            email="test@test.fred",
        )
        cache.clear()

    def tearDown(self):
        # the cms page/placeholder cache (LocMem) survives across tests;
        # never leave rendered pages behind for other test modules
        cache.clear()
        # the test client leaves the last request's language (de) active
        # thread-wide; other tests call get_absolute_url() without a language
        # and expect /en/ URLs
        translation.activate(settings.LANGUAGE_CODE)

    def _create_alias(self, language="en"):
        category = Category.objects.create(name="test category")
        alias = Alias.objects.create(category=category)
        content = AliasContent.objects.with_user(self.user).create(
            alias=alias,
            name="test alias",
            language=language,
        )
        placeholder = get_placeholder_from_slot(
            content.placeholders, AliasContent.placeholder_slotname
        )
        plugin = add_plugin(placeholder, TestPlugin, language)
        plugin.field1_en = ALIAS_TEXT
        plugin.save()
        _publish(content, self.user)
        return alias

    def _create_page_with_alias_plugin(self, alias):
        page = create_page("alias_page_en", "base.html", "en", created_by=self.user)
        create_page_content("de", "alias_page_de", page, created_by=self.user)
        en_pc = _get_pagecontent(page, "en")
        de_pc = _get_pagecontent(page, "de")
        placeholder_en = en_pc.get_placeholders().get(slot="untranslated_placeholder")
        add_plugin(placeholder_en, "Alias", "en", alias=alias)
        _publish(en_pc, self.user)
        _publish(de_pc, self.user)
        return page

    def test_get_content_resolves_default_language_for_any_language(self):
        alias = self._create_alias()
        # explicit non-default language and implicit (get_language()) both
        # resolve to the only — default-language — content
        self.assertIsNotNone(alias.get_content(language="de"))
        self.assertEqual(alias.get_content(language="de").language, "en")
        self.assertIsNotNone(alias.get_placeholder(language="de"))

    def test_alias_renders_on_non_default_language_page(self):
        alias = self._create_alias()
        page = self._create_page_with_alias_plugin(alias)

        cache.clear()
        response = self.client.get(page.get_absolute_url("en"))
        self.assertContains(response, ALIAS_TEXT)

        # The page placeholder is swapped to the en sibling by the renderer
        # patch; the alias inside it must resolve its en-only content too.
        # Clear the cache first: the placeholder cache is keyed by the forced
        # default language, so the /en/ render above would otherwise satisfy
        # the /de/ render from cache and mask a broken alias lookup.
        cache.clear()
        response = self.client.get(page.get_absolute_url("de"))
        self.assertContains(response, ALIAS_TEXT)

    @override_settings(DJANGOCMS_MISC_UNTRANSLATED_PLACEHOLDERS=None)
    def test_addon_disabled_keeps_per_language_lookup(self):
        alias = self._create_alias()
        self.assertIsNotNone(alias.get_content(language="en"))
        self.assertIsNone(alias.get_content(language="de"))
