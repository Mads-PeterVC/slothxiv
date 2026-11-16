"""Digest writers consume only immutable structured snapshots."""

from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

from rich.text import Text

from slothxiv.digests import Digest
from slothxiv.output.terminal import markdown_text

if TYPE_CHECKING:
    from slothxiv.output.terminal import TerminalOutput


def digest_plain(digest: Digest, database: Path) -> str:
    lines = [f"Digest {digest.digest_id} · {digest.profile_name}", f"Database: {database}",
             f"Window (source update, UTC): [{digest.window.start.isoformat()}, {digest.window.end.isoformat()})",
             f"{len(digest.entries)} selected from {digest.candidate_count} candidates; "
             f"{digest.missing_evaluation_count} missing compatible evaluations"]
    for position, record in enumerate(digest.entries, 1):
        paper, result = record.paper, record.response.result
        lines.extend(["", f"{position}. {result.score}/100 {paper.title}",
                      f"   {paper.paper_id} revision {paper.revision} — {paper.url}",
                      f"   {result.justification}",
                      f"   Generated keywords: {', '.join(result.generated_keywords) or 'None'}"])
        if paper.source_keywords:
            lines.append(f"   Source keywords: {', '.join(paper.source_keywords)}")
    if not digest.entries:
        lines.extend(["", "No papers selected."])
    return "\n".join(lines)


def digest_markdown(digest: Digest, database: Path) -> str:
    escape = markdown_text
    lines = [f"# Research digest: {escape(digest.profile_name)}", "",
             f"Digest: {escape(digest.digest_id)}", "", f"Database: {escape(database)}", "",
             f"Source update window (UTC): [{digest.window.start.isoformat()}, {digest.window.end.isoformat()})", "",
             f"{len(digest.entries)} selected from {digest.candidate_count} candidates; "
             f"{digest.missing_evaluation_count} missing compatible evaluations."]
    for position, record in enumerate(digest.entries, 1):
        paper, result = record.paper, record.response.result
        url = quote(str(paper.url), safe=":/?#[]@!$&'()*+,;=%~._-")
        lines.extend(["", f"## {position}. {escape(paper.title)}", "",
                      f"**Score:** {result.score}/100", "",
                      f"**Paper:** {escape(paper.paper_id)}; revision {escape(paper.revision)}", "",
                      f"**URL:** <{url}>", "", escape(result.justification), "",
                      "**Generated keywords:** " + (", ".join(map(escape, result.generated_keywords)) or "None")])
        if paper.source_keywords:
            lines.extend(["", "**Source keywords:** " + ", ".join(map(escape, paper.source_keywords))])
    if not digest.entries:
        lines.extend(["", "No papers selected."])
    return "\n".join(lines)


def write_digest(output: "TerminalOutput", digest: Digest, database: Path) -> None:
    if output.format == "json":
        output.write_json({"database": str(database), "digest": digest.model_dump(mode="json")})
    elif output.format == "markdown":
        print(digest_markdown(digest, database), file=output.stdout)
    elif output.format == "rich":
        output.console.print(Text(f"Research digest · {digest.profile_name}", style="bold cyan"))
        output.console.print(Text(f"{len(digest.entries)} selected from {digest.candidate_count} candidates; "
                                   f"{digest.missing_evaluation_count} missing compatible evaluations", style="bold"))
        output.console.print(Text(f"Digest: {digest.digest_id}\nDatabase: {database}\n"
                                  f"Source update window: [{digest.window.start.isoformat()}, "
                                  f"{digest.window.end.isoformat()})", style="dim"))
        output.console.print()
        for position, record in enumerate(digest.entries, 1):
            output.paper(record, position)
            if record.paper.source_keywords:
                output.console.print(Text("Source keywords: " + ", ".join(record.paper.source_keywords), style="dim"))
        if not digest.entries:
            output.console.print(Text("No papers selected.", style="dim"))
    else:
        print(digest_plain(digest, database), file=output.stdout)
