# MCP service for capturing and serving the model

Weft's first workflow has an agent write SysML v2, and decision 0010 makes intents the way a consumer obtains what one process needs from the model. Both need a tool surface an agent can call. The Model Context Protocol (MCP) is an open protocol that agent harnesses support, so one MCP service gives any such agent both directions. This brief states the service's tools, constraints, and acceptance criteria. The capability to serve the model over MCP is the requirement; whether the service ships inside the `weft` package or beside it is decided in the decision record this brief calls for.

## Directions

**Capture.** An agent adds or edits requirements, interfaces, and components in a checkout. The service wraps sysml-toolkit's checks, lint, and transformations, so the agent revises until the checks pass. The change reaches the record as a pull request reviewed like any other change (decision 0001), and the prompt that produced it is not stored (AGENTS.md rule 2).

**Serve.** A development agent requests what one task needs. The service runs an intent on a recorded ref (decision 0010) and returns the working holon's content with its validation report, so the agent receives the part of the model the task needs, checked for completeness, rather than the repository.

## Tools

| Tool | Direction | Input | Output |
|---|---|---|---|
| `check` | Capture | A file or the project | sysml-toolkit `check --strict` findings with source spans |
| `lint` | Capture | A file or the project | sysml-toolkit `lint` findings with source spans |
| `describe_element` | Both | A qualified name or a declared short name | The element's metaclass, owned features, relationships, and trace links |
| `list_members` | Both | A package or definition | Its members with their metaclasses and short names |
| `apply_transformation` | Capture | One of the toolkit's transformations (`rename`, `insert_member`, `remove`, `extract_definition`) and its arguments | The changed files, with untouched text byte-identical |
| `render_view` | Both | An element and one of the toolkit's views | The PlantUML text of the view |
| `list_intents` | Serve | None | The intents the model holon offers, with each shape's required properties |
| `run_intent` | Serve | An intent, a recorded ref, and a focus element | The working holon's content and its membrane validation report |

The tool names, their input schemas, and their output schemas are Weft's first public interface. They fall under the API contract, which breaks cheaply before 1.0. Any IRI in an output falls under the graph contract (AGENTS.md rule 3).

## Constraints

- The service runs as a local process over standard input and output, and needs no server, so it is a tier 0 feature (decision 0001). A networked transport, or a service reading a shared Fuseki store, is a tier 1 addition.
- Checks and intent runs make no network request (AGENTS.md rule 9).
- The capture tools write only inside the checkout the service was started in. The service does not commit, push, or open pull requests; the agent's harness or the person does.
- `run_intent` reads recorded refs only, so every result names the commit it was derived from (decision 0010).
- The MCP Python SDK is MIT-licensed; it and every dependency it brings into the package are checked for compatibility with Apache-2.0 before packaging (AGENTS.md rule 13).

## Order of work

The capture tools depend on sysml-toolkit and the stand-in model ([zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22)) and on no other Weft component, so they can be built and demonstrated before the serve tools. `run_intent` and `list_intents` depend on the derivation, the model holon, and the first intent in [docs/plans/intent-examples.md](intent-examples.md).

1. A decision record that fixes the tool contract, the transport, the write scope, and the packaging.
2. The capture tools.
3. The serve tools, once the first intent passes its acceptance criteria.

Whether the toolkit's Python bindings expose the transformation API at the commit decision 0002 pins is unverified, and the decision record states how `apply_transformation` reaches it.

## Acceptance criteria

1. A test drives the service through the MCP SDK's client in the same process.
2. `check` and `lint` return findings with source spans for a file with a known error, and none for the stand-in model.
3. `apply_transformation` with `rename` changes only the renamed element's text and the references to it.
4. `run_intent` on the verification-status intent conforms on the complete fixture and returns a Violation that names the missing property when the test results are withheld.
5. A test asserts that every tool is exercised against a model in this repository (AGENTS.md rule 8).
