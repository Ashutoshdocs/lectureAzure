"""Runs the whole lab. Needs only Python; every Azure command is printed first.

    python lab.py setup     create .venv and install packages
    python lab.py deploy    create the Azure resources and write .env
    python lab.py run       serve the chat at http://localhost
    python lab.py cli       chat in the terminal instead
    python lab.py clean     delete the Azure resources

What "deploy" does:

  1. az account show              checks that you are signed in
  2. az group create              makes a resource group, a folder for Azure resources
  3. az ad signed-in-user show    finds your user ID, so you can be given access
  4. az deployment group create   sends infra/main.bicep, and Azure builds what it describes
  5. writes .env                  saves the endpoint and deployment name for the Python app
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
DEFAULT_GROUP = "rg-foundry-bicep-python-dev"
DEFAULT_LOCATION = "eastus"
DEPLOYMENT = "foundry-dev"
TAG, TAG_VALUE = "created-by", "foundry-lab"


def az(*args, env=None, check=True):
    """Run an Azure CLI command and return its parsed JSON output."""
    exe = shutil.which("az")
    if not exe:
        sys.exit("Azure CLI not found. Install it (see README), then open a new terminal.")
    print("  > az " + " ".join(args), flush=True)
    result = subprocess.run(
        [exe, *args, "--output", "json"],
        stdout=subprocess.PIPE, text=True, encoding="utf-8", env={**os.environ, **(env or {})},
    )
    if result.returncode:
        if check:
            sys.exit("\nThat Azure command failed. The reason is in the message above.")
        return None
    return json.loads(result.stdout) if result.stdout.strip() else None


def sign_in():
    account = az("account", "show", check=False)
    if account is None:
        sys.exit("Sign in first: az login")
    print(f"\nSubscription: {account['name']} ({account['id']})\n")


# The tag put on the group at creation is how "clean" knows it is safe to delete.
def group_is_ours(name):
    """None if the group does not exist, else whether this lab created it."""
    if not az("group", "exists", "--name", name):
        return None
    tags = az("group", "show", "--name", name).get("tags") or {}
    return tags.get(TAG) == TAG_VALUE


def setup(_):
    """A virtual environment (.venv) keeps this lab's packages apart from other projects."""
    if sys.version_info < (3, 10):
        sys.exit("This lab needs Python 3.10 or newer.")
    if not VENV_PYTHON.exists():
        print("Creating .venv ...", flush=True)
        venv.create(ROOT / ".venv", with_pip=True)
    subprocess.run(
        [VENV_PYTHON, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
         "-r", ROOT / "requirements.txt"], check=True)
    print("Ready. Next: python lab.py run --demo   or   python lab.py deploy")


def deploy(args):
    sign_in()
    ours = group_is_ours(args.group)
    if ours is False:
        sys.exit(f"Resource group '{args.group}' exists but this lab did not create it. "
                 "Pick another name with --group.")
    if not args.yes:
        answer = input(f"Deploy to '{args.group}' in this subscription? Model use is billed per token. [y/N] ")
        if answer.strip().lower() not in {"y", "yes"}:
            sys.exit("Nothing was created.")
    if ours is None:
        az("group", "create", "--name", args.group, "--location", args.location,
           "--tags", f"{TAG}={TAG_VALUE}")

    principal = "" if args.skip_role else az("ad", "signed-in-user", "show")["id"]
    print("\nDeploying. This usually takes a few minutes.", flush=True)
    result = az(
        "deployment", "group", "create", "--resource-group", args.group, "--name", DEPLOYMENT,
        "--template-file", str(ROOT / "infra" / "main.bicep"),
        "--parameters", str(ROOT / "infra" / "parameters" / "dev.bicepparam"),
        env={"AZURE_PRINCIPAL_ID": principal},
    )
    outputs = result["properties"]["outputs"]
    (ROOT / ".env").write_text(
        "# Written by lab.py deploy. Contains no secrets.\n"
        f"AZURE_OPENAI_ENDPOINT={outputs['endpoint']['value']}\n"
        f"AZURE_OPENAI_DEPLOYMENT={outputs['modelDeploymentName']['value']}\n"
        "AZURE_TOKEN_CREDENTIALS=AzureCliCredential\n", encoding="utf-8")
    print("\nDeployed, and .env is written. Next: python lab.py run")
    print("If the first message says access is refused, wait 5 minutes and resend it.")


def start(script, extra):
    """Run an app file with the .venv Python, so you never need to activate it."""
    if not VENV_PYTHON.exists():
        sys.exit("Run this first: python lab.py setup")
    try:
        sys.exit(subprocess.run([VENV_PYTHON, ROOT / "app" / script, *extra]).returncode)
    except KeyboardInterrupt:
        print("\nStopped.")


def clean(args):
    sign_in()
    ours = group_is_ours(args.group)
    if ours is None:
        sys.exit(f"Resource group '{args.group}' does not exist. Nothing to delete.")
    if not ours:
        sys.exit(f"Resource group '{args.group}' was not created by this lab, so it was left alone.")
    print("\nThis permanently deletes everything in the group:")
    for item in az("resource", "list", "--resource-group", args.group):
        print(f"  - {item['name']} ({item['type']})")
    if input(f"\nType the group name ({args.group}) to delete it: ").strip() != args.group:
        sys.exit("Names did not match. Nothing was deleted.")
    accounts = az("cognitiveservices", "account", "list", "--resource-group", args.group)
    az("group", "delete", "--name", args.group, "--yes")
    # Deleted accounts are kept for recovery and hold on to their name and quota.
    for account in accounts:
        az("cognitiveservices", "account", "purge", "--name", account["name"],
           "--resource-group", args.group, "--location", account["location"])
    (ROOT / ".env").unlink(missing_ok=True)
    print("\nAll Azure resources from this lab are gone.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup")
    p = commands.add_parser("deploy")
    p.add_argument("--group", default=DEFAULT_GROUP)
    p.add_argument("--location", default=DEFAULT_LOCATION)
    p.add_argument("--skip-role", action="store_true", help="do not assign the model role to yourself")
    p.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    p = commands.add_parser("clean")
    p.add_argument("--group", default=DEFAULT_GROUP)
    commands.add_parser("run", help="options: --demo --port N --no-browser", add_help=False)
    commands.add_parser("cli", help="options: --demo", add_help=False)

    args, extra = parser.parse_known_args()
    if args.command in {"run", "cli"}:
        start("main.py" if args.command == "run" else "cli.py", extra)
    elif extra:
        parser.error("unknown option: " + " ".join(extra))
    else:
        {"setup": setup, "deploy": deploy, "clean": clean}[args.command](args)


if __name__ == "__main__":
    main()
