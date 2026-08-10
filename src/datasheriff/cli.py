import typer
import httpx
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import uvicorn
import subprocess

app = typer.Typer(help="DataSheriff CLI")
console = Console()

API_URL = "http://localhost:8000"

@app.command()
def start():
    """Start the DataSheriff API server and watchdog"""
    console.print(Panel.fit("Starting DataSheriff Server...", style="bold green"))
    uvicorn.run("datasheriff.api.main:app", host="0.0.0.0", port=8000, reload=True)

@app.command()
def trigger(urn: str):
    """Manually trigger an incident investigation for a URN"""
    try:
        resp = httpx.post(f"{API_URL}/api/incidents/trigger", json={"urn": urn})
        resp.raise_for_status()
        data = resp.json()
        console.print(Panel(f"Incident triggered successfully!\nID: {data['id']}\nURN: {data['urn']}", style="bold green"))
    except Exception as e:
        console.print(f"[bold red]Failed to trigger incident:[/bold red] {e}")

@app.command()
def status():
    """Show watchdog status and recent incidents"""
    try:
        w_resp = httpx.get(f"{API_URL}/api/watchdog/status")
        w_resp.raise_for_status()
        w_data = w_resp.json()
        
        i_resp = httpx.get(f"{API_URL}/api/incidents")
        i_resp.raise_for_status()
        incidents = i_resp.json()
        
        console.print(f"Watchdog Running: [bold {'green' if w_data['is_running'] else 'red'}]{w_data['is_running']}[/]")
        console.print(f"Last Check: {w_data['last_check']}")
        
        table = Table(title="Recent Incidents")
        table.add_column("ID", style="cyan")
        table.add_column("URN")
        table.add_column("Status", style="magenta")
        table.add_column("Created At")
        
        for inc in incidents[:5]:
            table.add_row(inc["id"], inc["urn"], inc["status"], inc["created_at"])
            
        console.print(table)
    except Exception as e:
        console.print(f"[bold red]Failed to fetch status:[/bold red] {e}")

@app.command()
def demo():
    """Run the full demo scenario"""
    console.print(Panel("Running DataSheriff Demo", style="bold blue"))
    subprocess.run(["bash", "./demo/simulate_incident.sh"])

def main():
    app()

if __name__ == "__main__":
    main()

