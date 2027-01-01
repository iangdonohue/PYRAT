import os
import shlex
from typing import Optional

import typer

from pyrat.core.config import get_env_load_status, get_shodan_api_key


SHELL_PROMPT = "pyrat> "
WIZARD_PROMPT = "wizard> "
CANCEL_TOKENS = {"cancel", "exit", "quit", "q"}

ASCII_BANNER = r"""
   ____        ____      _
  / __ \__  __/ __ \__ _| |_
 / /_/ / / / / /_/ / _` | __|
/ ____/ /_/ / _, _/ (_| | |_
/_/    \__, /_/ |_|\__,_|\__|
      /____/
        Py-Rat
"""


def _print_startup() -> None:
    typer.echo(ASCII_BANNER.strip("\n"))
    typer.echo("PyRat alpha CLI for maritime reconnaissance workflows.")
    typer.echo("Type help for commands. Type exit or quit to leave.\n")


def _print_help() -> None:
    typer.echo("Available shell commands:")
    typer.echo("  help   - show this help")
    typer.echo("  status - show lightweight runtime status")
    typer.echo("  about  - describe PyRat and alpha limitations")
    typer.echo("  wizard - guided workflow helper")
    typer.echo("  clear  - clear terminal screen")
    typer.echo("  exit   - leave shell")
    typer.echo("  quit   - leave shell")
    typer.echo("")
    typer.echo("Command families available:")
    typer.echo("  recon <target> [--debug]")
    typer.echo("  vessel <lookup|ais|sanctions|recon|shodan|anomaly> ...")
    typer.echo("  port <lookup|recon|anomaly> ...")
    typer.echo("  case ...")
    typer.echo("")
    typer.echo("Examples:")
    typer.echo("  recon 8.8.8.8")
    typer.echo("  recon google.com --debug")
    typer.echo("  vessel lookup evergiven")
    typer.echo("  vessel anomaly evergiven --debug")
    typer.echo("  port lookup singapore")
    typer.echo("  port recon rotterdam --debug")


def _print_status() -> None:
    env_status = get_env_load_status()
    shodan_configured = bool(get_shodan_api_key())
    typer.echo("PyRat status:")
    typer.echo(
        f"  local .env support: loaded={env_status.get('loaded')} "
        f"reason={env_status.get('reason')} path={env_status.get('path')}"
    )
    typer.echo(f"  shodan configured: {'yes' if shodan_configured else 'no'}")
    typer.echo("  supported namespaces: recon, vessel, port, case")


def _print_about() -> None:
    typer.echo("PyRat is a lightweight maritime OSINT CLI for recon, vessel, and port workflows.")
    typer.echo("Current alpha emphasizes conservative outputs and debug/report artifacts.")
    typer.echo("Limitations: provider coverage is evolving and some workflows may use stub data.")


def _clear_screen() -> None:
    try:
        os.system("cls" if os.name == "nt" else "clear")
    except Exception:
        pass


def _is_cancel(value: str) -> bool:
    return value.strip().lower() in CANCEL_TOKENS


def _run_root_command(root_app: typer.Typer, command_line: str) -> None:
    try:
        args = shlex.split(command_line)
    except ValueError as exc:
        typer.echo(f"Parse error: {exc}")
        return

    try:
        root_app(args=args, prog_name="pyrat", standalone_mode=False)
    except SystemExit:
        return
    except Exception as exc:
        typer.echo(f"Command failed: {exc}")


def _prompt_menu(question: str, options: list[str]) -> Optional[int]:
    typer.echo(question)
    for idx, option in enumerate(options, start=1):
        typer.echo(f"  {idx}. {option}")
    typer.echo("  0. Cancel")

    while True:
        raw = input(f"{WIZARD_PROMPT}Choose a number: ").strip()
        if not raw:
            typer.echo("Please enter a number.")
            continue
        if _is_cancel(raw) or raw == "0":
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw)
        typer.echo(f"Invalid choice '{raw}'. Enter 1-{len(options)} or 0 to cancel.")


def _prompt_text(prompt: str) -> Optional[str]:
    while True:
        value = input(f"{WIZARD_PROMPT}{prompt}").strip()
        if _is_cancel(value):
            return None
        if value:
            return value
        typer.echo("Input cannot be empty. Type a value or 'cancel'.")


def _run_wizard_vessel(root_app: typer.Typer) -> None:
    knows_vessel = _prompt_menu("Do you already know the vessel?", ["Yes", "No, show examples"])
    if knows_vessel is None:
        typer.echo("Wizard cancelled.")
        return

    action = _prompt_menu("What would you like to run?", ["Vessel lookup", "Vessel anomaly"])
    if action is None:
        typer.echo("Wizard cancelled.")
        return

    vessel_name: Optional[str]
    if knows_vessel == 1:
        vessel_name = _prompt_text("Enter vessel name: ")
    else:
        examples = ["Ever Given", "MSC Zoe", "Maersk Alabama"]
        pick = _prompt_menu("Pick an example vessel:", examples)
        vessel_name = None if pick is None else examples[pick - 1]

    if vessel_name is None:
        typer.echo("Wizard cancelled.")
        return

    command = f"vessel lookup {shlex.quote(vessel_name)}" if action == 1 else f"vessel anomaly {shlex.quote(vessel_name)}"
    typer.echo(f"\n[Wizard] Running: {command}")
    _run_root_command(root_app, command)


def _run_wizard_port(root_app: typer.Typer) -> None:
    knows_port = _prompt_menu("Do you already know the port?", ["Yes", "No, show examples"])
    if knows_port is None:
        typer.echo("Wizard cancelled.")
        return

    action = _prompt_menu("What would you like to run?", ["Port lookup", "Port recon"])
    if action is None:
        typer.echo("Wizard cancelled.")
        return

    port_name: Optional[str]
    if knows_port == 1:
        port_name = _prompt_text("Enter port name: ")
    else:
        examples = ["Singapore", "Rotterdam", "Long Beach"]
        pick = _prompt_menu("Pick an example port:", examples)
        port_name = None if pick is None else examples[pick - 1]

    if port_name is None:
        typer.echo("Wizard cancelled.")
        return

    command = f"port lookup {shlex.quote(port_name)}" if action == 1 else f"port recon {shlex.quote(port_name)}"
    typer.echo(f"\n[Wizard] Running: {command}")
    _run_root_command(root_app, command)


def _run_wizard_recon(root_app: typer.Typer) -> None:
    target = _prompt_text("Enter IP or domain: ")
    if target is None:
        typer.echo("Wizard cancelled.")
        return

    command = f"recon {shlex.quote(target)}"
    typer.echo(f"\n[Wizard] Running: {command}")
    _run_root_command(root_app, command)


def _run_wizard_quick_scan(root_app: typer.Typer) -> None:
    target = _prompt_text("Enter target for quick scan: ")
    if target is None:
        typer.echo("Wizard cancelled.")
        return

    commands = [
        f"recon {shlex.quote(target)}",
        f"vessel anomaly {shlex.quote(target)}",
        f"port anomaly {shlex.quote(target)}",
    ]
    typer.echo("\n[Wizard] Quick scan will run best-effort recon + anomaly checks.")
    for command in commands:
        typer.echo(f"[Wizard] Running: {command}")
        _run_root_command(root_app, command)


def _run_wizard_not_sure(root_app: typer.Typer) -> None:
    workflows = [
        ("Try vessel lookup on Ever Given", "vessel lookup evergiven"),
        ("Try port recon on Singapore", "port recon singapore"),
        ("Try network recon on 8.8.8.8", "recon 8.8.8.8"),
    ]
    choice = _prompt_menu("Not sure? Pick a starter workflow:", [item[0] for item in workflows])
    if choice is None:
        typer.echo("Wizard cancelled.")
        return

    label, command = workflows[choice - 1]
    typer.echo(f"\n[Wizard] {label}")
    typer.echo(f"[Wizard] Running: {command}")
    _run_root_command(root_app, command)


def _run_wizard(root_app: typer.Typer) -> None:
    typer.echo("\nPyRat Wizard")
    typer.echo("Type 'cancel' at any prompt to stop.\n")

    choice = _prompt_menu(
        "What are you looking for?",
        [
            "Vessel investigation",
            "Port investigation",
            "Network recon",
            "Quick scan",
            "Not sure",
        ],
    )
    if choice is None:
        typer.echo("Wizard cancelled.")
        return

    if choice == 1:
        _run_wizard_vessel(root_app)
    elif choice == 2:
        _run_wizard_port(root_app)
    elif choice == 3:
        _run_wizard_recon(root_app)
    elif choice == 4:
        _run_wizard_quick_scan(root_app)
    else:
        _run_wizard_not_sure(root_app)


def run_interactive_shell(root_app: typer.Typer) -> None:
    _print_startup()

    while True:
        try:
            line = input(SHELL_PROMPT)
        except (EOFError, KeyboardInterrupt):
            typer.echo("\nLeaving PyRat shell.")
            break

        line = line.strip()
        if not line:
            continue

        lowered = line.lower()
        if lowered in {"exit", "quit"}:
            typer.echo("Leaving PyRat shell.")
            break
        if lowered == "help":
            _print_help()
            continue
        if lowered == "status":
            _print_status()
            continue
        if lowered == "about":
            _print_about()
            continue
        if lowered == "wizard":
            _run_wizard(root_app)
            continue
        if lowered == "clear":
            _clear_screen()
            continue

        _run_root_command(root_app, line)
