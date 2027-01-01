import typer
from pyrat.core.case_manager import CaseManager

case_app = typer.Typer(help="Manage cases.")

@case_app.command()
def create(name: str):
    CaseManager().create_case(name)

@case_app.command()
def list():
    for c in CaseManager().list_cases():
        typer.echo(c)

@case_app.command()
def select(name: str):
    CaseManager().select_case(name)

@case_app.command()
def status():
    typer.echo(CaseManager().status())