"""Runs the real experiment against your Azure resources: pytest -m live -s"""

import pytest

import mi_proof as mp

pytestmark = pytest.mark.live


def test_agent_reaches_key_vault_only_as_the_project_identity():
    cfg = mp.Config.from_env()
    azure = mp.Azure(cfg)
    azure.create_agent()
    steps = mp.prove(azure, cfg.project_principal_id, report=mp.print_step)
    failed = [f"{s.name} -> {s.detail}" for s in steps if not s.passed]
    assert not failed, "\n".join(failed)
    assert len(steps) == 6
