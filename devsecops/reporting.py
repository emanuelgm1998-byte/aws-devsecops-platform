"""Render safe JSON, HTML summaries and auditable exception records."""
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

from .common import PlatformError, json_bytes, write_atomic


def exceptions(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    import json
    records = json.loads(path.read_bytes())
    if not isinstance(records, list):
        raise PlatformError("Exception inventory must be a JSON array.")
    for record in records:
        if (not isinstance(record, dict) or set(record) != {"id", "owner", "justification", "expires"}
                or not all(isinstance(value, str) and value.strip() for value in record.values())):
            raise PlatformError("Each exception requires an ID, owner, justification and expiry.")
        expiry = date.fromisoformat(record["expires"])
        record["status"] = "expired" if expiry < date.today() else "active"
    return records


def report(rows: list[dict], directory: Path, *, html: bool, exception_path: Path) -> None:
    totals = dict(Counter(row["state"] for row in rows))
    inventory = exceptions(exception_path)
    findings = Counter()
    for row in rows:
        findings.update(row.get("findings") or {})
    payload = {"schema_version": 1, "counts": totals, "findings_by_severity": dict(findings),
               "checks": rows, "exceptions": inventory}
    write_atomic(directory / "report.json", json_bytes(payload))
    if not html:
        (directory / "report.html").unlink(missing_ok=True)
        return
    checks = "".join(
        "<tr>" + "".join(f"<td>{escape(row[key])}</td>" for key in ("name", "state", "severity", "detail")) + "</tr>"
        for row in rows
    )
    register = "".join(f"<li>{escape(item['id'])} · {escape(item['owner'])} · "
                       f"{escape(item['status'])} · {escape(item['expires'])} · {escape(item['justification'])}</li>"
                       for item in inventory)
    figures = " · ".join(f"{count} {escape(state)}" for state, count in sorted(totals.items()))
    severities = " · ".join(f"{count} {escape(level)}" for level, count in sorted(findings.items()))
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AWS DevSecOps Platform | Validation</title>
<style>body{{background:#0d192b;color:#e5eefc;font:16px system-ui;margin:3rem auto;padding:0 1rem;max-width:70rem}}
h1{{color:#ffae46}} table{{border-collapse:collapse;width:100%}} td,th{{text-align:left;padding:.65rem;border-bottom:1px solid #405675}}
th{{background:#1b2e46}}</style><h1>Validation report</h1><p>{figures}</p>
<p>{severities}</p><table><thead><tr><th>Check</th><th>State</th><th>Severity</th><th>Detail</th></tr></thead>
<tbody>{checks}</tbody></table><h2>Exception register</h2><ul>{register or "<li>No exceptions recorded.</li>"}</ul></html>"""
    write_atomic(directory / "report.html", page.encode())
