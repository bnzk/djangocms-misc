"""
A project's toolbar, as documented in the README: subclasses the alternate
toolbar, without ``djangocms_misc.alternate_toolbar`` in INSTALLED_APPS
(see settings_subclass_toolbar.py).
"""
from cms.toolbar_pool import toolbar_pool

from djangocms_misc.alternate_toolbar.cms_toolbars import AlternateBasicToolbar

toolbar_pool.unregister(AlternateBasicToolbar)


@toolbar_pool.register
class CustomToolbar(AlternateBasicToolbar):
    def add_more_admin_menu_items(self):
        self.admin_menu.add_sideframe_item("Custom", url="/custom/")
