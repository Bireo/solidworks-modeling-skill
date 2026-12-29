# Security Policy

## Execution Model

`solidworks-modeling-skill` runs locally on Windows via Python (`pywin32`) against the active SOLIDWORKS COM session.

- `sw_kit.py` performs local COM calls and local filesystem operations (saving `.SLDPRT` / `.SLDASM` / `.SLDDRW` files, exporting PNGs, creating ZIP archives, and extracting them to a temporary folder for portability checks).
- The toolkit does not send telemetry, upload CAD files, or make outbound network requests during modeling.
- `install.ps1` and `install.py` fetch release files from `https://github.com/Bireo/solidworks-modeling-skill` (and run `pip install pywin32` on Windows if `pywin32` is missing).

## Supported Versions

Only the latest release on the `main` branch receives security fixes.

## Reporting a Vulnerability

If you find a security issue in the installers (`install.ps1`, `install.py`), archive extraction logic (`pack_and_verify_portability`), or skill scripts:

1. Do **not** open a public GitHub issue with exploit details.
2. Report it privately using [GitHub Security Advisories](https://github.com/Bireo/solidworks-modeling-skill/security/advisories/new).
3. Include reproduction steps, affected file paths, and impact.

You will receive an acknowledgment within 7 days.
