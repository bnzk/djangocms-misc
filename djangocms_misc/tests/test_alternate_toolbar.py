# -*- coding: utf-8 -*
from cms.api import create_page
from cms.models import PageContent
from cms.toolbar.items import ButtonList
from cms.toolbar.utils import get_object_edit_url, get_object_preview_url
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.utils import translation
from djangocms_alias.models import Alias, AliasContent, Category


def _publish(page, language, user):
    pc = PageContent.admin_manager.filter(page=page, language=language).first()
    pc.versions.first().publish(user)


def _button_names(response):
    """
    names of all toolbar buttons (Publish, Preview, View Published, ...)
    """
    toolbar = response.wsgi_request.toolbar
    with translation.override("en"):
        return [
            str(button.name)
            for result in toolbar.find_items(ButtonList)
            for button in result.item.buttons
        ]


class AlternateToolbarTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_superuser(
            username="fred",
            password="test",
            email="test@test.fred",
        )

    def tearDown(self):
        pass

    @override_settings(DEBUG=True)
    def test_toolbar_renders_without_pages(self):
        """
        weird recursion bug, only when DEBUG=True and without any pages
        edge case, but annonying when setting up a new site
        """
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.client.login(username="fred", password="test")
        response = self.client.get("/en/admin/")
        self.assertEqual(response.status_code, 200)
        response = self.client.get("/en/?edit")
        self.assertEqual(response.status_code, 200)
        response = self.client.get("/en/not-existing-at-all/")
        self.assertEqual(response.status_code, 404)

    def test_toolbar_renders_has_links(self):
        """
        basic tests. check for some links and if it renders at all
        """
        self.client.login(username="fred", password="test")
        page = create_page("test", "base.html", "en", created_by=self.user)
        _publish(page, "en", self.user)

        url = page.get_absolute_url()
        response = self.client.get(url)
        self.assertRegex(str(response.content), r'"/en/admin/auth/"')
        self.assertRegex(str(response.content), r'"/en/admin/password_change/"')

    def _create_page(self, published=True, draft=True):
        """
        returns the page and its latest PageContent (a draft, if ``draft``)
        """
        page = create_page("test", "base.html", "en", created_by=self.user)
        content = PageContent.admin_manager.filter(page=page, language="en").first()
        if published:
            _publish(page, "en", self.user)
            if draft:
                content = content.versions.first().copy(self.user).content
        return page, content

    def _get(self, url, edit_mode):
        self.client.login(username="fred", password="test")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # no redirect to preview: edit mode is really rendered
        self.assertEqual(response.wsgi_request.toolbar.edit_mode_active, edit_mode)
        return response

    def test_toolbar_has_no_create_button(self):
        """
        the "Create" (wizard) button is not added at all, in view and edit mode
        """
        page, draft = self._create_page()
        response = self._get(page.get_absolute_url(), edit_mode=False)
        self.assertNotIn("Create", _button_names(response))
        response = self._get(get_object_edit_url(draft), edit_mode=True)
        self.assertIn("Publish", _button_names(response))
        self.assertNotIn("Create", _button_names(response))

    def test_no_preview_button_where_view_published_is_shown(self):
        """
        edit mode of a published page: "View Published" replaces "Preview"
        """
        page, draft = self._create_page()
        response = self._get(get_object_edit_url(draft), edit_mode=True)
        self.assertIn("View Published", _button_names(response))
        self.assertNotIn("Preview", _button_names(response))

    def test_preview_button_kept_without_view_published(self):
        """
        never published page: no "View Published", so "Preview" stays
        (otherwise there is no way out of edit mode)
        """
        page, draft = self._create_page(published=False)
        response = self._get(get_object_edit_url(draft), edit_mode=True)
        self.assertNotIn("View Published", _button_names(response))
        self.assertIn("Preview", _button_names(response))

    def test_alias_toolbar_renders_without_create_button(self):
        """
        djangocms-alias' toolbar looks up the "Create" button on alias content
        (``[...][0]``), that raised IndexError without the button. no
        "View Published" for aliases, so "Preview" stays in edit mode
        """
        category = Category.objects.create(name="test category")
        alias = Alias.objects.create(category=category)
        alias_content = AliasContent.objects.with_user(self.user).create(
            alias=alias,
            name="test alias",
            language="en",
        )

        response = self._get(get_object_edit_url(alias_content), edit_mode=True)
        self.assertNotIn("Create", _button_names(response))
        self.assertIn("Preview", _button_names(response))
        response = self._get(get_object_preview_url(alias_content), edit_mode=False)
        self.assertNotIn("Create", _button_names(response))
