# -*- coding: utf-8 -*
from cms.api import create_page
from cms.models import PageContent
from cms.toolbar.utils import get_object_edit_url, get_object_preview_url
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from djangocms_alias.models import Alias, AliasContent, Category


def _publish(page, language, user):
    pc = PageContent.admin_manager.filter(page=page, language=language).first()
    pc.versions.first().publish(user)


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

    def test_toolbar_has_no_create_button(self):
        """
        the "Create" (wizard) button is not added at all, in view and edit mode
        (cms 4.1: /en/cms_wizard/create/, cms 5: /en/admin/.../cms_wizard/create/)
        """
        self.client.login(username="fred", password="test")
        page = create_page("test", "base.html", "en", created_by=self.user)
        _publish(page, "en", self.user)
        page_content = PageContent.admin_manager.filter(
            page=page, language="en"
        ).first()

        for url in (page.get_absolute_url(), get_object_edit_url(page_content)):
            response = self.client.get(url, follow=True)
            self.assertEqual(response.status_code, 200)
            # the toolbar did render
            self.assertRegex(str(response.content), r'"/en/admin/password_change/"')
            self.assertNotIn("cms_wizard/create", str(response.content))

    def test_alias_toolbar_renders_without_create_button(self):
        """
        djangocms-alias' toolbar looks up the "Create" button on alias content
        (``[...][0]``), that raised IndexError without the button
        """
        self.client.login(username="fred", password="test")
        category = Category.objects.create(name="test category")
        alias = Alias.objects.create(category=category)
        alias_content = AliasContent.objects.with_user(self.user).create(
            alias=alias,
            name="test alias",
            language="en",
        )

        for url in (
            get_object_edit_url(alias_content),
            get_object_preview_url(alias_content),
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("cms_wizard/create", str(response.content))
