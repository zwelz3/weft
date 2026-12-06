# RDF representation of elements for direct SPARQL consumers

> Draft issue for [Open-MBEE/flexo-mms-sysmlv2](https://github.com/Open-MBEE/flexo-mms-sysmlv2). Decision [0015](../decisions/0015-flexo-mirror-extension.md) keeps it as input to the Flexo mirror extension, which is built in a separate repository. The text was re-verified at commit `6fbd8c424a90307c3fb529c8c270c4839e48cccd` on 2026-12-06 and is ready to file. The maintainer files it.

## Context

We are building git-first tooling for SysML v2 (textual models in git, checked in CI) that mirrors each commit into Flexo through the standard SysML v2 API. Round trips through the API work, because the JSON that goes in comes back out. The points below concern consumers that read the triplestore directly over SPARQL, such as a digital-thread layer that links model elements to tickets, commits, and tests. For those consumers the triples are the contract rather than the JSON.

All references are to commit `6fbd8c424a90307c3fb529c8c270c4839e48cccd` on `develop`.

## Observations

### 1. Element IRIs use one URN namespace on every deployment

`SYSMLV2.element(id)` mints `urn:sysmlv2:element:<id>` for every project on every deployment ([Namespaces.kt#L13-L21](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/Namespaces.kt#L13-L21)). The IRI does not dereference, so an external graph that links to an element cannot resolve the link. Uniqueness across projects also rests entirely on the element identifiers, which some tools derive from model structure and names rather than generating at random.

Are these IRIs meant to be public identifiers that external data links to? If they are, would a configurable base per deployment or per project be in scope?

### 2. Order is recoverable only from a JSON string

An array value is written twice, as unordered triples and as a serialized JSON string under `urn:sysmlv2:annotation:json:<key>` ([CommitApi.kt#L382-L412](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/apis/CommitApi.kt#L382-L412)). Reads prefer the JSON string ([ElementApi.kt#L109-L130](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/apis/ElementApi.kt#L109-L130)), so the API preserves order while a SPARQL query cannot see it. Data loaded as RDF without the string comes back sorted by value ([ElementApi.kt#L131-L140](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/apis/ElementApi.kt#L131-L140)). Deleting an element reads each referencing JSON string out of the store and writes it back, because SPARQL cannot edit the string ([CommitApi.kt#L449-L496](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/apis/CommitApi.kt#L449-L496)). Membership order, parameter order, and feature-chain order carry meaning in KerML, and a direct consumer loses each of them.

Is the JSON string a permanent part of the storage format? Would an ordering in the triples (an `rdf:List`, or an index on each entry) be considered, keeping the string for the API path if it is still needed?

### 3. `null` is stored as `rdf:nil`

A JSON `null` becomes `rdf:nil` ([CommitApi.kt#L373-L376](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/apis/CommitApi.kt#L373-L376)). The code comment explains the choice (lists are not otherwise used). A generic RDF consumer reads `rdf:nil` as the empty list, and the two meanings would collide if item 2 adopted `rdf:List`. An absent triple or a dedicated term avoids the collision. The query API already matches a `null` constraint against an absent triple and `rdf:nil` alike ([QueryApi.kt#L104-L106](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/apis/QueryApi.kt#L104-L106)).

### 4. Ownership of the vocabulary namespace

Properties and types are minted as `https://www.omg.org/spec/SysML#<jsonKey>` ([Namespaces.kt#L12](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/kotlin/org/openmbee/flexo/sysmlv2/Namespaces.kt#L12)). The metaclass hierarchy added for #30 uses the same namespace and is copied from OpenSysML ([sysml-metaclasses.ttl#L1-L13](https://github.com/Open-MBEE/flexo-mms-sysmlv2/blob/6fbd8c424a90307c3fb529c8c270c4839e48cccd/src/main/resources/sysml-metaclasses.ttl#L1-L13)). Was this namespace coordinated with OMG or with the API specification's JSON-LD material, or chosen locally? Consumers who align these terms with other ontologies depend on the answer, because an alignment to a namespace that later changes has to be redone.

## Why this matters now

Item 2 limits what the triplestore answers without going back through the REST API, and items 1 and 4 decide whether external graphs can link to Flexo-held elements and terms. None of them affects API correctness. Changing emitted IRIs or triple shapes after deployments accumulate data becomes a migration for each of them, which is the reason for raising the points before that happens.

We can contribute, for example a design note for item 2, and would like to know which items are in scope first.
