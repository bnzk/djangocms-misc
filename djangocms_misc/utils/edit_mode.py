def _toolbar(request_or_toolbar):
    """
    0.3.0 changed these helpers to expect a request; callers passing the
    toolbar (as before 0.3.0, and as djangocms-misc itself does) still work.
    """
    return getattr(request_or_toolbar, "toolbar", request_or_toolbar)


def is_edit_mode(request_or_toolbar):
    toolbar = _toolbar(request_or_toolbar)
    if getattr(toolbar, "edit_mode", None) or getattr(  # cms pre 3.6
        toolbar, "edit_mode_active", None
    ):  # cms 3.6+
        return True
    return False


def is_edit_or_build_mode(request_or_toolbar):
    toolbar = _toolbar(request_or_toolbar)
    if (
        getattr(toolbar, "edit_mode", None)  # cms pre 3.6
        or getattr(toolbar, "edit_mode_active", None)  # cms 3.6+
        or getattr(toolbar, "build_mode", None)
        or getattr(toolbar, "build_mode_active", None)
    ):
        return True
    return False
