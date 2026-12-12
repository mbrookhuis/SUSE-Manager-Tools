#!/usr/bin/env python3

import smtools2


def main():
    hostname = "s157-01.mb.int"
    smt = smtools2.SMTools("test", hostname, True)
    smt.suman_login()
    smt.set_hostname(hostname)

if __name__ == "__main__":
    raise SystemExit(main())