# -*- coding: utf-8 -*
import json
import os
import subprocess
import sys

from cms.api import create_page
from cms.cms_toolbars import (
    ADMIN_MENU_IDENTIFIER,
    LANGUAGE_MENU_IDENTIFIER,
    BasicToolbar,
    PageToolbar,
)
from cms.models import PageContent
from cms.toolbar.items import ButtonList
from cms.toolbar.utils import get_object_edit_url, get_object_preview_url
from cms.toolbar_pool import toolbar_pool
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.utils import translation
from djangocms_alias.models import Alias, AliasContent, Category

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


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


def _menu_item_names(response, identifier):
    menu = response.wsgi_request.toolbar.get_menu(identifier)
    with translation.override("en"):
        return [str(item.name) for item in menu.items if hasattr(item, "name")]


def _toolbar_classes():
    """
    imported here, after the toolbar discovery, as in a project
    """
    toolbar_pool.get_toolbars()
    from djangocms_alias.cms_toolbars import AliasToolbar
    from djangocms_versioning.cms_toolbars import VersioningBasicToolbar

    from djangocms_misc.alternate_toolbar.cms_toolbars import AlternateBasicToolbar

    return AlternateBasicToolbar, AliasToolbar, VersioningBasicToolbar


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

    def _assert_in_basic_toolbar_slot(self, toolbar):
        AlternateBasicToolbar, AliasToolbar, VersioningBasicToolbar = _toolbar_classes()
        toolbars = list(toolbar_pool.get_toolbars().values())
        page_toolbar_position = next(
            i for i, cls in enumerate(toolbars) if issubclass(cls, PageToolbar)
        )
        self.assertEqual(toolbars.index(toolbar), page_toolbar_position - 1)
        self.assertLess(toolbars.index(toolbar), toolbars.index(AliasToolbar))
        self.assertNotIn(BasicToolbar, toolbars)
        self.assertNotIn(VersioningBasicToolbar, toolbars)

    def test_in_basic_toolbar_slot(self):
        """
        replaces (versioning's) basic toolbar in its slot, before the page and
        alias toolbars, that change its admin and language menus
        """
        AlternateBasicToolbar, AliasToolbar, VersioningBasicToolbar = _toolbar_classes()
        self._assert_in_basic_toolbar_slot(AlternateBasicToolbar)
        self.assertTrue(issubclass(AlternateBasicToolbar, VersioningBasicToolbar))

    def test_language_menu_changed_by_page_toolbar(self):
        """
        versioning's language menu (only existing translations, stock cms
        lists all languages), and it exists when the (versioning) page toolbar
        runs, that adds "Add Translation"
        """
        page, draft = self._create_page()
        response = self._get(get_object_edit_url(draft), edit_mode=True)
        names = _menu_item_names(response, LANGUAGE_MENU_IDENTIFIER)
        self.assertEqual(names[0], "English")
        self.assertNotIn("Deutsch", names)
        self.assertIn("Add Translation", names)

    def test_subclass_keeps_basic_toolbar_slot(self):
        """
        subclassed the documented way (unregister, then register): appended to
        the pool, it ran after djangocms-alias' toolbar, that crashed (no
        administration break in the admin menu yet)
        """
        AlternateBasicToolbar, AliasToolbar, VersioningBasicToolbar = _toolbar_classes()
        self.addCleanup(setattr, toolbar_pool, "toolbars", toolbar_pool.toolbars)
        toolbar_pool.toolbars = toolbar_pool.toolbars.copy()
        toolbar_pool.unregister(AlternateBasicToolbar)

        @toolbar_pool.register
        class CustomToolbar(AlternateBasicToolbar):
            def add_more_admin_menu_items(self):
                self.admin_menu.add_sideframe_item("Custom", url="/custom/")

        self._assert_in_basic_toolbar_slot(CustomToolbar)
        page, draft = self._create_page()
        self._get(page.get_absolute_url(), edit_mode=False)
        self._get(get_object_preview_url(draft), edit_mode=False)
        response = self._get(get_object_edit_url(draft), edit_mode=True)
        self.assertIn("Custom...", _menu_item_names(response, ADMIN_MENU_IDENTIFIER))
        self.assertIn("Aliases...", _menu_item_names(response, ADMIN_MENU_IDENTIFIER))
        self.assertIn(
            "Add Translation", _menu_item_names(response, LANGUAGE_MENU_IDENTIFIER)
        )
        # no "Create", and "View Published" instead of "Preview", as without subclass
        self.assertNotIn("Create", _button_names(response))
        self.assertIn("View Published", _button_names(response))
        self.assertNotIn("Preview", _button_names(response))

    def test_subclass_without_app_installed(self):
        """
        a project subclassing the alternate toolbar in its own cms_toolbars.py,
        without ``djangocms_misc.alternate_toolbar`` in INSTALLED_APPS: importing
        the module is enough. Own process, as the test settings install the app.
        """
        script = (
            "import json, django; django.setup()\n"
            "from cms.cms_toolbars import PageToolbar, PlaceholderToolbar\n"
            "from cms.toolbar_pool import toolbar_pool\n"
            "toolbars = list(toolbar_pool.get_toolbars().items())\n"
            "print(json.dumps({\n"
            "  'names': [name for name, cls in toolbars],\n"
            "  'page_toolbar_position': next(\n"
            "    i for i, (name, cls) in enumerate(toolbars)\n"
            "    if issubclass(cls, PageToolbar)),\n"
            "  'buttons': sorted({\n"
            "    (cls.add_wizard_button.__name__, cls.add_preview_button.__name__)\n"
            "    for name, cls in toolbars if issubclass(cls, PlaceholderToolbar)}),\n"
            "}))\n"
        )
        env = dict(
            os.environ,
            DJANGO_SETTINGS_MODULE="djangocms_misc.tests.settings_subclass_toolbar",
            PYTHONPATH=os.pathsep.join(
                filter(None, [ROOT, os.environ.get("PYTHONPATH")])
            ),
        )
        result = subprocess.run(
            [sys.executable, "-c", script],
            env=env,
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout.strip().splitlines()[-1])
        custom = (
            "djangocms_misc.tests.test_app.subclass_toolbar_app"
            ".cms_toolbars.CustomToolbar"
        )
        alternate = (
            "djangocms_misc.alternate_toolbar.cms_toolbars.AlternateBasicToolbar"
        )
        names = data["names"]
        # in the basic toolbar slot, the only basic toolbar
        self.assertEqual(names.index(custom), data["page_toolbar_position"] - 1)
        self.assertNotIn(alternate, names)
        self.assertNotIn("cms.cms_toolbars.BasicToolbar", names)
        self.assertNotIn(
            "djangocms_versioning.cms_toolbars.VersioningBasicToolbar", names
        )
        # no "Create", "Preview" only where "View Published" is not shown
        self.assertEqual(
            data["buttons"], [["_no_wizard_button", "_add_preview_button"]]
        )
