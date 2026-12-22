"""Entry point for ``panel serve app.py``; the views live in ``workforce.dashboard``."""

from workforce.dashboard import create_app

create_app().servable()
