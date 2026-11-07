from cms.cms_toolbars import (
    ADMIN_MENU_IDENTIFIER,
    ADMINISTRATION_BREAK,
    BasicToolbar,
    PlaceholderToolbar,
)
from cms.toolbar_pool import toolbar_pool
from cms.utils.urlutils import admin_reverse
from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_permission_codename, get_user_model
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from djangocms_misc.utils.edit_mode import is_edit_or_build_mode

USER_MENU_IDENTIFIER = "user-menu"
CLIPBOARD_MENU_IDENTIFIER = "clipboard-menu"


toolbar_pool.unregister(BasicToolbar)


def _no_wizard_button(self):
    """
    The alternate toolbar has no "Create" (wizard) button; pages are added
    through the page menu. Patched on the class, so it also covers
    djangocms-versioning's VersioningToolbar, whatever the app load order.
    """


PlaceholderToolbar.add_wizard_button = _no_wizard_button


_original_add_preview_button = PlaceholderToolbar.add_preview_button


def _view_published_is_shown(placeholder_toolbar):
    """
    Same conditions as djangocms-versioning's
    VersioningToolbar._add_view_published_button (a PageContent always has a
    live URL, so that check is left out).
    """
    toolbar = placeholder_toolbar.toolbar
    if not (toolbar.edit_mode_active or toolbar.preview_mode_active):
        return False
    if not hasattr(placeholder_toolbar, "_get_published_page_version"):
        # no djangocms-versioning
        return False
    if not placeholder_toolbar._is_versioned():
        return False
    return placeholder_toolbar._get_published_page_version() is not None


def _add_preview_button(self):
    """
    No "Preview" button where djangocms-versioning shows "View Published"
    (edit mode of a published page): edit mode looks nearly the same, and the
    live page is one click away. Everywhere else (draft-only pages, aliases
    and other content, no versioning) it stays, often as the only way out of
    edit mode. Also covers versioning's own preview button (it calls this
    method). The preview endpoint itself is untouched.
    """
    if not _view_published_is_shown(self):
        _original_add_preview_button(self)


PlaceholderToolbar.add_preview_button = _add_preview_button


@toolbar_pool.register
class AlternateBasicToolbar(BasicToolbar):
    def add_crud_menu_item(self, app, model, menu=None, label=None, view="changelist"):
        if not menu:
            menu = self.admin_menu
        if not label:
            label = model
        if self.request.user.has_perm("{}.view_{}".format(app, model)):
            menu.add_sideframe_item(
                label,
                url=reverse("admin:{}_{}_{}".format(app, model, view)),
            )

    def populate(self):
        # still dont know why this if!?
        if not self.page:
            self.init_from_request()
            self.clipboard = self.request.toolbar.user_settings.clipboard
            self.add_user_menu()
            self.add_admin_menu()
            self.add_clipboard_menu()
            self.add_language_menu()

    def add_user_menu(self):
        # menu
        self.user_menu = self.toolbar.get_or_create_menu(
            USER_MENU_IDENTIFIER,
            _("User"),
            position=0,
        )
        # buttons / items
        self.user_menu.add_sideframe_item(
            _("Change Password"),
            url=admin_reverse("password_change"),
        )
        self.user_menu.add_sideframe_item(
            _("User settings"),
            url=admin_reverse("cms_usersettings_change"),
        )
        self.add_logout_button(self.user_menu)

    def add_admin_menu(self):
        # menu
        self.admin_menu = self.toolbar.get_or_create_menu(
            ADMIN_MENU_IDENTIFIER,
            _("Administration"),
            position=1,
        )
        # buttons / items (pages are added automagically, in PageToolbar!)
        if "filer" in settings.INSTALLED_APPS:
            self.admin_menu.add_sideframe_item(
                _("Files"), url=admin_reverse("filer_folder_changelist")
            )
        # in between
        self.add_more_admin_menu_items()
        # end
        self.admin_menu.add_break(ADMINISTRATION_BREAK, position=199)
        self.add_user_group_button(self.admin_menu, position=200)
        self.admin_menu.add_sideframe_item(
            _("Administration"), url=admin_reverse("index"), position=200
        )

    # override
    def add_more_admin_menu_items(self):
        pass

    def add_user_group_button(self, parent, position=200):
        User = get_user_model()
        if User in admin.site._registry:
            opts = User._meta
            if self.request.user.has_perm(
                "%s.%s" % (opts.app_label, get_permission_codename("change", opts))
            ):
                user_group_changelist_url = admin_reverse(
                    "app_list", args=(opts.app_label,)
                )
                parent.add_sideframe_item(
                    _("Users & Groups"),
                    url=user_group_changelist_url,
                    position=position,
                )

    def add_clipboard_menu(self):
        edit_build = is_edit_or_build_mode(self.toolbar)
        # menu
        self.clipboard_menu = self.toolbar.get_or_create_menu(
            CLIPBOARD_MENU_IDENTIFIER,
            _("Clipboard"),
            position=-1,
            disabled=not edit_build,
        )
        # buttons / items
        # if self.toolbar.edit_mode or getattr(self.toolbar, 'build_mode', None):
        # new, testing for preventing a recursion error!
        if edit_build and getattr(self.request, "current_page", None):
            # True if the clipboard exists and there's plugins in it.
            if getattr(self, "get_clipboard_plugins", None):
                # cms up to 4.4.6
                if getattr(self, "clipboard_plugin_prevent_recursion", None):
                    # recursive loop, when empty clipboard?!
                    clipboard_is_bound = False
                else:
                    self.clipboard_plugin_prevent_recursion = True
                    clipboard_is_bound = self.get_clipboard_plugins().exists()
            else:
                clipboard_is_bound = self.toolbar.clipboard_plugin
            self.clipboard_menu.add_link_item(
                _("Clipboard..."),
                url="#",
                extra_classes=["cms-clipboard-trigger"],
                disabled=not clipboard_is_bound,
            )
            self.clipboard_menu.add_link_item(
                _("Clear clipboard"),
                url="#",
                extra_classes=["cms-clipboard-empty"],
                disabled=not clipboard_is_bound,
            )


# djangocms-alias' toolbar looks up the "Create" button to enable it
# (``[...][0]``), and fails with IndexError without it: nothing to enable.
# At the end of the module, so AlternateBasicToolbar stays ahead of
# AliasToolbar in the toolbar pool, as before.
if apps.is_installed("djangocms_alias"):
    from djangocms_alias.cms_toolbars import AliasToolbar

    AliasToolbar.enable_create_wizard_button = _no_wizard_button
