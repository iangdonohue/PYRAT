import typer

app = typer.Typer()

@app.command()
def case():
    """Manage cases."""
    typer.echo("case command")

@app.command()
def auth():
    """Manage authentication."""
    typer.echo("auth command")

@app.command()
def vessel():
    """Lookup vessel information."""
    typer.echo("vessel command")

@app.command()
def ais():
    """Manage AIS history."""
    typer.echo("ais command")

if __name__ == "__main__":
    app()
    