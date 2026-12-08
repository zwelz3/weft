# 0003. holonic for graph organization

- Status: accepted
- Date: 2026-10-08

## Context

Weft produces several graphs from each model version (normative graph, projection, exported ontology, derived shapes) and links them to graphs produced by adapters for other sources, such as Excel workbooks and Teamwork Cloud. Each adapter has its own ontology; no central ontology unifies them. The graphs need named-graph organization, validation boundaries, provenance of how each graph was produced, and controlled movement of data between vocabularies. The deployed quad store is Apache Jena Fuseki.

[holonic](https://github.com/zwelz3/holonic) (0.8.0 on PyPI, Python 3.11 or later) organizes a dataset into holons, each an IRI with four kinds of named graph. Interior graphs hold data, boundary graphs hold SHACL shapes and portal definitions, projection graphs hold what other holons see, and context graphs hold membership and provenance. Portals move data between holons through SPARQL CONSTRUCT queries, alignment holons hold vocabulary mappings, and traversal and validation are recorded with PROV-O. holonic ships an in-memory rdflib backend and a Fuseki backend.

## Decision

Weft organizes its graphs as holons using holonic.

Until holonic 0.9.0 is released, Weft pins holonic `main` at commit `4bb7e466aa7689faaa77a2462be4f12fb39ec578`, the merge of [zwelz3/holonic#104](https://github.com/zwelz3/holonic/pull/104). It carries the fixes for #30 and #50 from [zwelz3/holonic#54](https://github.com/zwelz3/holonic/pull/54) (merged at `25d1c84`), the change in [zwelz3/holonic#56](https://github.com/zwelz3/holonic/pull/56) that makes `validate_membrane` and `dry_run` agree on `conforms`, and the four enhancements decision 0010 requires, from [zwelz3/holonic#61](https://github.com/zwelz3/holonic/pull/61), [zwelz3/holonic#63](https://github.com/zwelz3/holonic/pull/63) (merged through #64), [zwelz3/holonic#64](https://github.com/zwelz3/holonic/pull/64), and [zwelz3/holonic#62](https://github.com/zwelz3/holonic/pull/62). It also carries the corrections to holon and layer removal from [zwelz3/holonic#76](https://github.com/zwelz3/holonic/pull/76) and [zwelz3/holonic#78](https://github.com/zwelz3/holonic/pull/78), to portal blocking and traversal selection from [zwelz3/holonic#79](https://github.com/zwelz3/holonic/pull/79) and [zwelz3/holonic#81](https://github.com/zwelz3/holonic/pull/81), to portal templates from [zwelz3/holonic#80](https://github.com/zwelz3/holonic/pull/80), and to capability validation and portal discovery from [zwelz3/holonic#82](https://github.com/zwelz3/holonic/pull/82). The pin also carries the refusal of the registry as a portal's graph from [zwelz3/holonic#91](https://github.com/zwelz3/holonic/pull/91), the corrections to holon removal from [zwelz3/holonic#90](https://github.com/zwelz3/holonic/pull/90) and [zwelz3/holonic#96](https://github.com/zwelz3/holonic/pull/96), the refusal of the registry as a portal template's graph and the fail-closed reading of `cga:isTraversable` from [zwelz3/holonic#97](https://github.com/zwelz3/holonic/pull/97), and membrane validation that applies SPARQL-based targets and counts each shape's focus nodes from [zwelz3/holonic#100](https://github.com/zwelz3/holonic/pull/100). It also carries `register_layer` from #104, which registers a graph the store already holds as a layer of a holon without writing to the graph. Commit `d8d1758`, at which holonic was first reviewed, precedes all of these merges. Weft moves to the 0.9.0 release from PyPI once it is published, and the pin is removed from this record then.

| Holon layer | Content for one model version |
|---|---|
| Interior | Normative graph; exported ontology as a second interior graph |
| Boundary | Hand-written policy shapes and derived shapes |
| Projection | Thread projection; rendered views |
| Context | Model membership, the ref the version belongs to, provenance of the derivation |

Each source that an adapter covers is its own holon, and portals carry data between source holons and version holons.

Each version holon is `cga:memberOf` the model holon of its model, which describes the model and the paths to its versions and sources ([decision 0010](0010-model-holon.md)).

## Consequences

Tier 0 (decision 0001) runs on the rdflib backend and needs no server. A deployment with Fuseki uses the Fuseki backend with the same holon structure.

A model version is a holon of its own and never shares a holon with another version, because holonic validates the union of a holon's interior graphs as one dataset (open question OQ3).

The adapters' separate ontologies are reconciled through alignment holons and portals rather than through a central ontology that Weft would have to define first.

holonic requires enhancements before this design works end to end. Both projects have the same maintainer, so each is a holonic issue:

- a check that fails validation on interior nodes whose types no boundary shape targets ([zwelz3/holonic#50](https://github.com/zwelz3/holonic/issues/50), after [#30](https://github.com/zwelz3/holonic/issues/30));
- a holon subtype for identity assertions ([#51](https://github.com/zwelz3/holonic/issues/51));
- a query helper that requires a version scope ([#52](https://github.com/zwelz3/holonic/issues/52));
- a backend that reads model versions from Flexo MMS ([#53](https://github.com/zwelz3/holonic/issues/53)).

Decision 0010 adds four more, [#57](https://github.com/zwelz3/holonic/issues/57) to [#60](https://github.com/zwelz3/holonic/issues/60), all merged at the pinned commit.

## Alternatives considered

Plain named graphs with conventions defined in Weft. Rejected because Weft would reimplement holonic's registry, membrane validation, and provenance recording.
