"""The content graph of a version holon: what it holds, and how a run reads it beside the
summary projection (decision 0010, Element content)."""

import os
import pickle
import subprocess
import sys
from contextlib import nullcontext
from pathlib import Path
from typing import Any

import pytest
from rdflib import OWL, RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef
from rdflib.compare import isomorphic

import weft
from weft import holons, projection, runner
from weft.configuration import Configuration, ConfiguredIntent, RecordedRef
from weft.holons import (
    Version,
    WorkingTreeConfiguration,
    build_holons,
    content_graph,
    content_template,
    report_graph,
    version_holon,
    version_template,
)
from weft.intent import IntentDefinition, read_intent, shape_graph
from weft.normative import derive
from weft.projection import element_content, vocabulary
from weft.referenced_graphs import ReadOnlyGraphError
from weft.vocabulary import MODEL, PROFILE_BASE, PROJECTION, TOOLKIT_PROPERTY

BASE = "https://example.org/pump/"
SYSML = Namespace("https://www.omg.org/spec/SysML/20250201/")
TASK = "verification-task"
SUMMARY_READER = "summary-reader"
CONTENT_READER = "content-reader"
EVERY_TRIPLE = "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }"
UNREAD = "unread"

FEATURES: dict[str, Any] = {
    "text : String = \"a 'b'\"": ["a 'b'"],
    "whole : Integer = 5": [5],
    "real : Real = 5.0": [5.0],
    "scientific : Real = 1e3": [1000.0],
    "negative : Integer = -5": [-5],
    "signed : Real = +2.5": [2.5],
    "parenthesized : Integer = (4)": [4],
    "truth : Boolean = true": [True],
    "untyped = 3": [3],
    "initial : Integer := 8": [8],
    "list : Integer [0..*] = (3, 1, -2, 1)": [3, 1, -2, 1],
    "nested : Integer [0..*] = ((3, 1), 2)": [3, 1, 2],
    "empty : Integer [0..*] = ()": [],
    "nothing : Integer [0..*] = null": [],
    "literal : Kind = Kind::high": ["P::Kind::high"],
    "elements [0..*] = (spare, 7)": ["P::spare", 7],
    "quantity : MassValue = 5 [kg]": [(5, "SI::kilogram", "kg")],
    "qualified : MassValue = 5 [SI::kg]": [(5, "SI::kilogram", "kg")],
    "longName = 5 [kilogram]": [(5, "SI::kilogram", "kg")],
    "fraction : MassValue = 5.25 [kg]": [(5.25, "SI::kilogram", "kg")],
    "fall : LengthValue = -5 [m]": [(-5, "SI::metre", "m")],
    "fallInside : LengthValue = (-5) [m]": [(-5, "SI::metre", "m")],
    "rise : LengthValue = +5.5 [m]": [(5.5, "SI::metre", "m")],
    "fallTwice : LengthValue = -((-5) [m])": UNREAD,
    "fallAgain : LengthValue = -(-(5 [m]))": UNREAD,
    "prefixed : LengthValue = 5 [mm]": [(5, "SI::millimetre", "mm")],
    "newtons : ForceValue = 5 [N]": [(5, "SI::newton", "N")],
    "namedQuotient : SpeedValue = 5 ['m/s']": [(5, "SI::'metre per second'", "m/s")],
    "aliased = 5 ['m/s\u00b2']": [
        (5, "SI::'metre second to the power minus 2'", "m\u22c5s\u207b\u00b2")
    ],
    "pound : MassValue = 5 [lb]": [(5, "USCustomaryUnits::'pound (avoirdupois)'", "lb")],
    "smoots : LengthValue = 364 [smoot]": [(364, "P::'smoot unit'", "smoot")],
    "warm = 20 ['\u00b0C_abs']": [
        (20, "SI::'degree celsius (absolute temperature scale)'", "\u00b0C_abs")
    ],
    "warmer = 20 ['\u00b0C']": [(20, "SI::'degree celsius (temperature difference)'", "\u00b0C")],
    "loud = 20 [dBm]": [(20, "P::'decibel milliwatt'", "dBm")],
    "ratio = 5 [one]": [(5, "MeasurementReferences::one", None)],
    "speedByUnit : SpeedValue = 5 [speedUnit]": [(5, "P::speedUnit", None)],
    "byNoUnit = 5 [ordinary]": [(5, "P::ordinary", None)],
    "byClock = 5 [Time::universalClock]": [(5, "Time::universalClock", None)],
    "byDefinition = 5 [Pump]": UNREAD,
    "byLibraryDefinition = 5 [MassUnit]": UNREAD,
    "byPackage = 5 [SI]": UNREAD,
    "fallByDefinition = -5 [Pump]": UNREAD,
    "someByDefinition [*] = (1 [kg], 2 [Pump])": UNREAD,
    "unitFirst = kg [5]": UNREAD,
    "definition = Pump": UNREAD,
    "calculation = double": UNREAD,
    "someDefinitions [*] = (spare, Pump)": UNREAD,
    "masses : MassValue [*] = (3 [kg], 1 [g], (2 [kg], 1 [g]))": [
        (3, "SI::kilogram", "kg"),
        (1, "SI::gram", "g"),
        (2, "SI::kilogram", "kg"),
        (1, "SI::gram", "g"),
    ],
    "mixed [*] = (1 [kg], 2, spare)": [(1, "SI::kilogram", "kg"), 2, "P::spare"],
    "longMass = 123456789012345678901234567890 [kg]": [
        (123456789012345678901234567890, "SI::kilogram", "kg")
    ],
    f"longestMass = -{'7' * 4300} [kg]": [(-int("7" * 4300), "SI::kilogram", "kg")],
    f"longerMass = {'7' * 4301} [kg]": UNREAD,
    "digitsOfMass : MassValue = 3.1415926535897932 [kg]": UNREAD,
    "quotient : SpeedValue = 5 [m/s]": [(5, {"SI::metre": 1, "SI::second": -1})],
    "forceByUnits : ForceValue = -5.5 [kg*m/s^2]": [
        (-5.5, {"SI::kilogram": 1, "SI::metre": 1, "SI::second": -2})
    ],
    "forceGrouped : ForceValue = 5 [kg*(m/s^2)]": [
        (5, {"SI::kilogram": 1, "SI::metre": 1, "SI::second": -2})
    ],
    "area : AreaValue = 5 [m^2]": [(5, {"SI::metre": 2})],
    "areaStarred : AreaValue = 5 [m**2]": [(5, {"SI::metre": 2})],
    "inverse = 5 [s^-1]": [(5, {"SI::second": -1})],
    "reciprocal = 5 [1/s]": [(5, {"SI::second": -1})],
    "twiceDivided = 5 [1/s/m]": [(5, {"SI::second": -1, "SI::metre": -1})],
    "inDivisor = 5 [m/(1/s)]": [(5, {"SI::metre": 1, "SI::second": 1})],
    "heat = 5 [J/(kg*K)]": [(5, {"SI::joule": 1, "SI::kilogram": -1, "SI::kelvin": -1})],
    "heatUngrouped = 5 [J/kg*K]": [(5, {"SI::joule": 1, "SI::kilogram": -1, "SI::kelvin": 1})],
    "scaledPrefix = 5 [kilo*N]": [(5, {"SIPrefixes::kilo": 1, "SI::newton": 1})],
    "powerOfQuotient = 5 [(m/s)^2]": [(5, {"SI::metre": 2, "SI::second": -2})],
    "powerOfPower = 5 [(m^2)^-3]": [(5, {"SI::metre": -6})],
    "firstPower = 5 [m^1]": [(5, {"SI::metre": 1})],
    "noPower = 5 [m^0]": [(5, {"SI::metre": 0})],
    "ownUnits = 5 [smoot/ordinary]": [(5, {"P::'smoot unit'": 1, "P::ordinary": -1})],
    "speeds [*] = (1 [m/s], 2 [kg], 3)": [
        (1, {"SI::metre": 1, "SI::second": -1}),
        (2, "SI::kilogram", "kg"),
        3,
    ],
    "tower = 5 [m^2^2]": UNREAD,
    "fractionalPower = 5 [m^(1/2)]": UNREAD,
    "realPower = 5 [m^0.5]": UNREAD,
    "namedPower = 5 [m^ordinary]": UNREAD,
    "realDividend = 5 [1.0/s]": [(5, {"SI::second": -1})],
    f"longestPower = 5 [m^-{'9' * 4300}]": [(5, {"SI::metre": -(10**4300 - 1)})],
    f"longerPower = 5 [m^1{'0' * 4300}]": UNREAD,
    f"longestProduct = 5 [(m^1{'0' * 2150})^{'9' * 2150}]": [
        (5, {"SI::metre": 10**4300 - 10**2150})
    ],
    f"longerProduct = 5 [(m^1{'0' * 2150})^1{'0' * 2150}]": UNREAD,
    "wholeRealPower = 5 [m^2.0]": UNREAD,
    "numberInUnit = 5 [2*m]": UNREAD,
    "dividendOfTwo = 5 [2/s]": UNREAD,
    "divisorOfOne = 5 [m/1]": UNREAD,
    "oneAsFactor = 5 [1*m]": UNREAD,
    "oneInDividend = 5 [kg*1/s]": UNREAD,
    "signedDividend = 5 [+1/s]": UNREAD,
    "definitionInUnit = 5 [Pump*s]": UNREAD,
    "definitionInDivisor = 5 [m/Pump]": UNREAD,
    "sumOfUnits = 5 [m+s]": UNREAD,
    "differenceOfUnits = 5 [m-s]": UNREAD,
    "signedUnit = 5 [-m]": UNREAD,
    "chainedUnit = 5 [m*spare.mass]": UNREAD,
    "numberAsUnit = 5 [3]": UNREAD,
    "digitsBySpeed = 3.1415926535897932 [m/s]": UNREAD,
    "partialSpeeds [*] = (1 [m/s], 2 [2*m])": UNREAD,
    "vector = (1, 2, 3) [bodyFrame]": UNREAD,
    "numbers = (1, 2, 3) [kg]": UNREAD,
    "computedNumber : MassValue = (2 * 5) [kg]": UNREAD,
    "referencedNumber = ordinary [kg]": UNREAD,
    "scaled : MassValue = 2 * 5 [kg]": UNREAD,
    "added : MassValue = 5 [kg] + 200 [g]": UNREAD,
    "partialMasses : MassValue [*] = (1 [kg], 2 * 3 [kg])": UNREAD,
    "span = 1 [m] .. 2 [m]": UNREAD,
    "constructed = new MassValue(5, kg)": UNREAD,
    "chosen = if true ? 5 [kg] else 6 [kg]": UNREAD,
    "unit = kg": ["SI::kilogram"],
    "otherUnit = mol": [None],
    "sum : Integer = 1 + 2": UNREAD,
    "partial : Integer [0..*] = (1, 2 + 3)": UNREAD,
    "result : Integer = double(2)": UNREAD,
    "chain = spare.mass": UNREAD,
    "body = {1 + 2}": UNREAD,
    "unbounded : Natural = *": UNREAD,
    "twice : Integer = -(-5)": UNREAD,
    "long : Integer = 123456789012345678901234567890": [123456789012345678901234567890],
    f"longest : Integer = {'7' * 4300}": [int("7" * 4300)],
    f"longer : Integer = {'7' * 4301}": UNREAD,
    f"below : Integer = -{'7' * 4301}": UNREAD,
    "least : Integer = -9223372036854775808": [-9223372036854775808],
    "tenth : Real = 0.1": [0.1],
    "digits : Real = 3.1415926535897932": UNREAD,
    "minus : Real = -3.1415926535897932": UNREAD,
    "vast : Real = 1e400": UNREAD,
}
"""The items of each feature's value, or :data:`UNREAD`. An element is given by its qualified
name, ``None`` when the graph holds none, and a quantity by its number and the qualified and the
short name of its unit, or the exponent of each factor of its unit by the factor's name."""


def named(declaration):
    """The name a declaration of :data:`FEATURES` gives its feature."""
    return declaration.split()[0]


TEXT = f"""package P {{
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import USCustomaryUnits::*;
    private import MeasurementReferences::*;
    attribute <smoot> 'smoot unit' : LengthUnit {{
        :>> unitConversion : ConversionByConvention {{
            :>> referenceUnit = m; :>> conversionFactor = 1.702;
        }}
    }}
    attribute <dBm> 'decibel milliwatt' : LogarithmicScale;
    attribute bodyFrame : CartesianSpatial3dCoordinateFrame {{ :>> mRefs = (mm, mm, mm); }}
    attribute speedUnit : SpeedUnit = m/s;
    attribute ordinary = 3;
    attribute squareByProduct : AreaValue = 5 [m*m];
    doc /* The package. */
    metadata def Risk {{
        doc /* A risk. */
        attribute level : Integer;
        attribute note : String;
        attribute rated : Boolean default = false;
    }}
    metadata def Hazard :> Risk;
    metadata def Plan {{
        attribute owner : String;
        attribute limit : MassValue;
        attribute stage {{ attribute days : Integer; attribute review {{ attribute days; }} }}
        attribute unused {{ attribute days; }}
    }}
    enum def Kind {{ enum low; enum high; }}
    calc def double {{ in x : Integer; return : Integer = x; }}
    part def Pump {{
        doc /* A pump. */
        doc Purpose /* What it is for. */
        attribute mass;
        attribute speed default = 7;
        attribute power : PowerValue default = 90 [W];
        attribute unvalued : Integer;
        attribute <'SN'> = 4;
    }}
    part spare : Pump {{ attribute :>> mass = 6.5; }}
    part values {{
{chr(10).join(f"        attribute {declaration};" for declaration in FEATURES)}
    }}
    attribute within = annotated::named::explanation::referenced;
    #Risk part annotated {{
        @Hazard {{ level = 3; note = "hot"; }}
        @Plan {{ owner = "ops"; limit = 9 [kg];
            stage {{ days = 3; review {{ days = 1 + 1; }} }} unused; }}
        @ModelingMetadata::Rationale {{
            text = "of the library";
            explanation {{ attribute hidden = 5; }}
        }}
        metadata named : ModelingMetadata::Rationale {{
            text = "named";
            explanation {{ attribute referenced = 6; }}
        }}
        metadata described : ModelingMetadata::Rationale {{
            doc /* Why. */
            text = "described";
        }}
    }}
    part : Pump {{ doc /* Unnamed. */ }}
    requirement <'R-1'> delivery {{ doc /* It delivers. */ }}
    requirement limited {{ subject pump : Pump; }}
    satisfy limited by spare;
    comment about spare /* No documentation. */
}}
"""


@pytest.fixture(scope="module")
def small(library):
    """The normative graph and the content graph of :data:`TEXT`, and the names the content
    graph takes from the standard library."""
    from weft.toolkit import export_texts

    configuration = Configuration(base=BASE)
    exported = export_texts([("p.sysml", TEXT)], library, (), configuration)
    normative = derive(exported.elements, configuration)
    content = element_content(normative, exported.library_names)
    return normative, content, exported.library_names


def element(content, name):
    """The one element the content graph names ``name``."""
    (found,) = content.subjects(PROJECTION.qualifiedName, Literal(name))
    return found


def text(content, node, term):
    """The literal ``content`` holds of ``node`` for ``term`` as a string, or ``None``."""
    found = content.value(node, term)
    return None if found is None else str(found)


def factored(content, item):
    """The number and the exponents by name of a quantity whose unit has factors, in a list."""
    factors = list(content.objects(item, PROJECTION.unitFactor))
    if not factors:
        return []
    exponents = {}
    for factor in factors:
        (unit,) = content.objects(factor, PROJECTION.measurementReference)
        (exponent,) = content.objects(factor, PROJECTION.exponent)
        exponents[text(content, unit, PROJECTION.qualifiedName)] = exponent.value
    assert len(exponents) == len(factors)
    return [(content.value(item, PROJECTION.numericValue).value, exponents)]


def value(content, feature):
    """The items of the value of ``feature`` as :data:`FEATURES` states them."""
    if (feature, PROJECTION.unreadValue, None) in content:
        assert (feature, PROJECTION.valueItem, None) not in content
        return UNREAD
    items = {}
    for item in content.objects(feature, PROJECTION.valueItem):
        (position,) = content.objects(item, PROJECTION.position)
        literals = [found.value for found in content.objects(item, PROJECTION.value)]
        referenced = [
            text(content, found, PROJECTION.qualifiedName)
            for found in content.objects(item, PROJECTION.valueElement)
        ]
        measured = [
            (
                number.value,
                text(content, unit, PROJECTION.qualifiedName),
                text(content, unit, PROJECTION.shortName),
            )
            for number in content.objects(item, PROJECTION.numericValue)
            for unit in content.objects(item, PROJECTION.measurementReference)
        ]
        (items[position.value],) = literals + referenced + measured + factored(content, item)
    assert sorted(items) == list(range(1, len(items) + 1))
    return [items[position] for position in sorted(items)]


@pytest.mark.parametrize("declaration", FEATURES, ids=named)
def test_a_value_is_held_item_by_item_or_marked_unread(small, declaration):
    _, content, _ = small
    feature = element(content, f"P::values::{named(declaration)}")
    assert (element(content, "P::values"), PROJECTION.valuedFeature, feature) in content
    found, expected = value(content, feature), FEATURES[declaration]
    assert found == expected
    assert [type(item) for item in found] == [type(item) for item in expected]
    numbers = [item[0] for item in found if isinstance(item, tuple)]
    assert [type(number) for number in numbers] == [
        type(item[0]) for item in expected if isinstance(item, tuple)
    ]


def test_the_factors_of_a_unit_are_the_references_of_its_expression_and_are_not_merged(small):
    normative, content, _ = small
    (item,) = content.objects(element(content, "P::squareByProduct"), PROJECTION.valueItem)
    metre = URIRef("urn:uuid:146016c8-c0f8-5b9b-882d-33c75906e6ee")
    factors = set(content.objects(item, PROJECTION.unitFactor))
    assert len(factors) == 2
    for factor in factors:
        assert (factor, RDF.type, SYSML.FeatureReferenceExpression) in normative
        assert set(content.predicate_objects(factor)) == {
            (PROJECTION.measurementReference, metre),
            (PROJECTION.exponent, Literal(1)),
        }
    assert set(content.predicate_objects(item)) == {
        (PROJECTION.position, Literal(1)),
        (PROJECTION.numericValue, Literal(5)),
        *((PROJECTION.unitFactor, factor) for factor in factors),
    }


def test_the_factors_of_the_longest_unit_the_toolkit_parses_are_read(monkeypatch):
    operators = 1024
    parts = {f"{n}": ("*", [f"{n - 1}", "unit"]) for n in range(1, operators + 1)}
    monkeypatch.setattr(projection, "operation", lambda _, part: parts.get(str(part), ("", [])))
    monkeypatch.setattr(
        projection, "referenced_element", lambda _, part: None if str(part) in parts else part
    )
    factors = projection.unit_factors(Graph(), Literal(str(operators)))
    assert factors is not None and len(factors) == operators + 1


def test_a_unit_is_referenced_by_its_omg_identifier_and_named_and_nothing_else_is_held_of_it(small):
    _, content, _ = small
    (item,) = content.objects(element(content, "P::values::quantity"), PROJECTION.valueItem)
    kilogram = URIRef("urn:uuid:bb1d79c2-1306-5b35-a807-93e46fc3431c")
    assert set(content.predicate_objects(item)) == {
        (PROJECTION.position, Literal(1)),
        (PROJECTION.numericValue, Literal(5)),
        (PROJECTION.measurementReference, kilogram),
    }
    assert set(content.predicate_objects(kilogram)) == {
        (PROJECTION.qualifiedName, Literal("SI::kilogram")),
        (PROJECTION.shortName, Literal("kg")),
    }


def test_the_library_names_give_the_content_graph_the_names_of_units_and_nothing_else(small):
    normative, content, names = small
    without = element_content(normative, {})
    units = set(content.objects(None, PROJECTION.measurementReference))
    assert set(without) < set(content)
    for subject, predicate, _ in set(content) - set(without):
        assert subject in units & set(names)
        assert predicate in {PROJECTION.qualifiedName, PROJECTION.shortName}


def test_a_feature_without_a_value_states_none_and_a_default_is_marked(small):
    _, content, _ = small
    pump = element(content, "P::Pump")
    features = {
        str(content.value(feature, PROJECTION.featureName, default="")): (
            value(content, feature),
            content.value(feature, PROJECTION.valueIsDefault).value,
        )
        for feature in content.objects(pump, PROJECTION.valuedFeature)
    }
    assert features == {
        "speed": ([7], True),
        "power": ([(90, "SI::watt", "W")], True),
        "": ([4], False),
    }
    redefining = element(content, "P::spare::mass")
    assert content.value(redefining, PROJECTION.featureName) == Literal("mass")


def test_documentation_is_held_of_an_element_of_any_kind_named_or_not(small):
    _, content, _ = small
    texts: dict[str, set[str]] = {}
    for subject, text in content.subject_objects(PROJECTION.documentation):
        name = str(content.value(subject, PROJECTION.qualifiedName, default=""))
        texts.setdefault(name, set()).add(str(text).strip())
    assert texts == {
        "P": {"The package."},
        "P::Risk": {"A risk."},
        "P::Pump": {"A pump.", "What it is for."},
        "": {"Unnamed."},
        "P::delivery": {"It delivers."},
        "P::annotated::described": {"Why."},
    }
    requirement = URIRef(f"{BASE}requirement/R-1")
    assert set(content.objects(requirement, PROJECTION.shortName)) == {Literal("R-1")}


def test_an_annotation_by_the_projects_metadata_states_its_definition_and_its_values(small):
    _, content, _ = small
    found = {}
    for metadata in content.objects(element(content, "P::annotated"), PROJECTION.metadata):
        definition = content.value(metadata, PROJECTION.metadataDefinition)
        found[str(content.value(definition, PROJECTION.qualifiedName))] = {
            str(content.value(feature, PROJECTION.featureName)): value(content, feature)
            for feature in content.objects(metadata, PROJECTION.valuedFeature)
        }
    assert found == {
        "P::Hazard": {"level": [3], "note": ["hot"]},
        "P::Risk": {},
        "P::Plan": {"owner": ["ops"], "limit": [(9, "SI::kilogram", "kg")]},
    }


def test_a_value_nested_in_an_annotation_is_reached_from_it_feature_by_feature(small):
    _, content, _ = small

    def held(node):
        """The values on ``node`` and, by name, on the features nested in it."""
        return {
            str(content.value(feature, PROJECTION.featureName)): value(content, feature)
            for feature in content.objects(node, PROJECTION.valuedFeature)
        }, {
            str(content.value(nested, PROJECTION.featureName)): held(nested)
            for nested in content.objects(node, PROJECTION.nestedFeature)
        }

    (plan,) = (
        metadata
        for metadata in content.objects(element(content, "P::annotated"), PROJECTION.metadata)
        if content.value(metadata, PROJECTION.metadataDefinition) == element(content, "P::Plan")
    )
    review: Any = {"review": ({"days": UNREAD}, {})}
    owned = {"owner": ["ops"], "limit": [(9, "SI::kilogram", "kg")]}
    assert held(plan) == (owned, {"stage": ({"days": [3]}, review)})


def test_no_value_of_a_standard_library_annotation_is_held_at_any_depth(small):
    normative, content, _ = small
    stated = set(normative.objects(None, TOOLKIT_PROPERTY.value))
    assert {Literal("of the library"), Literal(5)} <= stated
    assert Literal("of the library") not in set(content.objects(None, PROJECTION.value))
    assert Literal("hidden") not in set(content.objects(None, PROJECTION.featureName))


def test_a_library_annotation_is_named_only_with_another_fact_or_as_a_value(small):
    _, content, _ = small
    names = {str(name) for name in content.objects(None, PROJECTION.qualifiedName)}
    inside = {name for name in names if name.startswith("P::annotated::")}
    assert inside == {
        "P::annotated::described",
        "P::annotated::named::explanation::referenced",
    }
    described = element(content, "P::annotated::described")
    assert {predicate for predicate, _ in content.predicate_objects(described)} == {
        PROJECTION.qualifiedName,
        PROJECTION.documentation,
    }


def test_an_element_a_value_references_is_named_wherever_it_is(small):
    _, content, _ = small
    (item,) = content.objects(element(content, "P::within"), PROJECTION.valueItem)
    referenced = content.value(item, PROJECTION.valueElement)
    assert set(content.predicate_objects(referenced)) == {
        (PROJECTION.qualifiedName, Literal("P::annotated::named::explanation::referenced"))
    }


def test_the_content_graph_is_the_same_under_every_hash_seed(small, tmp_path):
    normative, content, names = small
    path, named = tmp_path / "normative.nt", tmp_path / "names.pickle"
    normative.serialize(path, format="nt", encoding="utf-8")
    named.write_bytes(pickle.dumps(names))
    code = (
        "import pathlib, pickle, sys; from rdflib import Graph; "
        "from weft.projection import element_content; "
        "normative = Graph().parse(sys.argv[1], format='nt'); "
        "names = pickle.loads(pathlib.Path(sys.argv[2]).read_bytes()); "
        "content = element_content(normative, names); "
        "content.serialize(sys.argv[3], format='nt', encoding='utf-8')"
    )
    source = str(Path(weft.__file__).parent.parent)
    for seed in range(6):
        written = tmp_path / f"{seed}.nt"
        subprocess.run(
            [sys.executable, "-c", code, str(path), str(named), str(written)],
            check=True,
            env={
                **os.environ,
                "PYTHONHASHSEED": str(seed),
                "PYTHONPATH": os.pathsep.join(filter(None, [source, os.environ.get("PYTHONPATH")])),
            },
        )
        assert set(Graph().parse(written, format="nt")) == set(content), seed


def test_a_feature_of_a_profile_element_is_not_held():
    normative = Graph()
    for name, base in (("own", BASE), ("profiles", PROFILE_BASE)):
        feature, membership = URIRef(f"{BASE}{name}"), URIRef(f"{BASE}{name}-value")
        normative.add((membership, RDF.type, SYSML.FeatureValue))
        normative.add((membership, TOOLKIT_PROPERTY.featureWithValue, feature))
        normative.add((membership, TOOLKIT_PROPERTY.isDefault, Literal(False)))
        normative.add((feature, TOOLKIT_PROPERTY.owner, URIRef(f"{base}owner")))
    valued = set(element_content(normative, {}).objects(None, PROJECTION.valuedFeature))
    assert valued == {URIRef(f"{BASE}own")}


def test_the_content_graph_leaves_out_arguments_satisfied_subjects_and_empty_values(small):
    normative, content, _ = small
    valued = set(content.subjects(PROJECTION.valueIsDefault, None))
    assert valued == set(content.objects(None, PROJECTION.valuedFeature))
    assert not valued & set(normative.subjects(RDF.type, SYSML.Feature))
    owners = set(content.subjects(PROJECTION.valuedFeature, None))
    satisfied = set(normative.subjects(RDF.type, SYSML.SatisfyRequirementUsage))
    assert satisfied and not owners & satisfied


def test_the_corpus_content_holds_nothing_of_the_profile_and_of_the_standard_library_only_units(
    corpus_graph, corpus_export, corpus_configuration
):
    content = element_content(corpus_graph, corpus_export.library_names)
    base = corpus_configuration.project_base()
    units = set(content.objects(None, PROJECTION.measurementReference))
    of_library = {node for node in content.subjects() if not str(node).startswith(base)}
    assert of_library and of_library <= units
    definitions = {
        str(content.value(definition, PROJECTION.qualifiedName))
        for definition in content.objects(None, PROJECTION.metadataDefinition)
    }
    assert definitions == {"PlantRequirements::Maintenance", "PlantRequirements::Prerequisite"}
    of_profile = {
        definition
        for definition in corpus_graph.objects(None, TOOLKIT_PROPERTY.metadataDefinition)
        if definition.startswith(PROFILE_BASE)
    }
    assert of_profile and not of_profile & set(content.all_nodes())


def test_every_term_of_the_content_graph_has_the_range_the_vocabulary_declares(
    small, corpus_graph, corpus_export
):
    terms = vocabulary()
    for content in (small[1], element_content(corpus_graph, corpus_export.library_names)):
        for _, predicate, node in content:
            kind = terms.value(predicate, RDF.type)
            assert isinstance(node, URIRef if kind == OWL.ObjectProperty else Literal), predicate
            declared = terms.value(predicate, RDFS.range)
            if declared is not None and isinstance(node, Literal):
                assert (node.datatype or XSD.string) == declared, (predicate, node)


def reader(name, content):
    """An intent that hands over every triple of the summary projection and, with ``content``,
    of the content projection."""
    task = read_intent(TASK)
    return IntentDefinition(
        name,
        name,
        Graph(),
        task.focus,
        {},
        EVERY_TRIPLE,
        {},
        {},
        shape_graph(name),
        projection_queries={"content": EVERY_TRIPLE} if content else {},
    )


@pytest.fixture(scope="module")
def corpus_versions(corpus_graph, corpus_export, corpus_projection, corpus_configuration):
    """Two recorded refs at one commit, which share the corpus's graphs."""
    settled = Configuration(
        corpus_configuration.project_base(),
        repository="https://example.org/pump.git",
        refs=(RecordedRef("branch", "main", None, True), RecordedRef("tag", "v1", "a" * 40, False)),
    )
    return settled, [
        Version(
            ref,
            "a" * 40,
            corpus_graph,
            corpus_projection,
            settled,
            None,
            working_tree=WorkingTreeConfiguration("f" * 40, "e" * 40, True),
            library_names=corpus_export.library_names,
        )
        for ref in settled.refs
    ]


def offering(corpus_versions, *names, closed=()):
    """The holons of the two refs with the intents ``names`` offered, and their configuration."""
    settled, versions = corpus_versions
    definitions = {
        TASK: read_intent(TASK),
        SUMMARY_READER: reader(SUMMARY_READER, False),
        CONTENT_READER: reader(CONTENT_READER, True),
    }
    configuration = Configuration(
        settled.base,
        repository=settled.repository,
        refs=settled.refs,
        intents=tuple(
            ConfiguredIntent(name, (), closed if name == CONTENT_READER else ()) for name in names
        ),
    )
    return build_holons(configuration, versions, [], definitions=definitions), configuration


@pytest.fixture(scope="module")
def reading(corpus_versions):
    return offering(corpus_versions, TASK, SUMMARY_READER, CONTENT_READER)


def filled(monkeypatch, dataset, configuration, name):
    """What the working holon of a run of ``name`` holds when its membrane is validated."""
    held = []
    validate = dataset.validate_membrane

    def record(holon):
        graph = Graph()
        for triple in dataset.backend.get_graph(f"{holon}/interior"):
            graph.add(triple)
        held.append(graph)
        return validate(holon)

    monkeypatch.setattr(dataset, "validate_membrane", record)
    definition = reader(name, name == CONTENT_READER)
    focus = f"{configuration.project_base()}requirement/SYS-001"
    runner.run_intent(dataset, configuration, definition, "main", focus, "agent-1")
    return held[0]


def summary_of(version):
    return version.projection.graph + version.projection.report


def content_of(version):
    return element_content(version.normative, version.library_names)


def test_a_template_that_reads_the_summary_reads_no_triple_of_the_content(
    reading, corpus_versions, monkeypatch
):
    dataset, configuration = reading
    _, (main, _) = corpus_versions
    content = content_of(main)
    assert set(content) - set(summary_of(main))
    held = filled(monkeypatch, dataset, configuration, SUMMARY_READER)
    assert set(held) == set(summary_of(main))


def test_an_intent_that_names_the_content_projection_reads_both_projections(
    reading, corpus_versions, monkeypatch
):
    dataset, configuration = reading
    _, (main, _) = corpus_versions
    held = filled(monkeypatch, dataset, configuration, CONTENT_READER)
    assert set(held) == set(summary_of(main)) | set(content_of(main))


def test_the_content_template_reads_only_the_content(reading, corpus_versions):
    dataset, configuration = reading
    _, (main, _) = corpus_versions
    base = configuration.project_base()
    version = version_holon(base, main.ref)
    template = content_template(version_template(base, CONTENT_READER, main))
    dataset.add_holon(f"{BASE}reader", "reader")
    try:
        with runner.reading_only(dataset, version, {content_graph(version)}):
            read, _ = dataset.traverse_template(
                template, f"{BASE}reader", validate=False, agent_iri=f"{BASE}agent"
            )
    finally:
        dataset.remove_holon(f"{BASE}reader")
    assert set(read) == set(content_of(main))


def test_a_run_gives_each_template_the_graphs_of_its_projection_alone(corpus_versions, monkeypatch):
    dataset, configuration = offering(corpus_versions, CONTENT_READER)
    _, (main, _) = corpus_versions
    base = configuration.project_base()
    version = version_holon(base, main.ref)
    traverse = dataset.traverse_template
    seen = {}

    def record(template, *arguments, **options):
        seen[template] = set(dataset.get_holon(version).projection_graphs)
        return traverse(template, *arguments, **options)

    monkeypatch.setattr(dataset, "traverse_template", record)
    focus = f"{base}requirement/SYS-001"
    runner.run_intent(
        dataset, configuration, reader(CONTENT_READER, True), "main", focus, "agent-1"
    )
    template = version_template(base, CONTENT_READER, main)
    assert seen == {
        template: {f"{version}/projection", report_graph(version)},
        content_template(template): {content_graph(version)},
    }


@pytest.mark.parametrize("fails", [False, True])
def test_the_projections_hidden_from_a_template_are_registered_again(
    reading, corpus_versions, fails
):
    dataset, configuration = reading
    _, (main, _) = corpus_versions
    version = version_holon(configuration.project_base(), main.ref)
    before = set(dataset.backend.get_graph(dataset.registry_iri))
    registered = {f"{version}/projection", report_graph(version), content_graph(version)}
    assert set(dataset.get_holon(version).projection_graphs) == registered
    with pytest.raises(ValueError, match="stops") if fails else nullcontext():
        with runner.reading_only(dataset, version, {report_graph(version)}):
            assert dataset.get_holon(version).projection_graphs == [report_graph(version)]
            if fails:
                raise ValueError("the block stops")
    assert set(dataset.backend.get_graph(dataset.registry_iri)) == before


def outcome(dataset, configuration, focus):
    ran = runner.run_intent(dataset, configuration, read_intent(TASK), "v1", focus, "agent-1")
    return ran.content, ran.findings, ran.denial


def test_a_shipped_intent_runs_the_same_beside_an_intent_that_reads_content(
    reading, corpus_versions
):
    alone, configuration = offering(corpus_versions, TASK)
    base = configuration.project_base()
    for requirement in ("SYS-001", "SYS-005"):
        focus = f"{base}requirement/{requirement}"
        content, *rest = outcome(alone, configuration, focus)
        beside, *others = outcome(reading[0], reading[1], focus)
        assert rest == others
        assert (content is None) == (beside is None)
        if content is not None:
            assert isomorphic(content, beside)


def test_the_content_graph_is_held_only_when_an_offered_intent_reads_it(corpus_versions):
    settled, versions = corpus_versions
    for names, held in (((TASK, SUMMARY_READER), False), ((TASK, CONTENT_READER), True)):
        dataset, _ = offering(corpus_versions, *names)
        for version in versions:
            holon = version_holon(settled.project_base(), version.ref)
            graph = content_graph(holon)
            assert (graph in dataset.get_holon(holon).projection_graphs) is held
            assert dataset.backend.graph_exists(graph) is held
            uses = {
                (URIRef(f"{holon}/projection"), MODEL.summary),
                (URIRef(report_graph(holon)), MODEL.summary),
                (URIRef(graph), MODEL.content),
            }
            context = dataset.backend.get_graph(f"{holon}/context")
            assert set(context.subject_objects(MODEL.projectionUse)) == (uses if held else set())


def test_the_content_graph_is_read_only_and_refs_at_one_commit_share_it(
    corpus_versions, monkeypatch
):
    derived = []

    def counted(normative, library_names):
        derived.append(normative)
        return element_content(normative, library_names)

    monkeypatch.setattr(holons, "element_content", counted)
    dataset, configuration = offering(corpus_versions, CONTENT_READER)
    assert len(derived) == 1
    _, versions = corpus_versions
    graphs = {
        content_graph(version_holon(configuration.project_base(), version.ref))
        for version in versions
    }
    assert graphs <= dataset.backend.read_only_graphs()
    for graph in graphs:
        with pytest.raises(ReadOnlyGraphError):
            dataset.backend.put_graph(graph, Graph())


def test_the_content_graph_changes_no_result_of_a_version_holons_shapes(reading, corpus_versions):
    without, configuration = offering(corpus_versions, TASK)
    _, (main, _) = corpus_versions
    holon = version_holon(configuration.project_base(), main.ref)
    results = []
    for dataset in (without, reading[0]):
        report = dataset.validate_membrane(holon)
        results.append((report.health, sorted(report.violations), sorted(report.warnings)))
    assert results[0] == results[1]


@pytest.mark.parametrize("closed", [(), ("content",)])
def test_closing_the_content_projection_suspends_its_template_and_no_other(corpus_versions, closed):
    dataset, configuration = offering(
        corpus_versions, SUMMARY_READER, CONTENT_READER, closed=closed
    )
    _, (main, _) = corpus_versions
    base = configuration.project_base()
    focus = f"{base}requirement/SYS-001"
    summary = runner.run_intent(
        dataset, configuration, reader(SUMMARY_READER, False), "main", focus, "agent-1"
    )
    assert summary.denial is None
    ran = runner.run_intent(
        dataset, configuration, reader(CONTENT_READER, True), "main", focus, "agent-1"
    )
    template = content_template(version_template(base, CONTENT_READER, main))
    denial = runner.Denial(template, version_holon(base, main.ref), "content")
    assert ran.denial == (denial if closed else None)
