"""Runs the app's lookups from a terminal: python osint.py domain example.com"""
import argparse
import json
import os
import sys
from pathlib import Path

from db import connect, init_db

DB_PATH = os.environ.get("OSINT_DB") or Path(__file__).resolve().parent / "osint.db"


def check_email(value, args):
    from scripts.email_lookup import find_accounts
    return with_db(lambda db: find_accounts(value, db=db))


def check_phone(value, args):
    from scripts.phone_info import analyze
    return analyze(value)


def check_domain(value, args):
    from scripts.domain_lookup import lookup
    return lookup(value)


def check_username(value, args):
    from scripts.username_dossier import find_handle
    return with_db(lambda db: find_handle(value, top_sites=args.sites, display_name=args.name, db=db))


def with_db(check):
    init_db(DB_PATH)
    db = connect(DB_PATH)
    try:
        return check(db)
    finally:
        db.close()


def show_changes(result):
    for c in result.get("changes", []):
        if c["errored"]:
            yield f"{c['provider']}: did not answer, so nothing was compared"
        elif not c["first_check"]:
            yield f"{c['provider']}: {len(c['added'])} new, {len(c['not_seen'])} not seen since the last check"
            yield from (f"  new: {link['b'].split(':', 1)[1]}" for link in c["added"])
            yield from (f"  not seen: {link['b'].split(':', 1)[1]}" for link in c["not_seen"])


def show_email(r):
    yield f"Registered on {len(r['found'])} sites ({r['answered']} of {r['total']} answered)"
    for f in r["found"]:
        hints = [h for h in (f["recovery_email"], f["recovery_phone"]) if h]
        yield "  " + " | ".join([f["domain"], *map(str, hints)])
    if r["gravatar"]["exists"]:
        yield f"Gravatar: {r['gravatar']['avatar_url']}"
    yield from show_changes(r)


def show_phone(r):
    yield f"{r['international']}: {'valid' if r['valid'] else 'not valid'}, {r['type']}, {r['country'] or 'unknown country'}"
    if r["time_zones"]:
        yield f"Time zones: {', '.join(r['time_zones'])}"


def show_domain(r):
    reg = r["registration"]
    if reg and not reg["registered"]:
        yield "Not registered"
    elif reg:
        yield f"Registrar: {reg['registrar'] or 'unknown'}"
        for event, date in reg["events"].items():
            yield f"{event.capitalize()}: {(date or '')[:10]}"
        yield f"Name servers: {', '.join(reg['nameservers'])}"
    for kind, values in r["dns"].items():
        yield f"{kind}: {', '.join(values)}"
    if r["subdomains"]:
        yield f"{len(r['subdomains'])} names in certificates:"
        yield from (f"  {name}" for name in r["subdomains"])
    for source, error in r["errors"].items():
        yield f"{source} did not answer: {error}"


def show_username(r):
    yield (f"{len(r['found'])} pages show this name, out of {r['sites_checked']} sites checked "
           f"({r['unverified']} claimed but not confirmed)")
    yield from (f"  {f['confidence']:<9} {f['site']}: {f['url']}" for f in r["found"])
    yield from show_changes(r)


COMMANDS = {
    "email": (check_email, show_email, "sites an address is registered on (about 10 seconds)"),
    "phone": (check_phone, show_phone, "country, line type and time zone, offline"),
    "domain": (check_domain, show_domain, "registration, DNS and certificate names"),
    "username": (check_username, show_username, "sites that show a username (about 2 minutes)"),
}


def read_values(args):
    values = list(args.values)
    if args.file:
        lines = Path(args.file).read_text(encoding="utf-8-sig").splitlines()
        values += [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    return list(dict.fromkeys(values))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="osint.py", description="Run the app's lookups from a terminal.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, (_, _, help_text) in COMMANDS.items():
        sub = commands.add_parser(name, help=help_text, description=help_text.capitalize())
        sub.add_argument("values", nargs="*", help=f"one or more {name} values")
        sub.add_argument("--file", help="text file with one value per line")
        sub.add_argument("--json", action="store_true", help="print the full results as JSON")
        if name == "username":
            sub.add_argument("--name", default="", help="the person's display name, to mark likely matches")
            sub.add_argument("--sites", type=int, default=50, help="how many sites to check (default 50)")
    args = parser.parse_args(argv)
    try:
        values = read_values(args)
    except OSError as error:
        parser.error(f"could not read {args.file}: {error.strerror}")
    if not values:
        parser.error(f"give at least one {args.command}, or --file")

    check, show, _ = COMMANDS[args.command]
    out, results, failed = sys.stdout, [], False
    for value in values:
        sys.stdout = sys.stderr  # the lookup libraries print their own messages
        try:
            result = {"query": value, "ok": True, **check(value, args)}
        except Exception as error:
            result, failed = {"query": value, "ok": False, "error": str(error)}, True
        finally:
            sys.stdout = out
        results.append(result)
        if not args.json:
            print(f"== {value}")
            print("\n".join(show(result)) if result["ok"] else f"Failed: {result['error']}", flush=True)
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False, default=str))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
