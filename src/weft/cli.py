"""The ``weft`` command.

``weft report`` derives every ref a project's configuration records from a
git checkout, builds the holons with the source holons it is given, and
writes the traceability matrix, the component sections, and the gap analysis
of one ref, and with ``--compare`` what differs from another ref, as Markdown
or JSON. It makes no network request.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

from rdflib import Graph

from weft import profile
from weft.adapters import SourceGraph, read_dictionary, read_test_inventory
from weft.configuration import Configuration, RecordedRef, read_configuration
from weft.report import as_data, compare, render_comparison, render_report, report

LIBRARY_VARIABLE = "WEFT_SYSML_LIBRARY"
"""The environment variable that names the standard library directory by default."""

ADAPTERS: dict[str, Callable[[Path, Graph, Configuration], SourceGraph]] = {
    "dictionary": read_dictionary,
    "test_inventory": read_test_inventory,
}
"""The adapter each source option runs, by the option's destination."""


class SourceOption(NamedTuple):
    """A source holon named on the command line."""

    name: str
    """The source holon's name."""
    path: Path
    """The file the adapter reads."""
    ref: str
    """The name or full name of the recorded ref the adapter resolves keys against."""


class CommandError(ValueError):
    """The command cannot run on what it was given."""


def source_option(value: str) -> SourceOption:
    """Parse ``NAME=PATH@REF``.

    Raises:
        argparse.ArgumentTypeError: The value does not have that form.
    """
    name, _, rest = value.partition("=")
    path, _, ref = rest.rpartition("@")
    if not (name and path and ref):
        raise argparse.ArgumentTypeError(f"{value!r} is not NAME=PATH@REF")
    return SourceOption(name, Path(path), ref)


def recorded(configuration: Configuration, name: str) -> RecordedRef:
    """Return the recorded ref named ``name``, by its name or its full name.

    Raises:
        CommandError: No recorded ref, or more than one, has that name.
    """
    found = [ref for ref in configuration.refs if name in (ref.name, ref.full_name)]
    if not found:
        recorded_names = sorted(ref.full_name for ref in configuration.refs)
        raise CommandError(
            f"{name!r} is not a recorded ref; the recorded refs are {recorded_names}"
        )
    if len(found) > 1:
        raise CommandError(f"{name!r} names more than one recorded ref; give its full name")
    return found[0]


def parser() -> argparse.ArgumentParser:
    """Return the parser of the ``weft`` command's arguments."""
    command = argparse.ArgumentParser(prog="weft", description=__doc__.splitlines()[0])
    commands = command.add_subparsers(dest="command", required=True)
    reporting = commands.add_parser(
        "report",
        help="render the traceability matrix and the gap analysis of a ref",
        description="Render the traceability matrix and the gap analysis of a recorded ref.",
    )
    reporting.add_argument("ref", help="the recorded ref, by its name or its full name")
    reporting.add_argument(
        "--configuration", type=Path, required=True, help="the project's weft.toml"
    )
    reporting.add_argument(
        "--root",
        type=Path,
        default=Path(),
        help="the project's root directory, in a git working tree (default: .)",
    )
    reporting.add_argument(
        "--sources",
        action="append",
        required=True,
        metavar="PATTERN",
        help="a pattern relative to the root that selects the model's sources; repeatable",
    )
    reporting.add_argument(
        "--library",
        type=Path,
        help=f"the standard library directory (default: ${LIBRARY_VARIABLE})",
    )
    reporting.add_argument(
        "--profile",
        action="store_true",
        help="derive with the WeftProfile library package the Weft package ships",
    )
    for option in ADAPTERS:
        reporting.add_argument(
            f"--{option.replace('_', '-')}",
            dest=option,
            type=source_option,
            action="append",
            default=[],
            metavar="NAME=PATH@REF",
            help=f"a {option.replace('_', ' ')} source holon and the ref it is resolved "
            "against; repeatable",
        )
    reporting.add_argument("--compare", metavar="REF", help="the ref to compare the ref with")
    reporting.add_argument("--json", action="store_true", help="write JSON, not Markdown")
    return command


def run_report(arguments: argparse.Namespace) -> str:
    """Return the output of ``weft report``.

    Raises:
        CommandError: No standard library directory is given or it is not a
            directory, a ref is not recorded, or two source holons have one name.
        weft.configuration.ConfigurationError: The configuration is invalid.
        weft.refs.RefError: A ref or a source cannot be read from the checkout.
        weft.toolkit.ToolkitError: The toolkit cannot export the sources.
        weft.normative.DerivationError: The derivation fails.
        weft.adapters.AdapterError: A source file does not hold what its adapter reads.
        OSError: A source file cannot be read.
    """
    from weft.holons import Source, build_holons
    from weft.versions import derive_versions

    library = arguments.library or os.environ.get(LIBRARY_VARIABLE)
    if not library:
        raise CommandError(f"give --library or set {LIBRARY_VARIABLE}")
    if not Path(library).is_dir():
        raise CommandError(f"the standard library directory {library} is not a directory")
    files = [arguments.configuration, *([profile.CONFIGURATION] if arguments.profile else [])]
    configuration = read_configuration(*files)
    ref = recorded(configuration, arguments.ref)
    base_ref = None if arguments.compare is None else recorded(configuration, arguments.compare)
    versions = derive_versions(
        arguments.root,
        configuration,
        arguments.sources,
        Path(library),
        [profile.source()] if arguments.profile else [],
    )
    by_ref = {(version.ref.kind, version.ref.name): version for version in versions}
    sources: dict[str, Source] = {}
    for option, adapter in ADAPTERS.items():
        for given in getattr(arguments, option):
            if given.name in sources:
                raise CommandError(f"two source holons are named {given.name!r}")
            paired = recorded(configuration, given.ref)
            version = by_ref[(paired.kind, paired.name)]
            source = adapter(given.path, version.normative, configuration)
            for unresolved in source.unresolved:
                print(
                    f"weft: {given.name}: the key {unresolved.key!r} of {unresolved.record} "
                    f"names {len(unresolved.matches)} elements and links none",
                    file=sys.stderr,
                )
            sources[given.name] = Source(source, paired)
    dataset = build_holons(configuration, versions, sources)
    base = configuration.project_base()
    rendered = report(dataset, base, ref)
    if base_ref is None:
        if arguments.json:
            return json.dumps({"report": as_data(rendered)}, indent=2)
        return render_report(rendered)
    comparison = compare(report(dataset, base, base_ref), rendered)
    if arguments.json:
        return json.dumps(
            {"report": as_data(rendered), "comparison": as_data(comparison)}, indent=2
        )
    return render_report(rendered) + "\n" + render_comparison(comparison)


def one_line(message: str) -> str:
    """Return ``message`` as one line.

    A message of several lines becomes its first line, followed by its second
    when the first ends with a colon, and a count of the lines left out.
    """
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    if len(lines) <= 1:
        return lines[0] if lines else message
    shown = 2 if lines[0].endswith(":") else 1
    text = " ".join(lines[:shown])
    left = len(lines) - shown
    return f"{text} (and {left} more)" if left else text


COMMANDS: dict[str, Callable[[argparse.Namespace], str]] = {"report": run_report}
"""The function that runs each subcommand and returns its output."""


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``weft`` command.

    Returns:
        0 on success, and 1 when the command fails; the error is written to
        standard error.
    """
    arguments = parser().parse_args(argv)
    from weft.toolkit import ToolkitError

    try:
        output = COMMANDS[arguments.command](arguments)
    except OSError as error:
        described = f"{error.filename}: {error.strerror}" if error.filename else str(error)
        print(f"weft: {one_line(described)}", file=sys.stderr)
        return 1
    except (ValueError, ToolkitError) as error:
        print(f"weft: {one_line(str(error))}", file=sys.stderr)
        return 1
    sys.stdout.write(output if output.endswith("\n") else output + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
