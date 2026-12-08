"""
A project that subclasses the alternate toolbar in its own cms_toolbars.py,
without ``djangocms_misc.alternate_toolbar`` in INSTALLED_APPS.
"""
from .settings import *  # noqa

INSTALLED_APPS = [
    app
    for app in INSTALLED_APPS  # noqa: F405
    if app != "djangocms_misc.alternate_toolbar"
] + ["djangocms_misc.tests.test_app.subclass_toolbar_app"]
