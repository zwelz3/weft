"""Derive the projections, the normative graph restated in the thread's vocabulary.

``docs/graph-contract.md`` (Projection vocabulary) states the terms, their
ranges, and the normative-graph pattern each derives from, which terms the
report graph holds (decision 0016), and which the content graph holds
(decision 0010, Element content).
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterable, Mapping, Sequence
from functools import cache
from pathlib import Path
from typing import NamedTuple

from rdflib import RDF, Graph, Literal, Namespace, URIRef, Variable
from rdflib.collection import Collection
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.sparql import Query
from rdflib.term import Node

from weft.vocabulary import OSLC_QM, OSLC_RM, PROFILE_PROPERTY, PROJECTION, TOOLKIT_PROPERTY

SYSML = Namespace("https://www.omg.org/spec/SysML/20250201/")

CONSTRUCTS = Path(__file__).with_name("construct")
"""The directory of CONSTRUCT queries, one ``.rq`` file per term group."""

REPORT_CONSTRUCTS = CONSTRUCTS / "report"
"""The directory of the report graph's CONSTRUCT queries, one ``.rq`` file per term group."""

CONTENT_CONSTRUCTS = CONSTRUCTS / "content"
"""The directory of the content graph's CONSTRUCT queries, one ``.rq`` file per term group."""

CLAIMS = CONSTRUCTS / "satisfy.rq"
"""The query that mints each ``proj:SatisfyClaim`` from a ``satisfy`` usage."""

TEMPLATE = re.compile(r"CONSTRUCT\s*\{[^{}]*\}\s*WHERE")
"""A CONSTRUCT query's template, up to its WHERE keyword."""

NUMBERS = (SYSML.LiteralInteger, SYSML.LiteralRational)
INTEGER_DIGITS = 4300
"""The number of digits of the longest integer the content graph states, which is the longest
Python converts from a string by default."""
PLAIN_LITERALS = (SYSML.LiteralString, SYSML.LiteralBoolean)

VOCABULARY = Path(__file__).with_name("vocabularies") / "projection.ttl"
"""The projection vocabulary, every term labeled draft."""


SIGNS = ("+", "-")
"""The operators that state the sign of a number."""
QUANTITY = "["
"""The operator that states a quantity, from a number and its measurement reference."""
POWERS = ("^", "**")
"""The operators that raise a unit to a power."""


class ElementNames(NamedTuple):
    """The names of an element of the standard library, which the normative graph lacks."""

    qualified_name: str
    """The element's qualified name."""
    short_name: str | None
    """The element's declared short name, or ``None`` when it declares none."""


class ClaimVerdict(NamedTuple):
    """The verdict sysml-toolkit's ``verify`` gives one ``satisfy`` usage."""

    usage: str
    """The usage's ``@id``."""
    verdict: str
    """``"satisfied"``, ``"violated"``, or ``"undecided"``."""


class Projection(NamedTuple):
    """A derived projection."""

    graph: Graph
    """The projected triples."""
    report: Graph
    """The report graph: the triples of the report terms (decision 0016)."""
    unattached: list[ClaimVerdict]
    """The verdicts attached to no claim: each one whose ``satisfy`` usage
    projects to no ``proj:SatisfyClaim``, and every verdict for a claim whose
    usages were given different verdicts."""


def construct_queries() -> list[Path]:
    """Return the CONSTRUCT query files of the projection graph in name order."""
    return sorted(CONSTRUCTS.glob("*.rq"))


def report_queries() -> list[Path]:
    """Return the CONSTRUCT query files of the report graph in name order."""
    return sorted(REPORT_CONSTRUCTS.glob("*.rq"))


def content_queries() -> list[Path]:
    """Return the CONSTRUCT query files of the content graph in name order."""
    return sorted(CONTENT_CONSTRUCTS.glob("*.rq"))


def vocabulary() -> Graph:
    """Return the projection vocabulary graph."""
    return Graph().parse(VOCABULARY, format="turtle")


@cache
def prepared(path: Path) -> Query:
    """Return the query in ``path``, parsed once per process."""
    return prepareQuery(path.read_text(encoding="utf-8"))


@cache
def claim_selection() -> Query:
    """Return ``satisfy.rq`` with its CONSTRUCT template replaced by ``SELECT ?usage ?claim``.

    Raises:
        ValueError: ``satisfy.rq`` does not have exactly one CONSTRUCT template.
    """
    select, replaced = TEMPLATE.subn(
        "SELECT ?usage ?claim WHERE", CLAIMS.read_text(encoding="utf-8")
    )
    if replaced != 1:
        raise ValueError(f"{CLAIMS.name} has no single CONSTRUCT template")
    return prepareQuery(select)


def claims_by_usage(normative: Graph, base: str) -> dict[URIRef, URIRef]:
    """Return the ``proj:SatisfyClaim`` each ``satisfy`` usage of ``normative`` projects to.

    The usages are those the WHERE clause of ``satisfy.rq`` matches, so a negated
    usage has no entry. Not safe to call from more than one thread at a time,
    because the parsed query is shared within the process.

    Raises:
        ValueError: ``satisfy.rq`` does not have exactly one CONSTRUCT template.
    """
    claims: dict[URIRef, URIRef] = {}
    selection = claim_selection()
    for binding in normative.query(selection, initBindings={"base": Literal(base)}).bindings:
        usage, claim = binding.get(Variable("usage")), binding.get(Variable("claim"))
        if isinstance(usage, URIRef) and isinstance(claim, URIRef):
            claims[usage] = claim
    return claims


def constructed(normative: Graph, queries: Iterable[Path], base: str | None = None) -> Graph:
    """Return the union of the graphs ``queries`` construct from ``normative``.

    Each query runs with ``?base`` bound to ``base`` when it is given.

    Not safe to call from more than one thread at a time, because the parsed
    queries are shared within the process.
    """
    graph = Graph()
    graph.bind("proj", PROJECTION)
    bindings = {} if base is None else {"base": Literal(base)}
    for path in queries:
        graph += normative.query(prepared(path), initBindings=bindings).graph or Graph()
    return graph


def project(
    normative: Graph,
    verdicts: Iterable[ClaimVerdict],
    iris: Mapping[str, URIRef],
    base: str,
) -> Projection:
    """Derive the projection of one project's normative graph.

    Args:
        normative: The normative graph ``weft.normative.derive`` returns.
        verdicts: The verdict of each ``satisfy`` usage, as
            ``weft.toolkit.export`` returns them.
        iris: The IRI of each element by ``@id``, as
            ``weft.normative.element_iris`` returns them for the same elements.
        base: The project's base, under which each claim is minted.

    Returns:
        The projection graph, with each claim's verdict as ``proj:verdict``;
        the report graph; and the verdicts attached to no claim.

    Not safe to call from more than one thread at a time, because the parsed
    queries are shared within the process.
    """
    graph = constructed(normative, construct_queries(), base)
    report = constructed(normative, report_queries(), base)
    report.bind("oslc_rm", OSLC_RM)
    report.bind("oslc_qm", OSLC_QM)
    report.bind("wp", PROFILE_PROPERTY)
    claims = claims_by_usage(normative, base)
    found: dict[URIRef, list[ClaimVerdict]] = {}
    unattached: list[ClaimVerdict] = []
    for verdict in verdicts:
        usage = iris.get(verdict.usage)
        claim = claims.get(usage) if usage else None
        if claim is None:
            unattached.append(verdict)
        else:
            found.setdefault(claim, []).append(verdict)
    for claim, given in found.items():
        if len({verdict.verdict for verdict in given}) == 1:
            graph.add((claim, PROJECTION.verdict, Literal(given[0].verdict)))
        else:
            unattached.extend(given)
    return Projection(graph, report, unattached)


class UnitFactor(NamedTuple):
    """One factor of a unit that is a product of powers."""

    expression: Node
    """The expression that references the factor's element."""
    reference: Node
    """The IRI of that element."""
    exponent: int
    """The exponent of the element in the unit, negative in a divisor."""


class Quantity(NamedTuple):
    """A number with a unit or another measurement reference."""

    number: Literal
    """The number, with its sign."""
    unit: Node | list[UnitFactor]
    """The IRI of the element the model names as the unit, or the factors of a unit that is an
    expression."""


class ValueItem(NamedTuple):
    """One item of a feature's value."""

    expression: Node
    """The expression that states the item."""
    value: Node | Quantity
    """The item: a literal, the IRI of the element the expression references, or a quantity."""


def feature_value(normative: Graph, feature: Node) -> Node | None:
    """Return the expression the ``FeatureValue`` of ``feature`` holds, if it has one."""
    membership = normative.value(None, TOOLKIT_PROPERTY.featureWithValue, feature)
    return None if membership is None else normative.value(membership, TOOLKIT_PROPERTY.value)


def argument_values(normative: Graph, expression: Node) -> list[Node]:
    """Return the expressions given as the arguments of an operator expression, in order."""
    arguments = []
    owned = normative.value(expression, TOOLKIT_PROPERTY.ownedRelationship)
    for relationship in [] if owned is None else Collection(normative, owned):
        if (relationship, RDF.type, SYSML.ParameterMembership) not in normative:
            continue
        parameter = normative.value(relationship, TOOLKIT_PROPERTY.ownedMemberElement)
        value = None if parameter is None else feature_value(normative, parameter)
        if value is not None:
            arguments.append(value)
    return arguments


def operation(normative: Graph, expression: Node) -> tuple[str, list[Node]]:
    """Return the operator of ``expression`` and its arguments in order, or ``("", [])`` when it
    is no operator expression.
    """
    if normative.value(expression, RDF.type) != SYSML.OperatorExpression:
        return "", []
    operator = str(normative.value(expression, TOOLKIT_PROPERTY.operator))
    return operator, argument_values(normative, expression)


def referenced_element(normative: Graph, expression: Node) -> Node | None:
    """Return the element ``expression`` references by its name, or ``None`` when it is another
    form of expression or names no feature, such as a definition. sysml-toolkit gives an
    expression that names no feature as its own referent.
    """
    if normative.value(expression, RDF.type) != SYSML.FeatureReferenceExpression:
        return None
    referent = normative.value(expression, TOOLKIT_PROPERTY.referent)
    return None if referent == expression else referent


def number_value(normative: Graph, expression: Node) -> int | float | None:
    """Return the number the literal ``expression`` states, or ``None`` when it is no literal
    of a number or is a real the toolkit's JSON holds as a string, because an ``xsd:double``
    does not give back its digits, or an integer of more than :data:`INTEGER_DIGITS` digits.
    Any other integer the JSON holds as a string is read.
    """
    kind = normative.value(expression, RDF.type)
    if kind not in NUMBERS:
        return None
    stated = normative.value(expression, TOOLKIT_PROPERTY.value)
    number = stated.value if isinstance(stated, Literal) else None
    if isinstance(number, str) and kind == SYSML.LiteralInteger:
        return int(number) if len(number) <= INTEGER_DIGITS else None
    return number if isinstance(number, int | float) else None


def signed_number(normative: Graph, expression: Node) -> int | float | None:
    """Return the number ``expression`` states with at most one sign, or ``None`` when it has
    another form or :func:`number_value` does not read its literal.
    """
    operator, arguments = operation(normative, expression)
    if operator not in SIGNS or len(arguments) != 1:
        return number_value(normative, expression)
    number = number_value(normative, arguments[0])
    return -number if number is not None and operator == "-" else number


def unit_factors(normative: Graph, expression: Node) -> list[UnitFactor] | None:
    """Return the factors of the unit ``expression`` states, one for each reference to an element
    in it, or ``None`` when it is no product of integer powers of references.

    The forms read are a reference by a name, a product, a quotient, whose
    dividend can be the number 1, and a power whose exponent is an integer
    literal with at most one sign, each of these again of any of them. Factors
    of one element are not merged, and no element is replaced by the units it
    is defined from. A unit with an exponent of more than
    :data:`INTEGER_DIGITS` digits is not read.
    """
    factors = []
    pending = [(expression, 1)]
    while pending:
        part, exponent = pending.pop()
        reference = referenced_element(normative, part)
        if reference is not None:
            factors.append(UnitFactor(part, reference, exponent))
            continue
        operator, arguments = operation(normative, part)
        if len(arguments) != 2:
            return None
        left, right = arguments
        if operator in POWERS:
            power = signed_number(normative, right)
            if not isinstance(power, int) or abs(exponent * power) >= 10**INTEGER_DIGITS:
                return None
            pending.append((left, exponent * power))
        elif operator == "*":
            pending += [(left, exponent), (right, exponent)]
        elif operator == "/":
            pending.append((right, -exponent))
            if number_value(normative, left) != 1:
                pending.append((left, exponent))
        else:
            return None
    return factors


def quantity_value(normative: Graph, expression: Node) -> Quantity | None:
    """Return the quantity ``expression`` states, or ``None`` when it states none that is read.

    A quantity is read when its number is a literal with at most one sign,
    before the number or before the quantity (``(-5) [m]``, ``-5 [m]``), and
    its unit is a reference to a feature by its name or an expression
    :func:`unit_factors` reads. That a feature is a measurement reference is
    not checked.
    """
    operator, arguments = operation(normative, expression)
    sign = operator if operator in SIGNS and len(arguments) == 1 else ""
    if sign:
        operator, arguments = operation(normative, arguments[0])
    if operator != QUANTITY:
        return None
    stated_number, stated_unit = arguments
    read = number_value if sign else signed_number
    number = read(normative, stated_number)
    if number is None:
        return None
    unit = referenced_element(normative, stated_unit) or unit_factors(normative, stated_unit)
    return None if unit is None else Quantity(Literal(-number if sign == "-" else number), unit)


def value_items(normative: Graph, expression: Node) -> list[ValueItem] | None:
    """Return the items the value ``expression`` states, in order.

    The forms read are a string, a number with or without a sign, a boolean, a
    reference to a feature by its name, a quantity as :func:`quantity_value`
    reads it, ``null``, ``()``, and a list of these. A list inside a list is
    replaced by its items.

    Returns:
        The items, empty for ``null`` and ``()``, or ``None`` when
        ``expression`` or an expression in its list has another form, such as
        a quantity whose number is computed, another computation, a feature
        chain, a real an ``xsd:double`` does not hold with its digits, or an
        integer of more than :data:`INTEGER_DIGITS` digits.
    """
    kind = normative.value(expression, RDF.type)
    if kind == SYSML.NullExpression:
        return []
    number = signed_number(normative, expression)
    if number is not None:
        return [ValueItem(expression, Literal(number))]
    if kind in PLAIN_LITERALS:
        value = normative.value(expression, TOOLKIT_PROPERTY.value)
        return None if value is None else [ValueItem(expression, value)]
    operator, arguments = operation(normative, expression)
    if operator == ",":
        items: list[ValueItem] = []
        for argument in arguments:
            read = value_items(normative, argument)
            if read is None:
                return None
            items += read
        return items
    stated = referenced_element(normative, expression) or quantity_value(normative, expression)
    return None if stated is None else [ValueItem(expression, stated)]


def name_triples(normative: Graph, element: Node) -> Graph:
    """Return the triples that give ``element`` the names the normative graph holds of it."""
    stated = Graph()
    for name in normative.objects(element, TOOLKIT_PROPERTY.qualifiedName):
        stated.add((element, PROJECTION.qualifiedName, name))
    for name in normative.objects(element, TOOLKIT_PROPERTY.declaredShortName):
        stated.add((element, PROJECTION.shortName, name))
    return stated


def reference_triples(
    normative: Graph,
    expression: Node,
    unit: Node,
    library_names: Mapping[URIRef, ElementNames],
) -> Graph:
    """Return the triples of the content graph that state ``unit`` as the measurement reference
    of ``expression``, with the unit's names.
    """
    stated = name_triples(normative, unit)
    stated.add((expression, PROJECTION.measurementReference, unit))
    if isinstance(unit, URIRef) and unit in library_names:
        names = library_names[unit]
        stated.add((unit, PROJECTION.qualifiedName, Literal(names.qualified_name)))
        if names.short_name is not None:
            stated.add((unit, PROJECTION.shortName, Literal(names.short_name)))
    return stated


def quantity_triples(
    normative: Graph,
    expression: Node,
    quantity: Quantity,
    library_names: Mapping[URIRef, ElementNames],
) -> Graph:
    """Return the triples of the content graph that state ``quantity`` on ``expression``, with the
    names of its unit or of the element of each factor of it.
    """
    stated = Graph()
    stated.add((expression, PROJECTION.numericValue, quantity.number))
    if not isinstance(quantity.unit, list):
        return stated + reference_triples(normative, expression, quantity.unit, library_names)
    for factor in quantity.unit:
        stated.add((expression, PROJECTION.unitFactor, factor.expression))
        stated.add((factor.expression, PROJECTION.exponent, Literal(factor.exponent)))
        stated += reference_triples(normative, factor.expression, factor.reference, library_names)
    return stated


def value_triples(
    normative: Graph, feature: Node, library_names: Mapping[URIRef, ElementNames]
) -> Graph:
    """Return the triples of the content graph that state the value of ``feature``."""
    stated = Graph()
    expression = feature_value(normative, feature)
    if expression is None:
        return stated
    items = value_items(normative, expression)
    if items is None:
        stated.add((feature, PROJECTION.unreadValue, expression))
        return stated
    for position, item in enumerate(items, start=1):
        stated.add((feature, PROJECTION.valueItem, item.expression))
        stated.add((item.expression, PROJECTION.position, Literal(position)))
        if isinstance(item.value, Quantity):
            stated += quantity_triples(normative, item.expression, item.value, library_names)
        elif isinstance(item.value, Literal):
            stated.add((item.expression, PROJECTION.value, item.value))
        else:
            stated.add((item.expression, PROJECTION.valueElement, item.value))
            stated += name_triples(normative, item.value)
    return stated


def annotation_path(normative: Graph, feature: Node) -> list[Node]:
    """Return the owners of ``feature`` up to and including the innermost annotation it is in,
    or none when it is in no annotation.
    """
    path = []
    owner = normative.value(feature, TOOLKIT_PROPERTY.owner)
    while owner is not None:
        path.append(owner)
        if (owner, RDF.type, SYSML.MetadataUsage) in normative:
            return path
        owner = normative.value(owner, TOOLKIT_PROPERTY.owner)
    return []


def nesting_triples(normative: Graph, path: Sequence[Node]) -> Graph:
    """Return the triples of the content graph that link the annotation at the end of ``path``,
    an :func:`annotation_path`, to each feature before it.
    """
    stated = Graph()
    for nested, owner in itertools.pairwise(path):
        stated.add((owner, PROJECTION.nestedFeature, nested))
        for name in normative.objects(nested, TOOLKIT_PROPERTY.name):
            stated.add((nested, PROJECTION.featureName, name))
    return stated


def remove_valued_features(graph: Graph, features: Iterable[Node]) -> None:
    """Remove from ``graph`` that each of ``features`` has a value, and the names of the
    features and their owners of which it then states nothing else.
    """
    nodes = set(features)
    for feature in features:
        nodes |= set(graph.subjects(PROJECTION.valuedFeature, feature))
        graph.remove((None, PROJECTION.valuedFeature, feature))
        graph.remove((feature, PROJECTION.featureName, None))
        graph.remove((feature, PROJECTION.valueIsDefault, None))
    names = {PROJECTION.qualifiedName, PROJECTION.shortName}
    for node in nodes:
        if set(graph.predicates(node)) <= names:
            graph.remove((node, None, None))


def element_content(normative: Graph, library_names: Mapping[URIRef, ElementNames]) -> Graph:
    """Derive the content graph of one project's normative graph.

    It holds the documentation text of the model's elements, the values of
    their features, and their annotations by the project's own metadata
    (``docs/graph-contract.md``, Content graph).

    Args:
        normative: The normative graph ``weft.normative.derive`` returns.
        library_names: The names of the standard library's features the
            model references, by IRI, as ``weft.toolkit.export`` returns them
            for the same sources. The unit of a quantity that is neither in it
            nor in ``normative`` has no name in the content graph.

    Not safe to call from more than one thread at a time, because the parsed
    queries are shared within the process.
    """
    graph = constructed(normative, content_queries())
    paths = {
        feature: annotation_path(normative, feature)
        for feature in graph.objects(None, PROJECTION.valuedFeature)
    }
    annotations = set(graph.objects(None, PROJECTION.metadata))
    excluded = {feature for feature, path in paths.items() if path and path[-1] not in annotations}
    remove_valued_features(graph, excluded)
    for feature in paths.keys() - excluded:
        graph += nesting_triples(normative, paths[feature])
        graph += value_triples(normative, feature, library_names)
    return graph
