"""piilocal-intel: Standalone CLI with multiple export formats."""
import argparse
import csv
import json
import sys
import os

# Add parent directory to path to import piilocal
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from piilocal import (phone, dea, vin, address, credit, emailtrace,
                      recalls, alias)

BANNER = """
piilocal-intel v0.1.2
Standalone OSINT Intelligence Tool

All data processed locally. No external logging.
Not a Consumer Reporting Agency.
"""


def export_json(data, output=None):
    """Export as JSON."""
    text = json.dumps(data, indent=2, default=str)
    if output:
        with open(output, 'w') as f:
            f.write(text)
        return f"Exported to {output}"
    return text


def export_csv(data, output=None):
    """Export as CSV (flat structure)."""
    if isinstance(data, dict):
        lines = []
        for k, v in data.items():
            lines.append(f"{k},{v}")
        text = "\n".join(lines)
    else:
        text = json.dumps(data)
    if output:
        with open(output, 'w') as f:
            f.write(text)
        return f"Exported to {output}"
    return text


def export_markdown(data, output=None):
    """Export as Markdown."""
    lines = ["# Intelligence Report\n"]
    if isinstance(data, dict):
        for k, v in data.items():
            lines.append(f"**{k}:** {v}")
    else:
        lines.append(json.dumps(data, indent=2, default=str))
    text = "\n".join(lines)
    if output:
        with open(output, 'w') as f:
            f.write(text)
        return f"Exported to {output}"
    return text


def export_html(data, output=None):
    """Export as HTML."""
    lines = [
        "<!DOCTYPE html>",
        "<html><head><title>Intelligence Report</title>",
        "<style>body{font-family:monospace;padding:20px;background:#f0f0f0}",
        "table{border-collapse:collapse}td,th{border:1px solid #000;padding:8px}",
        "</style></head><body>",
        "<h1>Intelligence Report</h1>",
        "<table>"
    ]
    if isinstance(data, dict):
        for k, v in data.items():
            lines.append(f"<tr><td><b>{k}</b></td><td>{v}</td></tr>")
    lines.extend(["</table></body></html>"])
    text = "\n".join(lines)
    if output:
        with open(output, 'w') as f:
            f.write(text)
        return f"Exported to {output}"
    return text


def export_data(data, fmt='json', output=None):
    """Export data in requested format."""
    exporters = {
        'json': export_json,
        'csv': export_csv,
        'markdown': export_markdown,
        'md': export_markdown,
        'html': export_html,
    }
    exporter = exporters.get(fmt, export_json)
    return exporter(data, output)


def cmd_phone(args):
    """Phone lookup."""
    result = phone.parse(args.query)
    print(export_data(result, args.format, args.output))


def cmd_dea(args):
    """DEA check."""
    result = dea.check(args.query)
    print(export_data(result, args.format, args.output))


def cmd_vin(args):
    """VIN decode."""
    result = vin.decode(args.query)
    print(export_data(result, args.format, args.output))


def cmd_address(args):
    """Address normalize & geocode."""
    norm = address.normalize(args.query)
    if not norm:
        result = {"error": "could not parse address"}
    else:
        geo = address.geocode(norm)
        result = {"normalized": norm, "geocode": geo}
    print(export_data(result, args.format, args.output))


def cmd_email(args):
    """Email verify."""
    result = emailtrace.analyze(args.query)
    print(export_data(result, args.format, args.output))


def cmd_recalls(args):
    """Vehicle recalls."""
    result = recalls.by_vehicle(args.make, args.model, args.year)
    print(export_data(result, args.format, args.output))


def cmd_alias(args):
    """Name aliases."""
    result = alias.variants(args.query)
    print(export_data(result, args.format, args.output))


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog='piilocal-intel',
        description='Standalone OSINT Intelligence Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  piilocal-intel phone 773-555-0117
  piilocal-intel phone 773-555-0117 --format json > result.json
  piilocal-intel dea BB1234563
  piilocal-intel vin 1HGCM82633A004352
  piilocal-intel email test@example.com --format csv
  piilocal-intel address "4412 N Oakley Ave, Chicago, IL 60625"
  piilocal-intel recalls Honda Accord 2003
  piilocal-intel alias "James Robert Smith"
        """
    )

    parser.add_argument('--version', action='version', version='%(prog)s 0.1.2')
    parser.add_argument('--format', choices=['json', 'csv', 'markdown', 'md', 'html'],
                       default='json', help='Output format (default: json)')
    parser.add_argument('--output', '-o', help='Output file (default: stdout)')

    subparsers = parser.add_subparsers(dest='module', help='Intelligence module')

    # Phone
    p_parser = subparsers.add_parser('phone', help='Phone number lookup')
    p_parser.add_argument('query', help='Phone number')
    p_parser.set_defaults(fn=cmd_phone)

    # DEA
    d_parser = subparsers.add_parser('dea', help='DEA registration')
    d_parser.add_argument('query', help='DEA number')
    d_parser.set_defaults(fn=cmd_dea)

    # VIN
    v_parser = subparsers.add_parser('vin', help='Vehicle VIN')
    v_parser.add_argument('query', help='VIN')
    v_parser.set_defaults(fn=cmd_vin)

    # Address
    a_parser = subparsers.add_parser('address', help='Address')
    a_parser.add_argument('query', help='Full address')
    a_parser.set_defaults(fn=cmd_address)

    # Email
    e_parser = subparsers.add_parser('email', help='Email verification')
    e_parser.add_argument('query', help='Email address')
    e_parser.set_defaults(fn=cmd_email)

    # Recalls
    r_parser = subparsers.add_parser('recalls', help='Vehicle recalls')
    r_parser.add_argument('make', help='Vehicle make')
    r_parser.add_argument('model', help='Vehicle model')
    r_parser.add_argument('year', type=int, help='Model year')
    r_parser.set_defaults(fn=cmd_recalls)

    # Alias
    al_parser = subparsers.add_parser('alias', help='Name aliases')
    al_parser.add_argument('query', help='Full name')
    al_parser.set_defaults(fn=cmd_alias)

    args = parser.parse_args()

    if not hasattr(args, 'fn'):
        print(BANNER)
        parser.print_help()
        sys.exit(0)

    try:
        args.fn(args)
    except Exception as e:
        print(json.dumps({"error": str(e)}, indent=2), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
