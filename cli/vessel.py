import typer

from pyrat.core.case_manager import CaseManager
from pyrat.core.vessel_service import lookup_vessel
from pyrat.core.ais_service import lookup_ais
from pyrat.core.sanctions_service import lookup_sanctions
from pyrat.core.recon_service import run_recon
from pyrat.core.shodan_service import lookup_shodan
from pyrat.core.anomaly_service import run_vessel_anomaly
from pyrat.cli.recon_output import render_recon_cli, render_vessel_anomaly_cli


vessel_app = typer.Typer(help="Vessel OSINT tools.")


@vessel_app.command()
def lookup(query: str, provider: str = "stub"):
    case_manager = CaseManager()
    result = lookup_vessel(case_manager, query, provider)
    typer.echo(f"JSON Path: {result['json_path']}")
    typer.echo(f"Raw Path: {result['raw_path']}")
    typer.echo(f"Result: {result['result']}")


@vessel_app.command()
def ais(query: str, provider: str = "stub"):
    case_manager = CaseManager()
    result = lookup_ais(case_manager, query, provider)
    typer.echo(f"JSON Path: {result['json_path']}")
    typer.echo(f"Raw Path: {result['raw_path']}")
    typer.echo(f"Result: {result['result']}")


@vessel_app.command()
def sanctions(query: str, provider: str = "stub"):
    case_manager = CaseManager()
    result = lookup_sanctions(case_manager, query, provider)

    typer.echo(f"JSON Path: {result['json_path']}")
    typer.echo(f"Raw Path: {result['raw_path']}")
    typer.echo(f"Result: {result['result']}")


@vessel_app.command()
def recon(
    query: str,
    debug: bool = typer.Option(False, "--debug", help="Enable lightweight debug stage output."),
):
    """
    Run full vessel reconnaissance.
    """
    case_manager = CaseManager()
    result = run_recon(case_manager, query, debug=debug)
    typer.echo(render_recon_cli(result))


@vessel_app.command()
def shodan(query: str, provider: str = "stub"):
    """
    Lookup maritime-related Shodan exposure information.
    """
    case_manager = CaseManager()
    result = lookup_shodan(case_manager, query, provider)

    typer.echo(f"JSON Path: {result['json_path']}")
    typer.echo(f"Raw Path: {result['raw_path']}")
    typer.echo(f"Result: {result['result']}")


@vessel_app.command()
def anomaly(
    target: str,
    debug: bool = typer.Option(False, "--debug", help="Enable lightweight debug stage output."),
):
    """Run conservative v1 vessel anomaly namespace workflow."""
    case_manager = CaseManager()
    result = run_vessel_anomaly(case_manager, target, debug=debug)
    typer.echo(render_vessel_anomaly_cli(result))
