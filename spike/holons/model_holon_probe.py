"""Probe the holonic behaviors decision 0010 depends on.

Run with the holonic release Weft requires (docs/VERSIONS.md):

    pip install "holonic==0.9.0"
    python spike/holons/model_holon_probe.py

Uses the in-memory rdflib backend. Prints one labeled result per behavior;
model-holon-probe.md records the output.
"""

import pyshacl
from rdflib import Graph, Namespace

from holonic import HolonicDataset, SealedPortalError

E = "urn:probe:"
CGA = "urn:holonic:ontology:"
SUBCLASS_OF = "<http://www.w3.org/2000/01/rdf-schema#subClassOf>"
REGISTRY = "urn:holarchy:registry"
ONTOLOGY = "urn:holonic:ontology:cga"
AGENT = f"{E}weft"
ALL = "CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }"
SHAPES = f"""
@prefix sh: <http://www.w3.org/ns/shacl#> .
<{E}FlowShape> a sh:NodeShape ; sh:targetSubjectsOf <{E}flow> ;
    sh:property [ sh:path <{E}flow> ; sh:maxCount 1 ] .
"""


def version_triples(flow):
    return f'<{E}pump> <{E}flow> {flow} . <{E}pump> <{E}label> "Pump" .'


def interior(ds, holon):
    rows = ds.query(f"SELECT ?p ?o WHERE {{ GRAPH <{holon}/interior> {{ <{E}pump> ?p ?o }} }}")
    return sorted(f"{str(r['p']).removeprefix(E)}={r['o']}" for r in rows)


def activity(ds, source, target):
    rows = ds.query(f"""PREFIX prov: <http://www.w3.org/ns/prov#>
        SELECT ?a WHERE {{ GRAPH ?g {{ ?a a prov:Activity ; prov:used <{source}> ; prov:generated <{target}> }} }}""")
    return str(rows[0]["a"]) if rows else None


def path(ds, source, target):
    """The IRIs of the portals on the path find_path returns, without the probe prefix."""
    found = ds.find_path(source, target)
    return None if found is None else [str(p.iri).removeprefix(E) for p in found]


def serving(ds, capability):
    """The templates that serve a capability, without the probe prefix."""
    return sorted(str(t.iri).removeprefix(E) for t in ds.find_portal_templates(capability=capability))


def registry_violations(ds, *graphs):
    """The messages of the Violations cga-shapes.ttl reports on the registry graph and ``graphs``."""
    data = Graph()
    for graph in (ds.registry_iri, *graphs):
        source = ds.backend.get_graph(graph)
        for prefix, namespace in source.namespaces():
            data.bind(prefix, namespace, override=False)
        data += source
    _, report, _ = pyshacl.validate(data,
                                    shacl_graph=ds.backend.get_graph(f"{CGA}cga-shapes"),
                                    allow_warnings=True)
    sh = Namespace("http://www.w3.org/ns/shacl#")
    return sorted(str(report.value(result, sh.resultMessage))
                  for result in report.subjects(sh.resultSeverity, sh.Violation))


def setup(versions, source_layer=None):
    ds = HolonicDataset()
    model = ds.add_holon(f"{E}model", "model", holon_type="cga:AggregateHolon")
    ds.add_interior(model, "", graph_iri=f"{model}/interior")
    shared = None
    for name, flow in versions:
        holon = ds.add_holon(f"{E}{name}", name, member_of=model)
        ds.add_interior(holon, version_triples(flow), graph_iri=f"{holon}/interior")
        shared = ds.add_boundary(holon, "" if shared else SHAPES, graph_iri=f"{E}policy")
        extra = f"<{E}portal-{name}> <urn:holonic:ontology:sourceLayer> {source_layer} ." if source_layer else None
        ds.add_portal(f"{E}portal-{name}", holon, model, ALL, extra_ttl=extra)
    ds.add_boundary(model, "", graph_iri=shared)
    return ds, model


def working_holon(ds):
    work = ds.add_holon(f"{E}work", "work", holon_type="cga:EphemeralHolon")
    ds.add_interior(work, "", graph_iri=f"{work}/interior")
    return work


def refusal(traversal, *args, **kwargs):
    """The SealedPortalError a traversal raises and the IRI it names, or None if it ran."""
    try:
        traversal(*args, **kwargs)
    except SealedPortalError as error:
        return f"SealedPortalError naming {error.portal_iri.removeprefix(E)}"
    return None


def declare(ds, graphs):
    for graph, triples in graphs.items():
        ds.backend.update(f"INSERT DATA {{ GRAPH <{graph}> {{ {triples} }} }}")


def clear_interior(ds, model):
    ds.backend.update(f"CLEAR GRAPH <{model}/interior>")


def main():
    ds, model = setup([("v1", 10), ("v2", 20)])
    print("1 shared boundary conforms on v1, v2:",
          ds.validate_membrane(f"{E}v1").conforms, ds.validate_membrane(f"{E}v2").conforms)

    ds.traverse(f"{E}v1", model, agent_iri=AGENT)
    ds.traverse(f"{E}v2", model, agent_iri=AGENT)
    print("2 after traversals from v1 and v2:", interior(ds, model),
          "conforms:", ds.validate_membrane(model).conforms)

    ds.rollback_traversal(activity(ds, f"{E}v1", model))
    print("3 after rolling back v1:", interior(ds, model))
    print("4 derivation_chain after the rollback:", ds.derivation_chain(model))

    ds, model = setup([("v1", 10)])
    ds.traverse(f"{E}v1", model)
    print("5 activity recorded without agent_iri:", activity(ds, f"{E}v1", model) is not None)

    ds, model = setup([("v1", 10), ("v2", 10)])
    ds.traverse(f"{E}v1", model, agent_iri=AGENT)
    clear_interior(ds, model)
    ds.traverse(f"{E}v2", model, agent_iri=AGENT)
    print("6 cleared, then traversed from v2 with the same projection:", interior(ds, model))
    clear_interior(ds, model)
    ds.backend.update(f"""DELETE WHERE {{ GRAPH <{model}/context> {{
        ?s <urn:holonic:ontology:lastProjectionHash> ?h }} }}""")
    ds.traverse(f"{E}v2", model, agent_iri=AGENT)
    print("6 cleared and hash deleted, then traversed:", interior(ds, model))

    for layer in (None, "<urn:holonic:ontology:InteriorRole>"):
        ds, model = setup([("v1", 10)], source_layer=layer)
        ds.add_projection(f"{E}v1", f'<{E}pump> <{E}projected> "yes" .')
        ds.traverse(f"{E}v1", model, agent_iri=AGENT)
        print(f"7 sourceLayer {layer or 'unset'}, source has a projection:", interior(ds, model))

    ds, model = setup([("v1", 10), ("v2", 20)])
    ds.remove_holon(f"{E}v1")
    print("8 shared boundary triples after remove_holon(v1):", len(ds.backend.get_graph(f"{E}policy")))

    ds, model = setup([("v1", 10)])
    ds.traverse(f"{E}v1", model, agent_iri=AGENT)
    ds.backend.update(f"""DELETE DATA {{ GRAPH <{E}v1/interior> {{ <{E}pump> <{E}flow> 10 }} }} ;
        INSERT DATA {{ GRAPH <{E}v1/interior> {{ <{E}pump> <{E}flow> 30 }} }}""")
    ds.rollback_traversal(activity(ds, f"{E}v1", model))
    print("9 rollback after the source changed in place:", interior(ds, model))

    ds, model = setup([("v1", 10)])
    ds.add_portal(f"{E}current", model, f"{E}v1", portal_type="cga:IconPortal", label="main")
    stored = ds.query(f"""SELECT ?g WHERE {{ GRAPH ?g {{ <{E}current> a ?t }} }}""")
    print("10 graphs holding the model holon's icon portal:", sorted(str(r["g"]) for r in stored),
          "model conforms:", ds.validate_membrane(model).conforms)
    try:
        ds.traverse(model, f"{E}v1", agent_iri=AGENT)
        print("11 traverse an icon portal: returned, v1 interior", interior(ds, f"{E}v1"))
    except Exception as error:
        print("11 traverse an icon portal raises:", type(error).__name__)

    ds, model = setup([("v1", 10)])
    work = ds.add_holon(f"{E}work", "work", holon_type="cga:EphemeralHolon")
    ds.add_interior(work, "", graph_iri=f"{work}/interior")
    hop = ds.add_holon(f"{E}hop", "hop")
    ds.add_interior(hop, "", graph_iri=f"{hop}/interior")
    ds.add_portal(f"{E}closed", f"{E}v1", work, ALL,
                  extra_ttl=f"<{E}closed> <urn:holonic:ontology:isTraversable> false .")
    ds.add_portal(f"{E}sealed", f"{E}v1", hop, portal_type="cga:SealedPortal")
    ds.add_portal(f"{E}onward", hop, work, ALL)
    print("12 find_path v1 to work:", path(ds, f"{E}v1", work),
          "v1 to hop:", path(ds, f"{E}v1", hop))
    try:
        ds.traverse(f"{E}v1", work, agent_iri=AGENT)
        print("13 traverse a portal with isTraversable false:", interior(ds, work))
    except Exception as error:
        print("13 traverse a portal with isTraversable false raises:", type(error).__name__)

    ds, model = setup([("v1", 10), ("v2", 20)])
    capability = f"{E}status-intent"
    for version in ("v1", "v2"):
        ds.add_portal_template(f"{E}{version}-status", model, f"{E}{version}", ALL,
                               capabilities=[capability])
    v1_boundary = f"SELECT * WHERE {{ GRAPH <{E}v1/boundary> {{ ?s ?p ?o }} }}"
    boundary_before = len(ds.query(v1_boundary))
    work = ds.add_holon(f"{E}work", "work", holon_type="cga:EphemeralHolon")
    ds.add_interior(work, "", graph_iri=f"{work}/interior")
    ds.traverse_template(f"{E}v1-status", work, agent_iri=AGENT)
    plans = ds.query("""PREFIX prov: <http://www.w3.org/ns/prov#>
        SELECT ?plan WHERE { GRAPH ?g { ?a prov:qualifiedAssociation/prov:hadPlan ?plan } }""")
    boundary_after = len(ds.query(v1_boundary))
    print("14 traverse_template v1 into work:", interior(ds, work),
          "plan:", [str(r["plan"]).removeprefix(E) for r in plans],
          "v1 boundary triples before, after:", boundary_before, boundary_after)
    ds.remove_holon(work)
    print("15 templates serving the intent after remove_holon(work):",
          serving(ds, capability))
    ds.remove_holon(f"{E}v1")
    print("16 templates serving the intent after remove_holon(v1):",
          serving(ds, capability))

    ds, model = setup([("v1", 10)])
    ds.add_portal_template(f"{E}closed-status", model, f"{E}v1", ALL, capabilities=[capability],
                           extra_ttl=f"<{E}closed-status> <{CGA}isTraversable> false .")
    work = working_holon(ds)
    print("17 traverse_template, template with isTraversable false:",
          refusal(ds.traverse_template, f"{E}closed-status", work, agent_iri=AGENT),
          "work interior:", interior(ds, work),
          "templates serving the intent:", serving(ds, capability),
          "registry violations:", registry_violations(ds))
    text_false = f'<{E}text-status> <{CGA}isTraversable> "false" .'
    try:
        ds.add_portal_template(f"{E}text-status", model, f"{E}v1", ALL, extra_ttl=text_false)
        print('17 add_portal_template, isTraversable "false" as a string: written')
    except ValueError as error:
        print('17 add_portal_template, isTraversable "false" as a string raises:',
              type(error).__name__)
        ds.add_portal_template(f"{E}text-status", model, f"{E}v1", ALL)
        declare(ds, {f"{model}/boundary": text_false, ds.registry_iri: text_false})
    print('17 traverse_template, template with isTraversable "false" as a string:',
          refusal(ds.traverse_template, f"{E}text-status", work, agent_iri=AGENT),
          "work interior:", interior(ds, work),
          "registry violations:", registry_violations(ds))
    try:
        ds.add_portal(f"{E}text-portal", f"{E}v1", work, ALL,
                      extra_ttl=f'<{E}text-portal> <{CGA}isTraversable> "false" .')
        print('17 add_portal, isTraversable "false" as a string: written')
    except ValueError as error:
        print('17 add_portal, isTraversable "false" as a string raises:', type(error).__name__)
    ds, model = setup([("v1", 10)])
    ds.add_portal_template(f"{E}sealed-status", model, f"{E}v1", ALL,
                           extra_ttl=f"<{E}sealed-status> a <{CGA}SealedPortal> .")
    print("17 template typed SealedPortal, registry violations:", registry_violations(ds))
    ds, model = setup([("v1", 10)])
    declare(ds, {f"{E}vocab": f"<{E}Withheld> {SUBCLASS_OF} <{CGA}SealedPortal> ."})
    ds.add_portal_template(f"{E}withheld-status", model, f"{E}v1", ALL,
                           extra_ttl=f"<{E}withheld-status> a <{E}Withheld> .")
    print("17 template typed a subclass of SealedPortal, registry violations:", registry_violations(ds),
          "traverse_template:", refusal(ds.traverse_template, f"{E}withheld-status", working_holon(ds)))
    print("17 template typed a subclass of SealedPortal, registry and axiom graph violations:",
          registry_violations(ds, f"{E}vocab"))

    chains = {
        "direct": {f"{E}vocab": f"<{E}Withheld> {SUBCLASS_OF} <{CGA}SealedPortal> ."},
        "chain in one graph": {f"{E}vocab": f"<{E}Withheld> {SUBCLASS_OF} <{E}Closed> . "
                                            f"<{E}Closed> {SUBCLASS_OF} <{CGA}SealedPortal> ."},
        "chain across two graphs": {f"{E}vocab": f"<{E}Withheld> {SUBCLASS_OF} <{E}Closed> .",
                                    f"{E}vocab2": f"<{E}Closed> {SUBCLASS_OF} <{CGA}SealedPortal> ."},
        "chain in the registry": {REGISTRY: f"<{E}Withheld> {SUBCLASS_OF} <{E}Closed> . "
                                            f"<{E}Closed> {SUBCLASS_OF} <{CGA}SealedPortal> ."},
        "chain in the ontology graph": {ONTOLOGY: f"<{E}Withheld> {SUBCLASS_OF} <{E}Closed> . "
                                                  f"<{E}Closed> {SUBCLASS_OF} <{CGA}SealedPortal> ."},
        "chain across the registry and the ontology graph": {
            REGISTRY: f"<{E}Withheld> {SUBCLASS_OF} <{E}Closed> .",
            ONTOLOGY: f"<{E}Closed> {SUBCLASS_OF} <{CGA}SealedPortal> ."},
    }
    for name, axioms in chains.items():
        ds, model = setup([("v1", 10)])
        declare(ds, axioms)
        work = working_holon(ds)
        ds.add_portal(f"{E}withheld", f"{E}v1", work, ALL, portal_type=f"{E}Withheld")
        print(f"18 portal typed a subclass of SealedPortal, {name}: find_path",
              path(ds, f"{E}v1", work), "traverse:", refusal(ds.traverse, f"{E}v1", work, agent_iri=AGENT),
              "work interior:", interior(ds, work))

    ds, model = setup([("v1", 10), ("v2", 20)])
    for version in ("v1", "v2"):
        ds.add_portal_template(f"{E}{version}-status", model, f"{E}{version}", ALL,
                               capabilities=[capability])
    ds.remove_holon(model)
    held = ds.query(f"SELECT ?g WHERE {{ GRAPH ?g {{ ?t a <{CGA}PortalTemplate> }} }}")
    print("19 templates serving the intent after remove_holon(model):", serving(ds, capability),
          "graphs typing a template:", [str(r["g"]) for r in held],
          "version holons kept:", [v for v in ("v1", "v2") if ds.get_holon(f"{E}{v}")])


if __name__ == "__main__":
    main()
