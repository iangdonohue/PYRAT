import typer

from pyrat.cli.port_output import render_port_lookup_cli, render_port_recon_cli, render_port_anomaly_cli
from pyrat.core.case_manager import CaseManager
from pyrat.core.port_service import run_port_lookup, run_port_recon, run_port_anomaly


port_app = typer.Typer(help="Port OSINT tools.")


@port_app.command()
def lookup(port_name: str):
    """Normalize and return first-pass structured output for a port name."""
    case_manager = CaseManager()
    result = run_port_lookup(case_manager, port_name, debug=False)
    typer.echo(render_port_lookup_cli(result))


@port_app.command()
def recon(
    port_name: str,
    debug: bool = typer.Option(False, "--debug", help="Enable lightweight debug stage output."),
):
    """Run first-pass port reconnaissance workflow."""
    case_manager = CaseManager()
    result = run_port_recon(case_manager, port_name, debug=debug)
    typer.echo(render_port_recon_cli(result))


@port_app.command()
def anomaly(
    target: str,
    debug: bool = typer.Option(False, "--debug", help="Enable lightweight debug stage output."),
):
    """Run conservative v1 port anomaly namespace workflow."""
    case_manager = CaseManager()
    result = run_port_anomaly(case_manager, target, debug=debug)
    typer.echo(render_port_anomaly_cli(result))
