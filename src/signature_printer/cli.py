"""Click-based CLI (`spi`) with aliases, wizard, completion, and XDG/Roaming config."""

from __future__ import annotations

import importlib
import importlib.metadata
import logging
import platform
import sys
from collections.abc import Callable
from pathlib import Path
from typing import ParamSpec, TypeVar, cast

import click
import questionary
from click.shell_completion import get_completion_class

from signature_printer import __version__
from signature_printer.config import (
    BindingFoldMode,
    BleedMode,
    CreepDirection,
    DuplexOrder,
    ImpositionConfig,
    PaddingMode,
    Parity,
    RulePosition,
    default_config_dir,
    default_config_path,
    default_log_dir,
    default_log_path,
    default_output_path,
)
from signature_printer.imposer import impose_signature_2up
from signature_printer.logging_setup import configure_logging

logger = logging.getLogger("signature_printer.cli")

P = ParamSpec("P")
R = TypeVar("R")

COMMAND_ALIASES: dict[str, str] = {
    "imp": "impose",
    "do": "impose",
    "w": "wizard",
    "interactive": "wizard",
    "i": "wizard",
    "cfg": "config",
    "comp": "completion",
    "doc": "doctor",
    "p": "path",
    "where": "path",
    "create": "init",
    "view": "show",
    "cat": "show",
    "ed": "edit",
}


class AliasedGroup(click.Group):
    """Click group supporting command aliases and direct PDF fallback to `impose`."""

    def get_command(self, ctx: click.Context, cmd_name: str) -> click.Command | None:
        cmd = super().get_command(ctx, cmd_name)
        if cmd is not None:
            return cmd
        canonical = COMMAND_ALIASES.get(cmd_name)
        if canonical is not None:
            return super().get_command(ctx, canonical)
        return None

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        if args and args[0] not in ("-h", "--help", "--version"):
            first_positional = next((a for a in args if not a.startswith("-")), None)
            if first_positional is not None and self.get_command(ctx, first_positional) is None:
                has_pdf_arg = any(
                    a.lower().endswith(".pdf") or Path(a).is_file()
                    for a in args
                    if not a.startswith("-")
                )
                if has_pdf_arg:
                    args = ["impose", *args]
        return super().parse_args(ctx, args)

    def format_commands(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        commands: list[tuple[str, click.Command]] = []
        for subcommand in self.list_commands(ctx):
            cmd = super().get_command(ctx, subcommand)
            if cmd is None or cmd.hidden:
                continue
            commands.append((subcommand, cmd))

        if commands:
            reverse_aliases: dict[str, list[str]] = {}
            for alias, target in COMMAND_ALIASES.items():
                reverse_aliases.setdefault(target, []).append(alias)

            rows: list[tuple[str, str]] = []
            for name, cmd in commands:
                aliases = reverse_aliases.get(name, [])
                label = f"{name} ({', '.join(aliases)})" if aliases else name
                rows.append((label, cmd.get_short_help_str(limit=60)))

            with formatter.section("Commands"):
                formatter.write_dl(rows)


def parse_insert_spec(value: str) -> tuple[int, int]:
    """Parse a BEFORE:COUNT blank-page insertion spec."""
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise click.BadParameter(f"Expected BEFORE:COUNT (e.g. 1:2), got {value!r}")
    try:
        before_page = int(parts[0])
        count = int(parts[1])
    except ValueError as exc:
        raise click.BadParameter(f"Expected integer BEFORE:COUNT, got {value!r}") from exc
    if before_page < 1 or count < 1:
        raise click.BadParameter("Both BEFORE and COUNT must be >= 1")
    return before_page, count


def load_base_config(config_path: Path | None) -> ImpositionConfig:
    """Load explicit config_path, or user XDG/Roaming config if present, else defaults."""
    if config_path is not None:
        return ImpositionConfig.from_toml(config_path)
    user_cfg = default_config_path()
    if user_cfg.is_file():
        return ImpositionConfig.from_toml(user_cfg)
    return ImpositionConfig()


def prompt_for_config(cfg: ImpositionConfig) -> ImpositionConfig:
    """Prompt the user interactively for imposition settings."""
    click.echo("\n--- Signature Imposition Settings ---")
    cfg.sheets_per_signature = click.prompt(
        "Sheets per signature (1 sheet = 4 pages)",
        default=cfg.sheets_per_signature,
        type=click.IntRange(min=1),
    )
    cfg.padding_mode = cast(
        PaddingMode,
        click.prompt(
            "Padding mode",
            default=cfg.padding_mode,
            type=click.Choice(["end_of_book", "none"]),
        ),
    )
    cfg.binding_fold_mode = cast(
        BindingFoldMode,
        click.prompt(
            "Binding fold mode",
            default=cfg.binding_fold_mode,
            type=click.Choice(["center_fold", "short_edge_fold"]),
        ),
    )
    cfg.duplex_order = cast(
        DuplexOrder,
        click.prompt(
            "Duplex sheet order",
            default=cfg.duplex_order,
            type=click.Choice(["fronts_then_backs", "interleaved"]),
        ),
    )

    cfg.creep_enabled = click.confirm("Enable creep compensation?", default=cfg.creep_enabled)
    if cfg.creep_enabled:
        cfg.creep_per_sheet_mm = click.prompt(
            "Creep per sheet (mm)",
            default=cfg.creep_per_sheet_mm,
            type=float,
        )
        cfg.creep_direction = cast(
            CreepDirection,
            click.prompt(
                "Creep direction",
                default=cfg.creep_direction,
                type=click.Choice(["inward", "outward"]),
            ),
        )

    cfg.bleed_mm = click.prompt("Bleed (mm)", default=cfg.bleed_mm, type=float)
    if cfg.bleed_mm > 0:
        cfg.bleed_mode = cast(
            BleedMode,
            click.prompt(
                "Bleed mode",
                default=cfg.bleed_mode,
                type=click.Choice(["safe_inset", "full_bleed"]),
            ),
        )
    cfg.inner_margin_mm = click.prompt(
        "Inner spine margin (mm)", default=cfg.inner_margin_mm, type=float
    )
    cfg.outer_margin_mm = click.prompt("Outer margin (mm)", default=cfg.outer_margin_mm, type=float)

    cfg.show_title = click.confirm("Show running book title?", default=cfg.show_title)
    if cfg.show_title:
        cfg.book_title = click.prompt("Book title", default=cfg.book_title, type=str)
        cfg.title_on_alternate_pages = click.confirm(
            "Show title on alternate pages only?",
            default=cfg.title_on_alternate_pages,
        )
        if cfg.title_on_alternate_pages:
            cfg.title_alternate_parity = cast(
                Parity,
                click.prompt(
                    "Title page parity",
                    default=cfg.title_alternate_parity,
                    type=click.Choice(["odd", "even"]),
                ),
            )

    cfg.show_page_numbers = click.confirm("Show page numbers?", default=cfg.show_page_numbers)
    if cfg.show_page_numbers:
        cfg.start_page_number = click.prompt(
            "Start page number", default=cfg.start_page_number, type=int
        )
        cfg.page_numbers_on_alternate = click.confirm(
            "Show page numbers on alternate pages only?",
            default=cfg.page_numbers_on_alternate,
        )
        if cfg.page_numbers_on_alternate:
            cfg.page_number_parity = cast(
                Parity,
                click.prompt(
                    "Page number parity",
                    default=cfg.page_number_parity,
                    type=click.Choice(["odd", "even"]),
                ),
            )
        if cfg.padding_mode == "end_of_book":
            cfg.number_padded_pages = click.confirm(
                "Number blank padded pages?", default=cfg.number_padded_pages
            )
        else:
            cfg.number_padded_pages = False

    if cfg.show_title or cfg.show_page_numbers:
        cfg.show_short_rule = click.confirm("Show short divider rule?", default=cfg.show_short_rule)
        if cfg.show_short_rule:
            cfg.short_rule_width_mm = click.prompt(
                "Short rule width (mm)", default=cfg.short_rule_width_mm, type=float
            )
            cfg.short_rule_position = cast(
                RulePosition,
                click.prompt(
                    "Short rule position",
                    default=cfg.short_rule_position,
                    type=click.Choice(["above", "below"]),
                ),
            )
    else:
        cfg.show_short_rule = False

    cfg.page_ranges = click.prompt(
        "Page ranges (e.g. 1-5,8,first:2,last:3, or empty for all)",
        default=cfg.page_ranges,
        show_default=False,
    ).strip()

    raw_inserts = click.prompt(
        "Extra blank pages (comma-separated BEFORE:COUNT, or empty for none)",
        default=",".join(f"{b}:{c}" for b, c in cfg.extra_inserted_pages),
        show_default=False,
    )
    if raw_inserts.strip():
        cfg.extra_inserted_pages = [
            parse_insert_spec(part) for part in raw_inserts.split(",") if part.strip()
        ]
    else:
        cfg.extra_inserted_pages = []

    cfg.__post_init__()
    return cfg


def _imposition_options(fn: Callable[P, R]) -> Callable[P, R]:
    """Attach ergonomic imposition CLI options to a Click command."""
    decorators: list[Callable[[Callable[P, R]], Callable[P, R]]] = [
        click.option(
            "-c",
            "--config",
            "config_path",
            type=click.Path(exists=True, dir_okay=False, path_type=Path),
            default=None,
            help="TOML config file (defaults to user XDG/Roaming config if present).",
        ),
        click.option(
            "-y",
            "--force",
            is_flag=True,
            default=False,
            help="Overwrite output PDF if it already exists.",
        ),
        click.option(
            "--save-config",
            is_flag=True,
            default=False,
            help="Save resolved settings to the user XDG/Roaming config file.",
        ),
        click.option(
            "-s",
            "--sheets",
            "sheets_per_signature",
            type=click.IntRange(min=1),
            default=None,
            help="Sheets per signature (1 sheet = 4 A5 pages). [default: 8]",
        ),
        click.option(
            "-p",
            "--padding",
            "padding_mode",
            type=click.Choice(["end_of_book", "none"]),
            default=None,
            help="How to handle incomplete final signatures. [default: end_of_book]",
        ),
        click.option(
            "-f",
            "--fold",
            "fold_mode",
            type=click.Choice(["center", "short-edge", "center_fold", "short_edge_fold"]),
            default=None,
            help="Binding fold orientation for creep direction. [default: center]",
        ),
        click.option(
            "--duplex-order",
            type=click.Choice(["fronts_then_backs", "interleaved"]),
            default=None,
            help=(
                "Sheet output order: all fronts then backs, or interleaved. "
                "[default: fronts_then_backs]"
            ),
        ),
        click.option(
            "--creep/--no-creep",
            "creep_enabled",
            default=None,
            help="Enable or disable signature creep compensation. [default: enabled]",
        ),
        click.option(
            "--creep-mm",
            "creep_per_sheet_mm",
            type=float,
            default=None,
            help="Creep shift per sheet step in mm. [default: 0.25]",
        ),
        click.option(
            "--creep-dir",
            "creep_direction",
            type=click.Choice(["inward", "outward"]),
            default=None,
            help="Direction of creep compensation. [default: inward]",
        ),
        click.option(
            "-b",
            "--bleed",
            "bleed_mm",
            type=float,
            default=None,
            help="Bleed allowance in mm. [default: 0.0]",
        ),
        click.option(
            "--bleed-mode",
            type=click.Choice(["safe_inset", "full_bleed"]),
            default=None,
            help="Scale inside bleed or expand to full bleed. [default: safe_inset]",
        ),
        click.option(
            "--inner-margin",
            "inner_margin_mm",
            type=float,
            default=None,
            help="Inner spine margin for overlays in mm. [default: 12.0]",
        ),
        click.option(
            "--outer-margin",
            "outer_margin_mm",
            type=float,
            default=None,
            help="Outer edge margin for overlays in mm. [default: 10.0]",
        ),
        click.option(
            "-t",
            "--title",
            "book_title",
            type=str,
            default=None,
            help="Running title text on imposed pages.",
        ),
        click.option(
            "--show-title/--no-title",
            "show_title",
            default=None,
            help="Show or hide the running book title.",
        ),
        click.option(
            "--title-pages",
            type=click.Choice(["all", "odd", "even"]),
            default=None,
            help="Which pages show the running title. [default: all]",
        ),
        click.option(
            "-n",
            "--numbers/--no-numbers",
            "show_page_numbers",
            default=None,
            help="Show or hide page numbers.",
        ),
        click.option(
            "--number-pages",
            type=click.Choice(["all", "odd", "even"]),
            default=None,
            help="Which pages show page numbers. [default: odd]",
        ),
        click.option(
            "--start-page",
            "start_page_number",
            type=int,
            default=None,
            help="Starting page number for the first content page. [default: 1]",
        ),
        click.option(
            "--number-blanks/--no-number-blanks",
            "number_padded_pages",
            default=None,
            help="Number blank padded slots.",
        ),
        click.option(
            "--rule/--no-rule",
            "show_short_rule",
            default=None,
            help="Draw a short horizontal divider rule.",
        ),
        click.option(
            "--rule-width",
            "short_rule_width_mm",
            type=float,
            default=None,
            help="Width of the divider rule in mm. [default: 20.0]",
        ),
        click.option(
            "--rule-pos",
            "short_rule_position",
            type=click.Choice(["above", "below"]),
            default=None,
            help="Place divider rule above or below header/footer text.",
        ),
        click.option(
            "--footer-y",
            "header_footer_y_mm",
            type=float,
            default=None,
            help="Vertical offset from bottom of A5 slot in mm. [default: 8.0]",
        ),
        click.option(
            "-r",
            "--pages",
            "page_ranges",
            type=str,
            default=None,
            help="Page ranges to include, e.g. '1-5,8,10-,first:3,last:2'.",
        ),
        click.option(
            "--blank",
            "insert_blanks",
            multiple=True,
            metavar="BEFORE:COUNT",
            help="Insert COUNT blank pages before 1-based source page BEFORE (repeatable).",
        ),
    ]
    for dec in reversed(decorators):
        fn = dec(fn)
    return fn


def _apply_cli_overrides(cfg: ImpositionConfig, overrides: dict[str, object]) -> None:
    if overrides.get("creep_enabled") is False and (
        overrides.get("creep_per_sheet_mm") is not None
        or overrides.get("creep_direction") is not None
    ):
        raise click.UsageError("--no-creep cannot be combined with --creep-mm or --creep-dir.")

    if overrides.get("show_title") is False and (
        overrides.get("book_title") is not None or overrides.get("title_pages") is not None
    ):
        raise click.UsageError("--no-title cannot be combined with --title or --title-pages.")

    if overrides.get("show_page_numbers") is False and (
        overrides.get("number_pages") is not None
        or overrides.get("start_page_number") is not None
        or overrides.get("number_padded_pages") is True
    ):
        raise click.UsageError(
            "--no-numbers cannot be combined with --number-pages, --start-page, or --number-blanks."
        )

    if overrides.get("show_short_rule") is False and (
        overrides.get("short_rule_width_mm") is not None
        or overrides.get("short_rule_position") is not None
    ):
        raise click.UsageError("--no-rule cannot be combined with --rule-width or --rule-pos.")

    fold_mode = overrides.pop("fold_mode", None)
    if fold_mode in ("center", "center_fold"):
        cfg.binding_fold_mode = "center_fold"
    elif fold_mode in ("short-edge", "short_edge_fold"):
        cfg.binding_fold_mode = "short_edge_fold"

    title_pages = overrides.pop("title_pages", None)
    if title_pages == "all":
        cfg.title_on_alternate_pages = False
        cfg.show_title = True
    elif title_pages == "odd":
        cfg.title_on_alternate_pages = True
        cfg.title_alternate_parity = "odd"
        cfg.show_title = True
    elif title_pages == "even":
        cfg.title_on_alternate_pages = True
        cfg.title_alternate_parity = "even"
        cfg.show_title = True

    number_pages = overrides.pop("number_pages", None)
    if number_pages == "all":
        cfg.page_numbers_on_alternate = False
        cfg.show_page_numbers = True
    elif number_pages == "odd":
        cfg.page_numbers_on_alternate = True
        cfg.page_number_parity = "odd"
        cfg.show_page_numbers = True
    elif number_pages == "even":
        cfg.page_numbers_on_alternate = True
        cfg.page_number_parity = "even"
        cfg.show_page_numbers = True

    if (
        overrides.get("book_title") is not None
        and overrides.get("show_title") is None
        and str(overrides["book_title"]).strip()
    ):
        cfg.show_title = True

    if overrides.get("show_page_numbers") is None and (
        overrides.get("start_page_number") is not None
        or overrides.get("number_padded_pages") is True
    ):
        cfg.show_page_numbers = True

    explicit_rule = overrides.get("show_short_rule") is True or (
        overrides.get("short_rule_width_mm") is not None
        or overrides.get("short_rule_position") is not None
    )

    for key, value in overrides.items():
        if value is not None:
            setattr(cfg, key, value)

    if explicit_rule and not (cfg.show_title or cfg.show_page_numbers):
        raise click.UsageError(
            "Divider rule (--rule / --rule-width / --rule-pos) requires --title or --numbers."
        )


def _pick_input_pdf_interactive(start_dir: Path | None = None) -> Path:
    """Pick an input PDF using a cross-platform terminal file browser (TTY) or prompt."""
    if not sys.stdin.isatty():
        return click.prompt(
            "Input PDF path",
            type=click.Path(exists=True, dir_okay=False, path_type=Path),
        )

    current_dir = (start_dir or Path.cwd()).resolve()
    while True:
        entries = sorted(current_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        dirs = [p for p in entries if p.is_dir() and not p.name.startswith(".")]
        pdfs = [p for p in entries if p.is_file() and p.suffix.lower() == ".pdf"]

        choices: list[questionary.Choice] = [
            questionary.Choice(title=f"[PDF] {p.name}", value=p) for p in pdfs
        ]
        choices.extend(questionary.Choice(title=f"[DIR] {d.name}/", value=d) for d in dirs)
        if current_dir.parent != current_dir:
            choices.append(questionary.Choice(title="[UP]  ..", value=current_dir.parent))
        choices.append(
            questionary.Choice(title="[PATH] Type or tab-complete path...", value="__manual__")
        )
        choices.append(questionary.Choice(title="[EXIT] Cancel", value="__cancel__"))

        selected = questionary.select(
            f"Select input PDF ({current_dir}):",
            choices=choices,
        ).ask()

        if selected is None or selected == "__cancel__":
            raise click.Abort()
        if selected == "__manual__":
            raw = questionary.path(
                "PDF path (Tab to complete):",
                only_directories=False,
                file_filter=lambda p: Path(p).is_dir() or p.lower().endswith(".pdf"),
            ).ask()
            if not raw:
                continue
            chosen = Path(raw).expanduser()
            if chosen.is_file():
                return chosen
            if chosen.is_dir():
                current_dir = chosen.resolve()
                continue
            click.echo(f"Not a valid file: {chosen}", err=True)
            continue

        chosen_path = cast(Path, selected)
        if chosen_path.is_dir():
            current_dir = chosen_path.resolve()
            continue
        return chosen_path


def _run_imposition(
    input_pdf: Path | None,
    output_pdf: Path | None,
    config_path: Path | None,
    save_config: bool,
    force: bool,
    interactive: bool,
    insert_blanks: tuple[str, ...],
    cli_overrides: dict[str, object],
) -> None:
    if input_pdf is None and not interactive:
        interactive = True

    if interactive and input_pdf is None:
        input_pdf = _pick_input_pdf_interactive()

    assert input_pdf is not None

    try:
        configure_logging()
        cfg = load_base_config(config_path)
        _apply_cli_overrides(cfg, dict(cli_overrides))
        if insert_blanks:
            cfg.extra_inserted_pages = [parse_insert_spec(spec) for spec in insert_blanks]
        cfg.__post_init__()

        if interactive:
            cfg = prompt_for_config(cfg)
            if not save_config:
                save_config = click.confirm(
                    f"Save these settings to {default_config_path()}?",
                    default=False,
                )

        default_out = default_output_path(input_pdf, page_ranges=cfg.page_ranges)
        if interactive and output_pdf is None:
            output_pdf = click.prompt(
                "Output PDF path",
                default=str(default_out),
                type=click.Path(dir_okay=False, path_type=Path),
            )
        elif output_pdf is None:
            output_pdf = default_out

        if output_pdf.exists() and not force:
            if sys.stdin.isatty():
                click.confirm(f"Output file exists ({output_pdf}). Overwrite?", abort=True)
            else:
                raise click.ClickException(
                    f"Output file already exists: {output_pdf}. Use --force (-y) to overwrite."
                )

        if save_config:
            saved_path = cfg.save_toml()
            logger.info("event=config_saved path=%s", saved_path)
            click.echo(f"Saved config to: {saved_path}")

        logger.info(
            "event=impose_start input=%s output=%s interactive=%s config=%s",
            input_pdf,
            output_pdf,
            interactive,
            config_path or "default",
        )
        impose_signature_2up(input_pdf, output_pdf, cfg)
    except click.ClickException:
        raise
    except click.Abort:
        raise
    except Exception as exc:
        logger.exception("event=impose_error input=%s error=%s", input_pdf, exc)
        raise click.ClickException(str(exc)) from exc


@click.group(
    cls=AliasedGroup,
    invoke_without_command=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    epilog=(
        "Examples:\n"
        "  spi book.pdf\n"
        "  spi impose book.pdf out.pdf -s 4 -t 'Field Notes'\n"
        "  spi wizard\n"
        "  spi config init\n"
        "  spi completion bash"
    ),
)
@click.version_option(version=__version__, prog_name="spi")
@click.pass_context
def main(ctx: click.Context) -> None:
    """spi (signature print imposed): impose PDF pages 2-up onto A4 landscape sheets."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command(
    "impose",
    epilog=(
        "Examples:\n"
        "  spi impose book.pdf\n"
        "  spi imp book.pdf out.pdf -b 3 --bleed-mode full_bleed\n"
        "  spi impose book.pdf -i --save-config"
    ),
)
@click.argument(
    "input_pdf",
    required=False,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.argument(
    "output_pdf",
    required=False,
    type=click.Path(dir_okay=False, path_type=Path),
)
@click.option(
    "-i",
    "--interactive",
    is_flag=True,
    default=False,
    help="Prompt interactively for paths and imposition settings.",
)
@_imposition_options
def impose_cmd(
    input_pdf: Path | None,
    output_pdf: Path | None,
    config_path: Path | None,
    save_config: bool,
    force: bool,
    interactive: bool,
    insert_blanks: tuple[str, ...],
    **cli_overrides: object,
) -> None:
    """Impose a PDF onto A4 landscape sheets for signature bookbinding."""
    _run_imposition(
        input_pdf=input_pdf,
        output_pdf=output_pdf,
        config_path=config_path,
        save_config=save_config,
        force=force,
        interactive=interactive,
        insert_blanks=insert_blanks,
        cli_overrides=cli_overrides,
    )


@main.command("wizard")
@_imposition_options
def wizard_cmd(
    config_path: Path | None,
    save_config: bool,
    force: bool,
    insert_blanks: tuple[str, ...],
    **cli_overrides: object,
) -> None:
    """Launch interactive prompt wizard for PDF imposition."""
    _run_imposition(
        input_pdf=None,
        output_pdf=None,
        config_path=config_path,
        save_config=save_config,
        force=force,
        interactive=True,
        insert_blanks=insert_blanks,
        cli_overrides=cli_overrides,
    )


@main.group("config", cls=AliasedGroup)
def config_group() -> None:
    """Manage user configuration in XDG (Linux) or Roaming AppData (Windows)."""


@config_group.command("path")
def config_path_cmd() -> None:
    """Print the user config and log file paths."""
    cfg_dir = default_config_dir()
    cfg_file = default_config_path()
    log_dir = default_log_dir()
    log_file = default_log_path()
    cfg_status = "exists" if cfg_file.is_file() else "not created"
    log_status = "exists" if log_file.is_file() else "not created"
    click.echo(f"Config dir : {cfg_dir}")
    click.echo(f"Config file: {cfg_file} ({cfg_status})")
    click.echo(f"Log dir    : {log_dir}")
    click.echo(f"Log file   : {log_file} ({log_status})")


@config_group.command("init")
@click.option("--force", is_flag=True, default=False, help="Overwrite existing config.toml.")
def config_init_cmd(force: bool) -> None:
    """Write a default config.toml to the user config directory."""
    target = default_config_path()
    if target.is_file() and not force:
        raise click.ClickException(f"Config already exists at {target}. Use --force to overwrite.")
    saved = ImpositionConfig().save_toml(target)
    click.echo(f"Initialized config at: {saved}")


@config_group.command("show")
@click.option(
    "-c",
    "--config",
    "config_path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="Inspect a specific TOML file instead of the user config.",
)
def config_show_cmd(config_path: Path | None) -> None:
    """Print the active resolved configuration as TOML."""
    cfg = load_base_config(config_path)
    click.echo(cfg.to_toml(), nl=False)


@config_group.command("edit")
def config_edit_cmd() -> None:
    """Open user config.toml in your default editor (creates it if missing)."""
    target = default_config_path()
    if not target.is_file():
        ImpositionConfig().save_toml(target)
    click.edit(filename=str(target))


@config_group.command("validate")
@click.argument(
    "config_path",
    required=False,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
def config_validate_cmd(config_path: Path | None) -> None:
    """Validate a TOML config file (defaults to user config.toml)."""
    target = config_path or default_config_path()
    if not target.is_file():
        raise click.ClickException(f"Config file not found: {target}")
    ImpositionConfig.from_toml(target)
    click.echo(f"Valid config: {target}")


@main.command("completion")
@click.argument("shell", type=click.Choice(["bash", "zsh", "fish"]))
def completion_cmd(shell: str) -> None:
    """Generate shell completion script for bash, zsh, or fish.

    Example:
      spi completion bash >> ~/.bashrc
      spi completion zsh >> ~/.zshrc
      spi completion fish > ~/.config/fish/completions/spi.fish
    """
    comp_cls = get_completion_class(shell)
    if comp_cls is None:
        raise click.ClickException(f"Unsupported shell: {shell}")
    comp = comp_cls(
        cli=main,
        ctx_args={},
        prog_name="spi",
        complete_var="_SPI_COMPLETE",
    )
    click.echo(comp.source(), nl=False)


@main.command("doctor")
def doctor_cmd() -> None:
    """Check runtime dependencies, config validity, and log directory health."""
    issues = 0
    click.echo(f"spi      : {__version__}")
    click.echo(f"python   : {platform.python_version()} ({platform.system()} {platform.machine()})")

    for pkg in ("click", "pypdf", "questionary", "reportlab"):
        try:
            mod = importlib.import_module(pkg)
            try:
                ver = importlib.metadata.version(pkg)
            except importlib.metadata.PackageNotFoundError:
                ver = getattr(mod, "__version__", getattr(mod, "Version", "bundled"))
            click.echo(f"dep/{pkg:<11}: ok ({ver})")
        except ImportError:
            click.echo(f"dep/{pkg:<11}: MISSING")
            issues += 1

    cfg_path = default_config_path()
    if cfg_path.is_file():
        try:
            ImpositionConfig.from_toml(cfg_path)
            click.echo(f"config   : valid ({cfg_path})")
        except Exception as exc:
            click.echo(f"config   : INVALID ({cfg_path}: {exc})")
            issues += 1
    else:
        click.echo(f"config   : default ({cfg_path} not created)")

    log_path = default_log_path()
    configured = configure_logging(log_path)
    if configured is not None:
        click.echo(f"logging  : writable ({configured})")
    else:
        click.echo(f"logging  : read-only fallback ({log_path} not writable)")

    if issues > 0:
        raise click.ClickException(f"Doctor found {issues} issue(s).")


if __name__ == "__main__":
    main()
