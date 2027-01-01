import typer

from pyrat.cli.port import port_app
from pyrat.cli.vessel import vessel_app
from pyrat.cli.recon import recon
from pyrat.cli.shell import run_interactive_shell
from .case import case_app

app = typer.Typer(help="PyRat: maritime OSINT CLI")

app.add_typer(vessel_app, name="vessel")
app.add_typer(case_app, name="case")
app.add_typer(port_app, name="port")
app.command(name="recon")(recon)


@app.command(name="shell")
def shell() -> None:
    run_interactive_shell(app)


@app.command(name="interactive")
def interactive() -> None:
    run_interactive_shell(app)
