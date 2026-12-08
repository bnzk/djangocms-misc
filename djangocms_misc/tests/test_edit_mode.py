from types import SimpleNamespace

from django.test import SimpleTestCase

from djangocms_misc.utils.edit_mode import is_edit_mode, is_edit_or_build_mode


class EditModeTests(SimpleTestCase):
    """
    0.3.0 expects a request, before (and djangocms-misc itself) the toolbar
    """

    def test_request_or_toolbar(self):
        edit = SimpleNamespace(edit_mode_active=True)
        build = SimpleNamespace(edit_mode_active=False, build_mode_active=True)
        live = SimpleNamespace(edit_mode_active=False)
        for toolbar, edit_mode, edit_or_build in [
            (edit, True, True),
            (build, False, True),
            (live, False, False),
        ]:
            for obj in [toolbar, SimpleNamespace(toolbar=toolbar)]:
                self.assertEqual(is_edit_mode(obj), edit_mode)
                self.assertEqual(is_edit_or_build_mode(obj), edit_or_build)

    def test_request_without_toolbar(self):
        self.assertFalse(is_edit_mode(SimpleNamespace()))
        self.assertFalse(is_edit_or_build_mode(SimpleNamespace()))
        self.assertFalse(is_edit_mode(None))
