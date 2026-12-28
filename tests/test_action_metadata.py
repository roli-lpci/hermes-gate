from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_marketplace_action_metadata_is_a_safe_composite_action() -> None:
    manifest = (ROOT / "action.yml").read_text(encoding="utf-8")

    assert "name: Hermes Gate" in manifest
    assert "using: composite" in manifest
    assert "uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0" in manifest
    assert 'default: 0.1.7' in manifest
    assert 'default: "3.11"' in manifest
    assert 'HERMES_GATE_VERSION: ${{ inputs.version }}' in manifest
    assert 'hermes-gate==${HERMES_GATE_VERSION}' in manifest
    assert 'HERMES_GATE_COMMAND: ${{ inputs.command }}' in manifest
    assert 'fast|full|review|doctor) hermes-gate "${HERMES_GATE_COMMAND}"' in manifest
    assert "command must be one of: fast, full, review, doctor" in manifest
