"""Local-only server launcher, imported lazily by the CLI."""

from nicegui import ui

from slothxiv.browsing.service import BrowserService
from slothxiv.gui.app import ResearchBrowser


def launch(service: BrowserService, *, profile_name: str | None = None,
           port: int = 8080, show: bool = True) -> None:
    @ui.page("/")
    def index() -> None:
        ResearchBrowser(service, profile_name)

    ui.run(host="127.0.0.1", port=port, title="slothxiv · Research library",
           show=show, reload=False, tailwind=False, show_welcome_message=False)
