"""Issue #22 step 6: derive SHACL shapes and the component individuals from
the F Prime model's full-json export.

Shapes. One sh:NodeShape per definition, sh:targetClass its class IRI, with a
property shape for every feature the definition owns or inherits through a
specialization declared in the model. Class and property IRIs follow spike 1
(spike/shapes/shacl_export.py and spike/export/owl_export.py): class/<name>
and property/<Owner>_<feature>, where <Owner> is the definition that
declares the feature. Cardinality comes from shacl_export.multiplicity. The
value constraint depends on the feature's type:

  ScalarValues type    sh:datatype (String, Integer, Natural, Real, Boolean)
  enumeration          sh:in, the enumeration's values as
                       individual/<Enum>/<value>
  other definition     sh:class

A feature of a part definition whose type specializes
FprimeDictionary::DictionaryEntry is a dictionary entry the component
declares. Entries point at their component (DictionaryEntry::component)
rather than the reverse, so such a feature derives a qualified shape on the
inverse path: exactly one entry of the feature's type whose entryName is the
feature's name. A part definition that declares at least one entry also gets
a shape that every entry pointing at it has a declared entryName.

Unlike shacl_export.py, the derivation does not fold a stereotype's metadata
features (Component's bearer) into the annotated class's shape, because the
instance data validated here carries no stereotype values. Every shape is at
sh:Violation.

Individuals. Every part usage with a declared short name becomes
individual/<short name> under the project base, typed by its definition's
class. A feature of that definition whose value is a reference to another
such usage becomes a property triple between the two individuals.

Usage: python derive.py <full.json> <sysml.library dir> <shapes.ttl> <individuals.ttl>
"""

import sys
from pathlib import Path

from rdflib import RDF, XSD, BNode, Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import SH

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shapes"))

from common import LIB, LIBRARY_BASE, SCALAR_TYPES, individual_iri, library_ids, load_elements  # noqa: E402
from shacl_export import DEFINITION_TYPES, multiplicity  # noqa: E402

CLASS_TYPES = DEFINITION_TYPES | {"ItemDefinition"}
FEATURE_TYPES = {
    "PartUsage",
    "PortUsage",
    "InterfaceUsage",
    "ReferenceUsage",
    "AttributeUsage",
    "ItemUsage",
}
ENTRY_BASE = "DictionaryEntry"
ENTRY_COMPONENT = "component"
ENTRY_NAME = "entryName"


class Model:
    def __init__(self, elements, by_id, scalars):
        self.by_id = by_id
        self.scalars = scalars
        self.classes = {
            e["@id"]: e["declaredName"]
            for e in elements
            if e["@type"] in CLASS_TYPES and e.get("declaredName")
        }
        self.generals = {}
        for e in elements:
            if e["@type"] == "Subclassification":
                specific, general = e["specific"]["@id"], e["general"]["@id"]
                if specific in self.classes and general in self.classes:
                    self.generals.setdefault(specific, []).append(general)
        self.own_features = {}
        for e in elements:
            if e["@type"] != "FeatureMembership":
                continue
            owner = e.get("owningType", {}).get("@id")
            member = by_id.get(e.get("ownedMemberElement", {}).get("@id"))
            if owner in self.classes and member and member["@type"] in FEATURE_TYPES:
                self.own_features.setdefault(owner, []).append((e["memberName"], member))
        self.enum_values = {}
        for e in elements:
            if (
                e["@type"] == "EnumerationUsage"
                and e.get("owningNamespace", {}).get("@id") in self.classes
            ):
                self.enum_values.setdefault(e["owningNamespace"]["@id"], []).append(
                    e["declaredName"]
                )

    def class_iri(self, class_id):
        return LIB[f"class/{self.classes[class_id]}"]

    def ancestors(self, class_id):
        seen, stack = [], [class_id]
        while stack:
            current = stack.pop()
            if current not in seen:
                seen.append(current)
                stack.extend(self.generals.get(current, []))
        return seen

    def named_class(self, name):
        return next(i for i, n in self.classes.items() if n == name)

    def features(self, class_id):
        """(declaring class id, feature name, usage) for every feature the
        class owns or inherits."""
        return [
            (owner, name, usage)
            for owner in self.ancestors(class_id)
            for name, usage in self.own_features.get(owner, [])
        ]

    def feature_type(self, usage):
        types = usage.get("type") or []
        return types[0]["@id"] if types else None

    def property_iri(self, owner_id, name):
        return LIB[f"property/{self.classes[owner_id]}_{name}"]


def add_cardinality(g, node, lower, upper, qualified=False):
    min_term, max_term = (
        (SH.qualifiedMinCount, SH.qualifiedMaxCount) if qualified else (SH.minCount, SH.maxCount)
    )
    if lower:
        g.add((node, min_term, Literal(lower)))
    if upper is not None:
        g.add((node, max_term, Literal(upper)))


def derive_shapes(model):
    g = Graph()
    g.bind("sh", SH)
    entry_base = model.named_class(ENTRY_BASE)
    entry_component = model.property_iri(entry_base, ENTRY_COMPONENT)
    entry_name = model.property_iri(entry_base, ENTRY_NAME)
    skipped = []

    for class_id, name in sorted(model.classes.items(), key=lambda item: item[1]):
        shape = LIB[f"shape/{name}"]
        g.add((shape, RDF.type, SH.NodeShape))
        g.add((shape, SH.targetClass, model.class_iri(class_id)))
        is_part = model.by_id[class_id]["@type"] == "PartDefinition"
        entry_names = []

        for owner, feature, usage in model.features(class_id):
            type_id = model.feature_type(usage)
            lower, upper = multiplicity(usage, model.by_id)
            if is_part and type_id in model.classes and entry_base in model.ancestors(type_id):
                entry_names.append(feature)
                prop = LIB[f"shape/{name}-{feature}"]
                qualified = BNode()
                name_shape = BNode()
                g.add((shape, SH.property, prop))
                g.add((prop, SH.path, _inverse(g, entry_component)))
                g.add((prop, SH.qualifiedValueShape, qualified))
                g.add((qualified, SH["class"], model.class_iri(type_id)))
                g.add((qualified, SH.property, name_shape))
                g.add((name_shape, SH.path, entry_name))
                g.add((name_shape, SH.hasValue, Literal(feature)))
                add_cardinality(g, prop, lower, upper, qualified=True)
                g.add((prop, SH.severity, SH.Violation))
                continue

            prop = URIRef(f"{model.property_iri(owner, feature)}-shape")
            if type_id in model.scalars:
                g.add((prop, SH.datatype, XSD[SCALAR_TYPES[model.scalars[type_id]]]))
            elif type_id in model.enum_values:
                enum_name = model.classes[type_id]
                values = [LIB[f"individual/{enum_name}/{v}"] for v in model.enum_values[type_id]]
                listed = BNode()
                Collection(g, listed, values)
                g.add((prop, SH["in"], listed))
            elif type_id in model.classes:
                g.add((prop, SH["class"], model.class_iri(type_id)))
            else:
                skipped.append(f"{name}.{feature}")
                continue
            g.add((shape, SH.property, prop))
            g.add((prop, SH.path, model.property_iri(owner, feature)))
            add_cardinality(g, prop, lower, upper)
            g.add((prop, SH.severity, SH.Violation))

        if entry_names:
            closure = LIB[f"shape/{name}-entries"]
            declared = BNode()
            entry_shape = BNode()
            name_shape = BNode()
            Collection(g, declared, [Literal(n) for n in entry_names])
            g.add((shape, SH.property, closure))
            g.add((closure, SH.path, _inverse(g, entry_component)))
            g.add((closure, SH.node, entry_shape))
            g.add((entry_shape, SH.property, name_shape))
            g.add((name_shape, SH.path, entry_name))
            g.add((name_shape, SH["in"], declared))
            g.add((closure, SH.severity, SH.Violation))

    return g, skipped


def _inverse(g, path):
    node = BNode()
    g.add((node, SH.inversePath, path))
    return node


def derive_individuals(model, elements):
    g = Graph()
    usages = {
        e["@id"]: e
        for e in elements
        if e["@type"] == "PartUsage"
        and e.get("declaredShortName")
        and model.feature_type(e) in model.classes
    }
    for usage in usages.values():
        subject = URIRef(individual_iri(usage["declaredShortName"]))
        type_id = model.feature_type(usage)
        g.add((subject, RDF.type, model.class_iri(type_id)))
        for owner, feature, member in model.features(type_id):
            target = _referenced_usage(member, model.by_id)
            if target in usages:
                g.add(
                    (
                        subject,
                        model.property_iri(owner, feature),
                        URIRef(individual_iri(usages[target]["declaredShortName"])),
                    )
                )
    return g


def _referenced_usage(usage, by_id):
    for ref in usage.get("ownedRelationship") or []:
        relationship = by_id[ref["@id"]]
        if relationship["@type"] == "FeatureValue":
            value = by_id[relationship["value"]["@id"]]
            if value["@type"] == "FeatureReferenceExpression":
                return value["referent"]["@id"]
    return None


def main():
    full_json, library_dir, shapes_out, individuals_out = sys.argv[1:5]
    elements, by_id = load_elements(full_json)
    model = Model(elements, by_id, library_ids(library_dir, SCALAR_TYPES))
    shapes, skipped = derive_shapes(model)
    shapes.serialize(destination=shapes_out, format="turtle")
    individuals = derive_individuals(model, elements)
    individuals.serialize(destination=individuals_out, format="turtle")
    print(
        f"wrote {shapes_out}: {len(shapes)} triples, {len(model.classes)} node shapes; "
        f"{individuals_out}: {len(individuals)} triples; features with no derivable constraint: "
        f"{', '.join(skipped) or 'none'}; library base {LIBRARY_BASE}"
    )


if __name__ == "__main__":
    main()
