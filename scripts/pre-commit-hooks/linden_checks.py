#!/usr/bin/env python3
"""
@file linden_checks.py
@brief Local copies of the secondlife/git-hooks v1.0.2 source checks.

The upstream hooks open files with the platform default text encoding and
crash with UnicodeDecodeError on sources that are not valid UTF-8 (legacy
Windows-1252 headers, for example).  These versions read raw bytes and decode
them leniently, so an odd byte can never abort the whole run.

The license and copyright checks also accept a --baseline file listing
legacy sources that predate the check.  Those files are reported only if
they are removed from the baseline; every other file must carry a notice.

$LicenseInfo:firstyear=2026&license=viewerlgpl$
Copyright (c) 2026 Folderstorm contributors.

This library is free software; you can redistribute it and/or
modify it under the terms of the GNU Lesser General Public
License as published by the Free Software Foundation;
version 2.1 of the License only.

This library is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
Lesser General Public License for more details.
$/LicenseInfo$
"""

import argparse
import re
import sys

OPENSOURCE_LICENSE_RE = re.compile(
    r"\$LicenseInfo:[^$]*\blicense=(lgpl|viewerlgpl|bsd|mit)\b", re.IGNORECASE
)
TRIGRAPH_RE = re.compile(r"\?\?[=/')!<>-]")


def eprint(msg):
    print(msg, file=sys.stderr)


def read_text(filename):
    with open(filename, "rb") as f:
        data = f.read()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        # Never fail on encoding: the checks only look for ASCII markers.
        return data.decode("latin-1")


def load_baseline(path):
    if not path:
        return set()
    entries = set()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                entries.add(line)
    return entries


def check_opensource_license(filenames, baseline):
    failed = False
    for filename in filenames:
        if filename in baseline:
            continue
        if not OPENSOURCE_LICENSE_RE.search(read_text(filename)):
            eprint("{}: No opensource license notice".format(filename))
            failed = True
    return failed


def check_copyright(filenames, baseline):
    failed = False
    for filename in filenames:
        if filename in baseline:
            continue
        if "Copyright" not in read_text(filename):
            eprint("{}: No copyright notice".format(filename))
            failed = True
    return failed


def check_no_trigraphs(filenames, baseline):
    failed = False
    for filename in filenames:
        found = {}
        for tri in TRIGRAPH_RE.findall(read_text(filename)):
            found[tri] = found.get(tri, 0) + 1
        for tri, count in found.items():
            failed = True
            eprint(
                "{}: [{}] {} {}".format(
                    filename, tri, count,
                    "occurrences" if count > 1 else "occurrence",
                )
            )
    if failed:
        eprint(
            "Commit contains trigraphs, see "
            "https://wiki.secondlife.com/wiki/Coding_Standard#Trigraphs "
            "for details."
        )
    return failed


def check_indent_with_spaces(filenames, baseline):
    failed = False
    for filename in filenames:
        count = sum(
            1 for line in read_text(filename).splitlines() if line.startswith("\t")
        )
        if count:
            failed = True
            eprint(
                "{}: {} {} starting with tabs found".format(
                    filename, count, "lines" if count > 1 else "line"
                )
            )
    return failed


CHECKS = {
    "opensource-license": check_opensource_license,
    "copyright": check_copyright,
    "no-trigraphs": check_no_trigraphs,
    "indent-with-spaces": check_indent_with_spaces,
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[2])
    parser.add_argument("check", choices=sorted(CHECKS))
    parser.add_argument(
        "--baseline", help="file listing legacy paths exempt from the check"
    )
    parser.add_argument("filenames", nargs="*", help="Filenames to check")
    args = parser.parse_args(argv)
    baseline = load_baseline(args.baseline)
    return int(bool(CHECKS[args.check](args.filenames, baseline)))


if __name__ == "__main__":
    sys.exit(main())
