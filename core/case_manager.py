from pathlib import Path
import json
import typer
from platformdirs import user_data_dir

base_dir = Path(user_data_dir("pyrat"))
config_dir = base_dir / "config"
cases_dir = base_dir / "cases"

config_file = config_dir / "config.json"

class CaseManager:
    def __init__(self):
        self.config_file = config_file
        self.cases_dir = cases_dir
        self._create_dirs()

    def _create_dirs(self):
        self.cases_dir.mkdir(parents=True, exist_ok=True)
        self.config_file.parent.mkdir(parents=True, exist_ok=True)

    def _case_path(self, name: str, *, creating=False):
        if not isinstance(name, str) or not name.strip(" .") or any(c in name for c in "/\\:\0"):
            raise typer.BadParameter("Use a single case name without path components.")
        path = self.cases_dir / name
        if path.resolve().parent != self.cases_dir.resolve():
            raise typer.BadParameter("Case must stay inside the cases directory.")
        if not creating and not path.is_dir():
            raise typer.BadParameter("Case does not exist.")
        return path

    def create_case(self, name: str):
        case_dir = self._case_path(name, creating=True)
        case_dir.mkdir()

    def list_cases(self):
        return [c.name for c in self.cases_dir.iterdir() if c.is_dir()]

    def select_case(self, name: str):
        self._case_path(name)
        config_data = {"active_case": name}
        self.config_file.write_text(json.dumps(config_data))

    def get_active_case(self):
        with open(self.config_file, "r") as f:
            config_data = json.load(f)
        return config_data["active_case"]

    def get_active_case_dir(self):
        active_case = self.get_active_case()
        return self._case_path(active_case)

    def status(self):
        typer.echo(f"Base Directory: {base_dir}")
        active_case_dir = self.get_active_case_dir()
        typer.echo(f"Active Case: {active_case_dir}")
