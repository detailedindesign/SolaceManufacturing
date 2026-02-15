"""Root Typer application — registers every sub-command group."""

import typer

from solace_manufacturing.cli.compliance_cmd import compliance_app
from solace_manufacturing.cli.config_cmd import config_app
from solace_manufacturing.cli.dashboard_cmd import dashboard_app
from solace_manufacturing.cli.inspect_cmd import inspect_app
from solace_manufacturing.cli.spc_cmd import spc_app
from solace_manufacturing.cli.supplier_cmd import supplier_app
from solace_manufacturing.cli.trace_cmd import trace_app
from solace_manufacturing.cli.translate_cmd import translate_app

app = typer.Typer(
    name="solace",
    help="SolaceManufacturing - Manufacturing QA toolkit powered by SolaceSentry AI",
    no_args_is_help=True,
)

app.add_typer(config_app, name="config")
app.add_typer(inspect_app, name="inspect")
app.add_typer(spc_app, name="spc")
app.add_typer(supplier_app, name="supplier")
app.add_typer(compliance_app, name="compliance")
app.add_typer(translate_app, name="translate")
app.add_typer(trace_app, name="trace")
app.add_typer(dashboard_app, name="dashboard")
