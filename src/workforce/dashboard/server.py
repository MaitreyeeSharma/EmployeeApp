"""``workforce-dashboard`` console script: serve the dashboard without ``panel serve``."""

import argparse
import logging
from collections.abc import Sequence
from typing import Final

import panel as pn

from workforce.config import Settings, configure_logging
from workforce.dashboard.app import APP_TITLE, create_app

logger = logging.getLogger(__name__)

DEFAULT_ADDRESS: Final = "127.0.0.1"
DEFAULT_PORT: Final = 5006
APP_ROUTE: Final = "app"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the workforce analytics dashboard.")
    parser.add_argument("--address", default=DEFAULT_ADDRESS, help="interface to bind")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="port to listen on")
    parser.add_argument(
        "--allow-websocket-origin",
        action="append",
        default=None,
        metavar="HOST[:PORT]",
        help="extra origin allowed to open the websocket (repeatable)",
    )
    parser.add_argument("--show", action="store_true", help="open a browser tab")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    configure_logging(Settings.from_env().log_level)
    logger.info("Serving on http://%s:%d/%s", args.address, args.port, APP_ROUTE)
    pn.serve(
        {APP_ROUTE: create_app},
        address=args.address,
        port=args.port,
        websocket_origin=args.allow_websocket_origin,
        show=args.show,
        title=APP_TITLE,
    )


if __name__ == "__main__":
    main()
