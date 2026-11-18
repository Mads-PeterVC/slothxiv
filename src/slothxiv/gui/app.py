"""NiceGUI widgets and session state; all research/read logic lives in services."""

import math

from nicegui import events, ui

from slothxiv.browsing import BrowseQuery, BrowserEntry, BrowserResult
from slothxiv.browsing.service import BrowserService
from slothxiv.gui.styles import STYLES


def integer_value(value: int | float | None, label: str) -> int:
    if value is None or isinstance(value, bool) or not math.isfinite(value) or int(value) != value:
        raise ValueError(f"{label} must be a whole number")
    return int(value)


class ResearchBrowser:
    def __init__(self, service: BrowserService, initial_profile: str | None = None) -> None:
        self.service = service
        self.result: BrowserResult | None = None
        self.selected_id: str | None = None
        profile = initial_profile or next(iter(service.config.profiles))
        defaults = service.defaults(profile)
        ui.add_css(STYLES)
        ui.colors(primary="#245c49", secondary="#687c73")
        with ui.column().classes("sx-shell"):
            with ui.element("header").classes("sx-top"):
                ui.label("slothxiv").classes("sx-brand")
                ui.label("Research library").classes("sx-caption")
            with ui.column().classes("sx-intro"):
                ui.label("Find your next read.").classes("sx-title")
                ui.label("Explore ranked papers across your research interests.").classes("sx-muted")
            with ui.element("section").classes("sx-filters"):
                self.profile = ui.select(list(service.config.profiles), value=profile,
                                         label="Research profile", on_change=self._profile_changed).props("outlined dense").classes("sx-profile")
                self.days = ui.number("Last X days", value=defaults.lookback_days, min=1, max=365000,
                                      step=1, precision=0).props("outlined dense").classes("sx-number")
                self.score = ui.number("Minimum score", value=defaults.min_score, min=0, max=100,
                                       step=1, precision=0).props("outlined dense clearable").classes("sx-number")
                ui.button("Apply filters", on_click=self.refresh, icon="filter_list").props("unelevated no-caps")
                ui.button("Refresh", on_click=self.refresh, icon="refresh").props("flat no-caps")
            self.error = ui.label().classes("sx-error")
            self.error.set_visibility(False)
            self.summary = ui.label().classes("sx-summary")
            with ui.element("main").classes("sx-layout"):
                with ui.column().classes("sx-list"):
                    self.table = ui.table(columns=[
                        {"name": "score", "label": "Score", "field": "score", "align": "left", "sortable": True},
                        {"name": "title", "label": "Paper", "field": "title", "align": "left", "sortable": True,
                         "style": "white-space: normal; min-width: 170px; max-width: 420px"},
                        {"name": "updated", "label": "Updated (UTC)", "field": "updated", "align": "left", "sortable": True},
                        {"name": "read", "label": "Status", "field": "read", "align": "left"},
                    ], rows=[], row_key="paper_id", selection="single", pagination=15,
                        on_select=self._selected).classes("sx-table").props("flat wrap-cells")
                    self.table.on("rowClick", self._row_clicked, js_handler="(event, row) => emit(row.paper_id)")
                    self.empty = ui.label().classes("sx-empty")
                self.detail = ui.column().classes("sx-detail")
            ui.label("Reading status is shared across profiles. Browsing does not mark papers as read.").classes("sx-footer")
        self.refresh()

    def _profile_changed(self, event: events.ValueChangeEventArguments) -> None:
        defaults = self.service.defaults(str(event.value))
        self.days.value, self.score.value = defaults.lookback_days, defaults.min_score
        self.refresh()

    def refresh(self) -> None:
        try:
            query = BrowseQuery(profile_name=self.profile.value,
                                lookback_days=integer_value(self.days.value, "Lookback"),
                                min_score=None if self.score.value is None else integer_value(self.score.value, "Minimum score"))
            result = self.service.browse(query)
        except Exception as error:
            self.result = None
            self.table.rows, self.table.selected = [], []
            self.table.update()
            self.detail.clear()
            self.summary.set_text("Papers could not be loaded.")
            self.empty.set_text("Adjust your filters or try refreshing.")
            self.empty.set_visibility(True)
            self.error.set_text(f"Could not load papers: {error}")
            self.error.set_visibility(True)
            return
        self.result = result
        self.error.set_visibility(False)
        noun = "paper" if len(result.entries) == 1 else "papers"
        self.summary.set_text(f"{len(result.entries)} {noun} · {result.candidate_count} in this window · "
                              f"{result.missing_evaluation_count} without a matching evaluation")
        self.summary.tooltip(f"Source update time in UTC: [{result.window.start.isoformat()}, {result.window.end.isoformat()})")
        self.table.rows = [{"paper_id": entry.evaluation.paper.paper_id, "title": entry.evaluation.paper.title,
                            "score": entry.evaluation.response.result.score,
                            "updated": entry.evaluation.paper.updated_at.strftime("%Y-%m-%d"),
                            "read": "Read" if entry.is_read else "Unread"} for entry in result.entries]
        empty_messages = {
            "no_candidates": "No papers in this window. Try a longer lookback or another profile.",
            "missing_evaluations": "No matching evaluations yet. Rank this profile from the CLI, then refresh.",
            "below_threshold": "No papers meet this score. Try lowering the minimum score.",
        }
        self.empty.set_text(empty_messages.get(result.empty_reason, ""))
        self.empty.set_visibility(not result.entries)
        ids = [entry.evaluation.paper.paper_id for entry in result.entries]
        self.select(self.selected_id if self.selected_id in ids else ids[0] if ids else None)

    def _selected(self, event: events.TableSelectionEventArguments) -> None:
        self.select(event.selection[0]["paper_id"] if event.selection else None)

    def _row_clicked(self, event: events.GenericEventArguments) -> None:
        self.select(str(event.args))

    def select(self, paper_id: str | None) -> None:
        entry = next((item for item in self.result.entries if item.evaluation.paper.paper_id == paper_id), None) if self.result else None
        self.selected_id = entry.evaluation.paper.paper_id if entry else None
        self.table.selected = [row for row in self.table.rows if row["paper_id"] == self.selected_id]
        self.table.update()
        self.detail.clear()
        with self.detail:
            if entry is None:
                ui.label("Select a paper to explore its abstract and evaluation.").classes("sx-muted")
            else:
                self._details(entry)

    def _details(self, entry: BrowserEntry) -> None:
        record = entry.evaluation
        paper, result = record.paper, record.response.result
        with ui.row().classes("sx-chips"):
            ui.badge(f"{result.score}/100 relevance", color="primary")
            ui.badge("Read" if entry.is_read else "Unread", color="grey-7")
        ui.label(paper.title).classes("sx-paper-title")
        ui.label(", ".join(paper.authors)).classes("sx-meta")
        ui.label(f"{paper.paper_id} · revision {paper.revision} · updated {paper.updated_at:%Y-%m-%d %H:%M} UTC").classes("sx-meta")
        with ui.row().classes("sx-links"):
            ui.link("Open paper", str(paper.url), new_tab=True)
            if paper.pdf_url:
                ui.link("Open PDF", str(paper.pdf_url), new_tab=True)
        ui.button("Mark as unread" if entry.is_read else "Mark as read", on_click=self.toggle_read,
                  icon="done" if entry.is_read else "check_box_outline_blank").props("outline no-caps")
        ui.label("Why it matches").classes("sx-section")
        ui.label(result.justification).classes("sx-prose")
        ui.label("Abstract").classes("sx-section")
        ui.label(paper.abstract).classes("sx-prose")
        for label, keywords in (("Generated keywords", result.generated_keywords), ("Source keywords", paper.source_keywords)):
            ui.label(label).classes("sx-section")
            with ui.row().classes("sx-chips"):
                for keyword in keywords:
                    ui.badge(keyword, color="grey-2", text_color="grey-8")
                if not keywords:
                    ui.label("None provided").classes("sx-muted")

    def toggle_read(self) -> None:
        entry = next((item for item in self.result.entries if item.evaluation.paper.paper_id == self.selected_id), None) if self.result else None
        if entry is None:
            return
        try:
            self.service.set_read_status(entry.evaluation.paper.paper_id, not entry.is_read)
        except Exception as error:
            ui.notify(f"Could not save read status: {error}", type="negative")
            return
        self.refresh()
