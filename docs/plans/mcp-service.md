# MCP service for capturing and serving the model

Weft's first workflow has an agent write SysML v2, and decision 0010 makes intents the way a consumer obtains what one process needs from the model. Both need a tool surface an agent can call. The Model Context Protocol (MCP) is an open protocol that agent harnesses support, so one MCP service gives any such agent both directions. This brief states the service's tools, constraints, and acceptance criteria. The capability to serve the model over MCP is the requirement. Decision [0017](../decisions/0017-mcp-service.md), proposed, fixes the tool contract, the transport, the write scope, the packaging, and how each tool reaches sysml-toolkit and holonic, and supersedes this brief where the two differ.

## Directions

**Capture.** An agent adds or edits requirements, interfaces, and components in a checkout. The service wraps sysml-toolkit's checks, lint, and transformations, so the agent revises until the checks pass. It also runs the project's policy shapes over the agent's draft in a version holon's membrane, because sysml-toolkit checks metamodel well-formedness and SHACL checks project policy (AGENTS.md rule 6). The change reaches the record as a pull request reviewed like any other change (decision 0001), and the prompt that produced it is not stored (AGENTS.md rule 2).

**Serve.** A development agent requests what one task needs. The service runs an intent on a recorded ref (decision 0010) and returns the working holon's content with its validation report and the provenance of the run, so the agent receives the part of the model the task needs, checked for completeness and attributable to the agent and the commit it read, rather than the repository. The agent reaches the model only through the intents the model holon offers, not through an open query endpoint.

## Tools

| Tool | Direction | Input | Output |
|---|---|---|---|
| `check` | Capture | A file or the project | sysml-toolkit `check --strict` findings with source spans |
| `lint` | Capture | A file or the project | sysml-toolkit `lint` findings with source spans |
| `describe_element` | Both | A qualified name or a declared short name | The element's metaclass, owned features, relationships, and trace links |
| `list_members` | Both | A package or definition | Its members with their metaclasses and short names |
| `validate` | Capture | The working tree, or a recorded ref | The membrane validation report of a version holon derived from it, against the project's policy shapes, with the number of focus nodes each policy node shape's target selects |
| `apply_transformation` | Capture | One of the toolkit's transformations (`rename`, `insert_member`, `remove`, `extract_definition`) and its arguments | The changed files, with untouched text byte-identical |
| `render_view` | Both | An element and one of the toolkit's views | The PlantUML text of the view |
| `list_intents` | Serve | None | The intents the model holon offers, with each shape's required properties |
| `run_intent` | Serve | An intent, a recorded ref, and a focus element | The triples of the working holon that the intent's focus shape reaches from the focus element, the membrane validation report, and the run's provenance record (the agent and the commit read); no content when the report has a Violation, and a denial naming the template when an input is closed |

Decision 0017 gives each tool's input and output schema. The tool names, their input schemas, and their output schemas are a public interface of Weft beside the `weft` command, and decision 0017 calls them the service's API contract, which breaks cheaply before 1.0. Any IRI in an output falls under the graph contract (AGENTS.md rule 3).

## Constraints

- The service runs as a local process over standard input and output, and needs no server, so it is a tier 0 feature (decision 0001). A networked transport, or a service reading a shared Fuseki store, is a tier 1 addition.
- Checks and intent runs make no network request (AGENTS.md rule 9).
- The capture tools write only inside the checkout the service was started in. The service does not commit, push, or open pull requests; the agent's harness or the person does.
- `run_intent` reads recorded refs only, so every result names the commit it was derived from (decision 0010).
- The MCP Python SDK is MIT-licensed; it and every dependency it brings into the package are checked for compatibility with Apache-2.0 before packaging (AGENTS.md rule 13). Decision 0017 records that check for `mcp` 2.3.0.

## Order of work

The capture tools other than `validate` depend on sysml-toolkit and the stand-in model ([zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22)) and on no other Weft component, so they can be built and demonstrated before the serve tools. `validate` depends on the derivation, on the version holons ([zwelz3/weft#39](https://github.com/zwelz3/weft/issues/39)), and on the policy shapes in `src/weft/shapes/weft-profile.ttl` (a requirement the thread links to has a declared short name, at Violation severity; every thread requirement has a declared short name, a verification method, and a verification case, each at Warning severity), which the profile brief states and [zwelz3/weft#21](https://github.com/zwelz3/weft/issues/21) delivers. `run_intent` and `list_intents` depend on the derivation, the model holon, and the first intent in [docs/plans/intent-examples.md](intent-examples.md).

1. A decision record that fixes the tool contract, the transport, the write scope, and the packaging: decision [0017](../decisions/0017-mcp-service.md), proposed.
2. The capture tools other than `validate`.
3. `validate`, once the derivation, the version holons, and the policy shapes exist.
4. The serve tools, once the first two intents pass their acceptance criteria.

Decision 0017 records that the toolkit's Python bindings expose the transformation API at the commit decision 0002 pins, that they expose no lint call, and that their `check` findings carry no end position and omit the unused private imports the CLI reports; it states how each tool reaches the toolkit.

## Acceptance criteria

1. A test drives the service through the MCP SDK's client in the same process.
2. `check` and `lint` return findings with source spans for a file with a known error, and none for the stand-in model.
3. `apply_transformation` with `rename` changes only the renamed element's text and the references to it.
4. `run_intent` on the verification-status intent conforms on the complete fixture and returns a Violation that names the missing property, and no content, when the test results are removed.
5. The provenance record `run_intent` returns names the agent and the commit the ref resolved to.
6. `validate` reports a requirement without a verification method on a model that passes sysml-toolkit's checks.
7. `validate` gives a policy node shape whose target matches no node a count of 0, and gives `RequirementVerificationMethodShape` a count of N on a model with N thread requirements.
8. A test asserts that every tool is exercised against a model in this repository (AGENTS.md rule 8).
