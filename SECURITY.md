# Security Policy

## Supported versions

HermesGate is pre-1.0 software. Security fixes are prepared for the latest released
minor version.

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |
| Earlier | No |

## Reporting a vulnerability

Email `roli@hermes-labs.ai` privately. Keep sensitive details out of public issues
and discussions.

Include the affected version, a minimal reproduction, impact, and any suggested
mitigation. Do not include credentials, private source, or client data. Maintainers
will acknowledge a complete report, investigate it, and coordinate disclosure.

## Trust boundaries

Gate runs the repository's configured commands and optional reviewer with your
local or CI account permissions. Inspect the profile and commands before running
Gate on unfamiliar code. A configured model reviewer can send the selected diff
to its provider. Use a reviewer approved for the repository's data.

Receipts are local records tied to the repository state. Treat the Git metadata,
profile, commands and reviewer as trusted inputs when relying on a receipt. A
receipt can be independently checked against that repository state but is not
signed release provenance.
