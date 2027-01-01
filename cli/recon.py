import typer

from pyrat.cli.recon_output import render_recon_cli
from pyrat.core.case_manager import CaseManager
from pyrat.core.recon_service import run_recon


recon_app = typer.Typer(help="Unified reconnaissance tools.", invoke_without_command=True)


@recon_app.callback()
def recon(
    target: str = typer.Argument(None, help="Target vessel/entity for reconnaissance."),
    debug: bool = typer.Option(False, "--debug", help="Enable lightweight debug stage output."),
):
    if not target:
        raise typer.BadParameter("TARGET is required. Usage: pyrat recon <target>")

    case_manager = CaseManager()
    result = run_recon(case_manager, target, debug=debug)
    typer.echo(render_recon_cli(result))
