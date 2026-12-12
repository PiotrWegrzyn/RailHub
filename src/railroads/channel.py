"""Whether this is the staging build: the web build served from the Pages site's /staging/
folder, where the staging branch is deployed (.github/workflows/pages.yml). Master's build, at the
site's root, and the desktop apps are not, so what only staging tries out never reaches a
release. Read where the page is served from rather than set by the build, so the same wheel is
right wherever it lands."""

import sys

STAGING_FOLDER = "/staging/"


def on_staging() -> bool:
    if sys.platform != "emscripten":
        return False
    try:
        import js

        return STAGING_FOLDER in str(js.location.pathname)
    except ImportError, AttributeError:
        return False


STAGING = on_staging()
