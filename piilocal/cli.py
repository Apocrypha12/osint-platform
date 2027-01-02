"""CLI for all piilocal intelligence modules."""
import argparse
import json
import sys

from . import (phone, dea, vin, address, credit, emailtrace,
               recalls, alias, courts, bundle, brokers, detect, recheck)


def cmd_phone(args):
    """Phone lookup: parse NANP numbers."""
    result = phone.parse(args.number)
    print(json.dumps(result, indent=2))


def cmd_dea(args):
    """DEA validation: check registration numbers."""
    result = dea.check(args.number)
    print(json.dumps(result, indent=2))


def cmd_vin(args):
    """VIN lookup: decode vehicles via NHTSA."""
    if args.plate:
        print(json.dumps(vin.plate_ok(args.plate), indent=2))
    else:
        print(json.dumps(vin.decode(args.vin), indent=2))


def cmd_address(args):
    """Address: normalize and geocode."""
    norm = address.normalize(args.line)
    if not norm:
        print(json.dumps({"error": "could not parse address"}, indent=2))
        return
    geo = address.geocode(norm)
    print(json.dumps({"normalized": norm, "geocode": geo}, indent=2))


def cmd_email(args):
    """Email: verify syntax, MX, SPF/DMARC."""
    result = emailtrace.analyze(args.email)
    print(json.dumps(result, indent=2))


def cmd_recalls(args):
    """Recalls: NHTSA vehicle safety recalls."""
    result = recalls.by_vehicle(args.make, args.model, args.year)
    print(json.dumps(result, indent=2))


def cmd_alias(args):
    """Aliases: generate name variations."""
    result = alias.variants(args.name)
    print(json.dumps(result, indent=2))


def cmd_credit(args):
    """Credit: track FICO/VantageScore readings."""
    credit.init()
    if args.action == "add":
        stamp = credit.record(args.score, args.model, args.bureau)
        print(f"[+] recorded {args.score} for {args.model} ({args.bureau}) on {stamp}")
    elif args.action == "show":
        credit.render()
    else:
        print(credit.FREE)


def cmd_brokers(args):
    """Brokers: PII data broker checking."""
    brokers.init()
    if args.action == "import":
        added, skipped = brokers.import_catalog(args.file,
                                                only_fillable=args.fillable,
                                                limit=args.limit)
        print(f"[+] imported {added}, skipped {skipped}")
    elif args.action == "list":
        for b in brokers.all_brokers():
            print(f"  {b['name']:<40} {b['domain']:<30}")
    elif args.action == "check":
        ident = {"full_name": args.name, "city": args.city,
                 "state": args.state, "zip": args.zip}
        recheck.run(args.identity_id or 1, ident, limit=args.limit)
    elif args.action == "listings":
        brokers.init()
        recheck.render(args.identity_id or 1)


def main():
    parser = argparse.ArgumentParser(description="piilocal Intelligence Tools")
    subparsers = parser.add_subparsers(dest='module', help='Module to use')

    # Phone
    p = subparsers.add_parser('phone', help='Phone number lookup')
    p.add_argument('number', help='Phone number to analyze')
    p.set_defaults(fn=cmd_phone)

    # DEA
    d = subparsers.add_parser('dea', help='DEA registration check')
    d.add_argument('number', help='DEA number to validate')
    d.set_defaults(fn=cmd_dea)

    # VIN
    v = subparsers.add_parser('vin', help='Vehicle VIN lookup')
    v.add_argument('vin', nargs='?', default='')
    v.add_argument('--plate', help='License plate (alternative to VIN)')
    v.set_defaults(fn=cmd_vin)

    # Address
    a = subparsers.add_parser('address', help='Address normalization & geocoding')
    a.add_argument('line', help='Full address line')
    a.set_defaults(fn=cmd_address)

    # Email
    e = subparsers.add_parser('email', help='Email verification')
    e.add_argument('email', help='Email address to analyze')
    e.set_defaults(fn=cmd_email)

    # Recalls
    r = subparsers.add_parser('recalls', help='Vehicle recall lookup')
    r.add_argument('make', help='Vehicle make')
    r.add_argument('model', help='Vehicle model')
    r.add_argument('year', type=int, help='Model year')
    r.set_defaults(fn=cmd_recalls)

    # Alias
    al = subparsers.add_parser('alias', help='Name variant generation')
    al.add_argument('name', help='Full name')
    al.set_defaults(fn=cmd_alias)

    # Credit
    c = subparsers.add_parser('credit', help='Credit score tracking')
    c.add_argument('action', choices=['add', 'show', 'free'])
    c.add_argument('score', nargs='?', type=int, default=0)
    c.add_argument('--model', default='fico8')
    c.add_argument('--bureau', default='equifax')
    c.set_defaults(fn=cmd_credit)

    # Brokers
    b = subparsers.add_parser('brokers', help='PII data broker checking')
    b.add_argument('action', choices=['import', 'list', 'check', 'listings'])
    b.add_argument('--file', help='CSV file to import')
    b.add_argument('--fillable', action='store_true')
    b.add_argument('--identity-id', type=int)
    b.add_argument('--name', help='Full name')
    b.add_argument('--city', help='City')
    b.add_argument('--state', help='State')
    b.add_argument('--zip', help='ZIP code')
    b.add_argument('--limit', type=int, default=200)
    b.set_defaults(fn=cmd_brokers)

    args = parser.parse_args()
    if not hasattr(args, 'fn'):
        parser.print_help()
        sys.exit(1)
    args.fn(args)


if __name__ == '__main__':
    main()
