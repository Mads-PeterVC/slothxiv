"""Argument parsing and terminal presentation only."""

import argparse
from pathlib import Path
import sqlite3

from pydantic import ValidationError

from slothxiv.application import ScrapeError, scrape
from slothxiv.config import DigestSettings, default_config_path, default_database_path, load_config
from slothxiv.storage.sqlite import SQLiteStore
from slothxiv.evaluation.workflow import RankError, rank
from slothxiv.output import TerminalOutput
from slothxiv.digests.delivery import deliver_digest
from slothxiv.digests.workflow import DigestError, prepare_digest


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="slothxiv", description="Research paper retrieval, ranking, and digests")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("scrape", help="Retrieve arXiv papers for a named profile")
    ranking = commands.add_parser("rank", help="Evaluate and rank stored profile papers with Claude CLI")
    ranking.add_argument("--limit", type=int, help="Evaluate at most this many newest candidates")
    ranking.add_argument("--force", action="store_true", help="Evaluate again, preserving earlier results")
    digest = commands.add_parser("digest", help="Build and deliver a research digest")
    digest.add_argument("--stored-only", action="store_true", help="Use existing matching evaluations; no external calls")
    digest.add_argument("--include-seen", action="store_true", help="Include previously presented papers")
    digest.add_argument("--lookback-days", type=int, help="Override the configured digest window")
    digest.add_argument("--saved", metavar="DIGEST_ID", help="Render an original snapshot without adding presentation membership")
    gui = commands.add_parser("gui", help="Browse stored research with the optional NiceGUI interface")
    gui.add_argument("--profile", help="Initially selected profile (default: first configured profile)")
    gui.add_argument("--config", type=Path, help=f"TOML file (default: {default_config_path()})")
    gui.add_argument("--database", type=Path, help=f"SQLite path (default: {default_database_path()})")
    gui.add_argument("--port", type=int, default=8080, help="Local port (default: 8080)")
    gui.add_argument("--no-open", action="store_true", help="Do not automatically open a browser tab")
    for subcommand in (command, ranking, digest):
        subcommand.add_argument("--profile", required=subcommand is not digest)
        subcommand.add_argument("--config", type=Path, help=f"TOML file (default: {default_config_path()})")
        subcommand.add_argument("--database", type=Path, help=f"SQLite path (default: {default_database_path()})")
        subcommand.add_argument("--format", choices=("auto", "rich", "plain", "markdown", "json"),
                                default="auto", help="Output format (default: rich in a terminal, plain when piped)")
    args = parser.parse_args(argv)
    if args.command == "digest":
        if args.saved and (args.profile or args.stored_only or args.include_seen or args.lookback_days is not None):
            parser.error("--saved cannot be combined with profile or digest selection options")
        if not args.saved and not args.profile:
            parser.error("digest requires --profile unless --saved is used")
    output = TerminalOutput(getattr(args, "format", "auto"))
    try:
        if args.command == "digest" and args.saved:
            database = args.database
            if database is None:
                path = args.config or default_config_path()
                database = ((load_config(path).storage.database or default_database_path())
                            if args.config is not None or path.exists() else default_database_path())
            if not database.expanduser().exists():
                raise ValueError(f"database does not exist: {database}")
            with SQLiteStore(database) as store:
                deliver_digest(args.saved, store, lambda saved: output.digest(saved, store.path),
                               format=output.format, replay=True)
            return
        config = load_config(args.config)
        if args.command == "gui":
            if not 1 <= args.port <= 65535:
                raise ValueError("--port must be between 1 and 65535")
            if args.profile is not None and args.profile not in config.profiles:
                raise ValueError(f"unknown profile {args.profile!r}")
            from slothxiv.browsing.service import BrowserService
            service = BrowserService(config, args.database or config.storage.database or default_database_path())
            try:
                from slothxiv.gui.launch import launch
            except ModuleNotFoundError as error:
                if error.name != "nicegui":
                    raise
                raise RuntimeError("GUI support is optional; use uv run --extra gui slothxiv gui, "
                                   "or install the tool with uv tool install 'slothxiv[gui]'") from error
            launch(service, profile_name=args.profile, port=args.port, show=not args.no_open)
            return
        if args.profile not in config.profiles:
            raise ValueError(f"unknown profile {args.profile!r}; available: {', '.join(config.profiles)}")
        database = args.database or config.storage.database or default_database_path()
        profile = config.profiles[args.profile]
        if args.command == "digest":
            if profile.digest is None or profile.evaluation is None:
                raise ValueError("digest requires profile digest settings and evaluation instructions")
            if args.lookback_days is not None:
                settings = DigestSettings.model_validate({**profile.digest.model_dump(), "lookback_days": args.lookback_days})
                profile = profile.model_copy(update={"digest": settings})
        if args.command == "rank":
            if profile.evaluation is None:
                raise ValueError("profile requires [profiles.<name>.evaluation] instructions for ranking")
            if args.limit is not None and args.limit < 1:
                raise ValueError("--limit must be a positive integer")
        with SQLiteStore(database) as store:
            database_path = store.path
            if args.command == "digest":
                prepared = prepare_digest(args.profile, profile, store, stored_only=args.stored_only,
                                          include_seen=args.include_seen)
                deliver_digest(prepared.digest_id, store, lambda saved: output.digest(saved, store.path),
                               format=output.format)
                return
            if args.command == "scrape":
                result = scrape(args.profile, profile, store)
            else:
                ranked = rank(args.profile, profile, store, limit=args.limit, force=args.force)
        if args.command == "scrape":
            output.scrape(result, database_path)
        else:
            output.ranking(ranked, database_path)
            for paper_id, error in ranked.failures.items():
                output.error(f"{paper_id}: {error}")
            if ranked.failures:
                raise SystemExit(1)
    except DigestError as error:
        output.error(str(error))
        raise SystemExit(1) from error
    except (ScrapeError, RankError) as error:
        output.error(f"{error}: {error.__cause__}")
        raise SystemExit(1) from error
    except (OSError, ValueError, sqlite3.Error, RuntimeError, ValidationError) as error:
        output.error(str(error))
        raise SystemExit(1) from error
    except KeyboardInterrupt:
        output.error("interrupted")
        raise SystemExit(130) from None
