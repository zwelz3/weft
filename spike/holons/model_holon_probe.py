"""Probe the holonic behaviors decision 0010 depends on.

Run with holonic installed from the commit decision 0003 pins:

    pip install "git+https://github.com/zwelz3/holonic@455071071bc574e434ddf49f1289ad6410d96038"
    python spike/holons/model_holon_probe.py

Uses the in-memory rdflib backend. Prints one labeled result per behavior;
model-holon-probe.md records the output.
"""

from holonic import HolonicDataset

E = "urn:probe:"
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


if __name__ == "__main__":
    main()
