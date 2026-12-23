import argparse
import json
import sys

from . import clock
from .errors import BillingError
from .export import export_csv
from .invoice import close_period, find_invoice, void_invoice
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(prog="billing")
    parser.add_argument("dir")
    sub = parser.add_subparsers(dest="command", required=True)
    close = sub.add_parser("close")
    close.add_argument("customer")
    close.add_argument("period")
    close.add_argument("--at", required=True)
    show = sub.add_parser("show")
    show.add_argument("invoice")
    void = sub.add_parser("void")
    void.add_argument("invoice")
    void.add_argument("--at", required=True)
    sub.add_parser("export")
    args = parser.parse_args(argv)
    store = Store(args.dir)
    try:
        if args.command == "close":
            print(json.dumps(close_period(store, args.customer, args.period, clock.parse(args.at)), indent=2))
        elif args.command == "void":
            print(json.dumps(void_invoice(store, args.invoice, clock.parse(args.at)), indent=2))
        elif args.command == "show":
            invoice = find_invoice(store, args.invoice)
            if invoice is None:
                raise BillingError(f"unknown invoice: {args.invoice}")
            print(json.dumps(invoice, indent=2))
        else:
            sys.stdout.write(export_csv(store))
    except BillingError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
