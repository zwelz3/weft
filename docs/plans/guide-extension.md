# MBSE guide extension

Decision [0018](../decisions/0018-mbse-guide-extension.md), proposed, makes the MBSE guide an optional extra of the `weft` package, `weft[guide]`, started with `weft guide` as a second MCP server beside `weft mcp`. This plan states the reference package, the catalog of default process steps, the templates and the scaffold, the tools, the user documentation, the measurement, and an optional row for the workshop demonstration. Decision 0018 supersedes this plan where the two differ.

Every SysML v2 block in this plan is valid textual notation. The blocks were checked together, as one set of units, with `sysmlv2.check` from the bindings built from sysml-toolkit `c8d256b` with the patch series of `toolkit/patches/` and the standard library at `de1070a`, with no finding. The worked example names a generic heater; it stands for any system and is not a model Weft ships.

## Reference package

The reference package is abstract and generic. Its definitions carry no feature a project must redefine, so a project specializes one without restating anything. `ScaffoldRecord` is the provenance a scaffold writes (0018, choice 2), and `ProcessStep` names the ISO/IEC/IEEE 15288 technical process a step belongs to.

```sysml
library package MbseReference {
	doc /* Draft. The reference architecture and process of the MBSE guide (decision 0018). */

	private import ScalarValues::String;

	metadata def ScaffoldRecord {
		doc /* The template a scaffold instantiated, applied to the root package the scaffold wrote. */
		:> annotatedElement : SysML::Package;
		attribute template : String;
		attribute version : String;
	}

	package Architecture {
		part def SystemElement;
		part def SystemOfInterest :> SystemElement;
		part def Subsystem :> SystemElement;
		part def Component :> SystemElement;
		part def ExternalEntity;

		part def SystemContext {
			part system : SystemOfInterest;
			part externals : ExternalEntity[0..*];
		}

		port def InterfacePort;
		interface def SystemInterface;

		action def Function;
		state def OperatingStates;

		allocation def FunctionAllocation {
			end function : Function;
			end performer : SystemElement;
		}

		concern def StakeholderNeed;
		requirement def SystemRequirement;
		verification def SystemVerification;
	}

	package Process {
		private import Architecture::*;

		metadata def ProcessStep {
			doc /* A step of the technical process, with the ISO/IEC/IEEE 15288 technical process it belongs to. */
			:> annotatedElement : SysML::ActionDefinition;
			attribute technicalProcess : String;
		}

		action def DefineStakeholderNeeds {
			@ProcessStep { technicalProcess = "Stakeholder needs and requirements definition"; }
			in context : SystemContext;
			out needs : StakeholderNeed[1..*];
		}

		action def DefineSystemRequirements {
			@ProcessStep { technicalProcess = "System requirements definition"; }
			in needs : StakeholderNeed[1..*];
			out requirements : SystemRequirement[1..*];
		}

		action def BreakDownRequirements {
			@ProcessStep { technicalProcess = "System requirements definition"; }
			in requirements : SystemRequirement[1..*];
			out subrequirements : SystemRequirement[0..*];
		}

		action def DefineLogicalArchitecture {
			@ProcessStep { technicalProcess = "System architecture definition"; }
			in requirements : SystemRequirement[1..*];
			out elements : SystemElement[1..*];
			out interfaces : SystemInterface[0..*];
		}

		action def DefineFunctionalBehavior {
			@ProcessStep { technicalProcess = "System architecture definition"; }
			in requirements : SystemRequirement[1..*];
			out functions : Function[1..*];
		}

		action def DefineStateBehavior {
			@ProcessStep { technicalProcess = "System architecture definition"; }
			in requirements : SystemRequirement[1..*];
			out states : OperatingStates[0..*];
		}

		action def AllocateFunctions {
			@ProcessStep { technicalProcess = "System architecture definition"; }
			in functions : Function[1..*];
			in elements : SystemElement[1..*];
			out allocations : FunctionAllocation[1..*];
		}

		action def DefineVerification {
			@ProcessStep { technicalProcess = "Verification"; }
			in requirements : SystemRequirement[1..*];
			out cases : SystemVerification[1..*];
		}

		action def TechnicalProcess {
			action stakeholderNeeds : DefineStakeholderNeeds;
			action systemRequirements : DefineSystemRequirements;
			action breakdown : BreakDownRequirements;
			action logicalArchitecture : DefineLogicalArchitecture;
			action functionalBehavior : DefineFunctionalBehavior;
			action stateBehavior : DefineStateBehavior;
			action allocateFunctions : AllocateFunctions;
			action verificationDefinition : DefineVerification;

			first stakeholderNeeds then systemRequirements;
			first systemRequirements then breakdown;
			first breakdown then logicalArchitecture;
			first breakdown then functionalBehavior;
			first breakdown then stateBehavior;
			first logicalArchitecture then allocateFunctions;
			first functionalBehavior then allocateFunctions;
			first allocateFunctions then verificationDefinition;

			flow stakeholderNeeds.needs to systemRequirements.needs;
			flow functionalBehavior.functions to allocateFunctions.functions;
			flow logicalArchitecture.elements to allocateFunctions.elements;
		}
	}
}
```

`allocation`, `verification`, and `decide` are keywords of the textual notation, so the usages in `TechnicalProcess` and in the examples below avoid them as names.

### Reference architecture elements

| Element | Construct | Produced by step | Read by step |
|---|---|---|---|
| `SystemOfInterest` | `part def` | Scaffold | Every step, as the subject of requirements and verification |
| `SystemContext` | `part def` owning the system of interest and its external entities | Scaffold | Stakeholder needs |
| `ExternalEntity` | `part def` | Scaffold, stakeholder needs | Stakeholder needs, logical architecture |
| `SystemElement`, `Subsystem`, `Component` | `part def` | Logical architecture | Allocation |
| `InterfacePort` | `port def` | Logical architecture | Logical architecture |
| `SystemInterface` | `interface def` | Logical architecture | Allocation, verification |
| `Function` | `action def` | Functional behavior | Allocation |
| `OperatingStates` | `state def` | State-based behavior | Verification |
| `FunctionAllocation` | `allocation def` from a function to a system element | Allocation | Verification |
| `StakeholderNeed` | `concern def` | Stakeholder needs | System requirements |
| `SystemRequirement` | `requirement def` | System requirements, breakdown | Every later step |
| `SystemVerification` | `verification def` | Verification definition | None |

## Process step catalog

Each step lists its purpose, the ISO/IEC/IEEE 15288 technical process it belongs to, its inputs and outputs, its entry and exit criteria as conditions a shape checks over the derived graph, its technique and the SysML v2 constructs it uses, and the intent Weft ships that serves it. An entry criterion holds when its shape selects at least one focus node. An exit criterion holds when its shape selects at least one focus node and reports no result (decision 0018, Process model). "System requirement" in a criterion means a requirement usage, selected by metaclass, that the profile counts as a thread requirement and that is not a concern; a model that no scaffold wrote is therefore covered.

The worked example after each step is one model, split by package. Later packages import earlier ones.

### 1. Stakeholder needs definition

- Purpose: record who has a stake in the system and what each needs, before any system requirement is written.
- 15288 process: stakeholder needs and requirements definition.
- Inputs: the system context, a part definition specializing `SystemContext` that owns the system of interest and its external entities.
- Outputs: concern usages typed by a specialization of `StakeholderNeed`.
- Entry criterion: at least one part definition specializes `SystemContext`.
- Exit criteria: at least one concern usage exists; every concern usage has a declared short name, documentation text, a `stakeholder` parameter, and a `subject`.
- Technique: a concern usage per need, with the need in a `doc` comment as the stakeholder would state it, a `stakeholder` typed by an external entity of the context, and the context as `subject`. The template writes the context; the step adds the entities and the needs.
- Intent: none.

The default template writes the system and its context. Its example value for the system's name is `Heater`, so the template file below is valid textual notation as written, and `scaffold` replaces `Heater` with the name it is given.

```sysml
package Heater {
	private import MbseReference::Architecture::*;

	@MbseReference::ScaffoldRecord { template = "system"; version = "0.1.0"; }

	part def HeaterSystem :> SystemOfInterest;
	part def Occupant :> ExternalEntity;

	part def HeaterContext :> SystemContext {
		part :>> system : HeaterSystem;
		part occupant : Occupant :> externals;
	}
}
```

### 2. System requirements definition

- Purpose: state what the system shall do, as requirements a verification can decide, each traced to the stakeholder needs it serves.
- 15288 process: system requirements definition.
- Inputs: the stakeholder needs.
- Outputs: requirement usages, typed by a specialization of `SystemRequirement` when the model was scaffolded.
- Entry criterion: at least one concern usage exists.
- Exit criteria: at least one system requirement exists; every system requirement has a declared short name, documentation text, and a `subject`; every system requirement that no other requirement owns is the `#derive` end of a derivation connection whose `#original` end is a concern usage.
- Technique: a requirement usage per obligation, with one "shall" statement in its `doc`, the system of interest as `subject`, and a `#derivation connection` from the need it serves (the standard library's `RequirementDerivation`).
- Intent: none.

### 3. Requirements breakdown

- Purpose: decompose each system requirement until every leaf is a requirement one verification can decide.
- 15288 process: system requirements definition.
- Inputs: the system requirements.
- Outputs: subrequirements and derived requirements.
- Entry criterion: at least one system requirement exists.
- Exit criteria: every system requirement owns at least one requirement usage, or is the `#original` end of a derivation connection to another requirement, or has a verification method (the standard library's `VerificationMethod`, which the profile's `RequirementVerificationMethodShape` reads); every owned requirement has a declared short name and documentation text.
- Technique: a nested requirement usage for a part of the parent's content, and a derivation connection for a requirement that follows from the parent and is not part of it. The guide topic states when each applies.
- Intent: none.

```sysml
package HeaterRequirements {
	private import MbseReference::Architecture::*;
	private import RequirementDerivation::*;
	private import Heater::*;

	concern <'STK-001'> comfort : StakeholderNeed {
		doc /* An occupant wants the room to stay warm without adjusting the heater. */
		subject context : HeaterContext;
		stakeholder occupant : Occupant;
	}

	requirement <'SYS-001'> holdTemperature : SystemRequirement {
		doc /* The heater shall hold the room within 1 K of the setpoint. */
		subject heater : HeaterSystem;

		requirement <'SYS-001.1'> senseTemperature : SystemRequirement {
			doc /* The heater shall measure the room temperature at least once per second. */
		}
		requirement <'SYS-001.2'> limitOvershoot : SystemRequirement {
			doc /* The heater shall not exceed the setpoint by more than 1 K. */
		}
	}

	#derivation connection {
		end #original ::> comfort;
		end #derive ::> holdTemperature;
	}
}
```

### 4. Logical architecture and interface definition

- Purpose: divide the system of interest into subsystems and components, and define every interface between them as a port definition and an interface definition.
- 15288 process: system architecture definition.
- Inputs: the system requirements and the system of interest.
- Outputs: part definitions specializing `Subsystem` or `Component`, port definitions specializing `InterfacePort`, interface definitions specializing `SystemInterface`, and interface usages that connect the parts.
- Entry criteria: at least one system requirement exists; at least one part definition specializes `SystemOfInterest`.
- Exit criteria: a specialization of `SystemOfInterest` owns at least one part usage typed by a specialization of `Subsystem` or `Component`; every port usage of those parts is typed by a specialization of `InterfacePort` or its conjugate; every interface definition specializing `SystemInterface` has two ends; every part usage typed by a subsystem is connected to another part by at least one interface usage.
- Technique: a `port def` with directed item features (`out item`), its conjugate (`~`) on the receiving side, an `interface def` whose `end`s are typed by the port definitions, and an `interface ... connect a.p to b.q` usage inside the system of interest.
- Intent: none shipped. The interface change impact intent of [docs/plans/intent-examples.md](intent-examples.md) is a candidate.

```sysml
package HeaterArchitecture {
	private import MbseReference::Architecture::*;
	private import Heater::*;

	item def Command;

	port def CommandPort :> InterfacePort {
		out item command : Command;
	}

	interface def CommandLink :> SystemInterface {
		end supplier : CommandPort;
		end consumer : ~CommandPort;
	}

	part def Controller :> Subsystem {
		port commandOut : CommandPort;
	}

	part def HeatingElement :> Subsystem {
		port commandIn : ~CommandPort;
	}

	part def HeaterAssembly :> HeaterSystem {
		part controller : Controller;
		part element : HeatingElement;
		interface : CommandLink connect controller.commandOut to element.commandIn;
	}
}
```

`SystemInterface` declares no ends, because an end typed by `InterfacePort` cannot be redefined by an end typed by a conjugated port definition: the toolkit reports `validateAssociationEndTypes` for that redefinition. The exit criterion checks the ends instead.

### 5. Functional behavior definition

- Purpose: state what the system does as functions, ordered and connected by the items that flow between them.
- 15288 process: system architecture definition.
- Inputs: the system requirements.
- Outputs: action definitions specializing `Function`, with `in` and `out` parameters, successions, and flows.
- Entry criterion: at least one system requirement exists.
- Exit criteria: at least one action definition specializes `Function`; in every such definition that owns action usages, every action usage but one is the target of a succession, and every `in` parameter of an owned action usage is the target of a flow.
- Technique: an `action def` per function with parameters typed by item definitions, `first a then b;` successions for order, and `flow a.x to b.y;` for the items that pass between actions.
- Intent: none.

```sysml
package HeaterBehavior {
	private import ScalarValues::Real;
	private import MbseReference::Architecture::*;
	private import HeaterArchitecture::*;

	item def Measurement { attribute kelvin : Real; }

	action def Sense :> Function { out measured : Measurement; }
	action def Control :> Function { in measured : Measurement; out command : Command; }
	action def Heat :> Function { in command : Command; }

	action def HoldTemperature :> Function {
		action sense : Sense;
		action control : Control;
		action heat : Heat;
		first sense then control;
		first control then heat;
		flow sense.measured to control.measured;
		flow control.command to heat.command;
	}
}
```

### 6. State-based behavior definition

- Purpose: state the modes the system is in and the events that change them, for a system whose behavior depends on its mode.
- 15288 process: system architecture definition.
- Inputs: the system requirements.
- Outputs: state definitions specializing `OperatingStates`.
- Entry criterion: at least one system requirement exists.
- Exit criteria: every state definition specializing `OperatingStates` has an entry transition; every state it owns is the target of a transition; every transition that is not the entry transition accepts an item definition.
- Technique: a `state def` with `entry; then s;`, one `state` per mode, and `transition first a accept E then b;` per event; a specialization of the system of interest exhibits it with `exhibit state`. A system without modes removes the step from its process (Tailoring).
- Intent: none.

```sysml
package HeaterModes {
	private import MbseReference::Architecture::*;

	item def TurnOn;
	item def TurnOff;

	state def HeaterStates :> OperatingStates {
		entry; then off;
		state off;
		state heating;
		transition first off accept TurnOn then heating;
		transition first heating accept TurnOff then off;
	}
}
```

### 7. Function allocation

- Purpose: assign each function to the system element that performs it, so every function has a performer and every element a purpose.
- 15288 process: system architecture definition.
- Inputs: the functions and the system elements.
- Outputs: allocation usages typed by `FunctionAllocation`, and a part usage of the system of interest that performs the top function and exhibits the states.
- Entry criteria: at least one action definition specializes `Function`; at least one part definition specializes `Subsystem` or `Component`.
- Exit criteria: every action usage typed by a specialization of `Function` that owns no action usage, within a performed action, is the `function` end of an allocation typed by `FunctionAllocation`; every such allocation's `performer` end is a part usage typed by a specialization of `SystemElement`.
- Technique: a part usage of the system of interest with `perform action` and `exhibit state`, and `allocation x : FunctionAllocation allocate f to p;` per leaf function.
- Intent: none.

```sysml
package HeaterAllocation {
	private import MbseReference::Architecture::*;
	private import HeaterArchitecture::*;
	private import HeaterBehavior::*;
	private import HeaterModes::*;

	part heater : HeaterAssembly {
		perform action holdTemperature : HoldTemperature;
		exhibit state states : HeaterStates;
	}

	allocation controlOnController : FunctionAllocation
		allocate heater.holdTemperature.control to heater.controller;
}
```

### 8. Verification definition

- Purpose: state how each leaf requirement will be shown to hold, before the system is built.
- 15288 process: verification.
- Inputs: the system requirements.
- Outputs: verification definitions specializing `SystemVerification`, each with a verification method, a subject, and an objective that verifies requirements.
- Entry criterion: at least one system requirement exists.
- Exit criteria: the profile's `RequirementVerificationMethodShape` and `RequirementVerificationCaseShape` report no result; every verification definition specializing `SystemVerification` has a `subject` typed by a specialization of `SystemElement`. The step names the profile's two shapes as its criteria rather than restating them.
- Technique: a `verification def` with `@VerificationMethod`, a `subject`, and `objective { verify r; }` for each requirement it decides.
- Intents: the verification task intent (R7.3) and the verification status intent (R7.2), once [zwelz3/weft#40](https://github.com/zwelz3/weft/issues/40) ships them.

```sysml
package HeaterVerification {
	private import MbseReference::Architecture::*;
	private import VerificationCases::*;
	private import HeaterRequirements::*;
	private import HeaterArchitecture::*;

	verification def <'VER-001'> SetpointTest :> SystemVerification {
		@VerificationMethod { kind = VerificationMethodKind::test; }
		subject heater : HeaterAssembly;
		objective {
			verify holdTemperature;
		}
	}
}
```

### Steps the default leaves out

Design definition, system analysis, implementation, integration, transition, validation, operation, maintenance, disposal, and business or mission analysis are not in the default. A project adds the ones it follows as steps of its own process.

### Interaction with the profile's shapes

The profile's thread-requirement shapes select concern usages as well as requirement usages, so a stakeholder need draws the profile's verification method and verification case warnings. The default process verifies system requirements and validates stakeholder needs, and validation is not among its steps. The profile could exempt concern usages that specialize `StakeholderNeed`, or the guide's documentation could state the warnings as expected; the plan leaves the choice to the maintainer.

## Tailoring

A project's process either specializes `TechnicalProcess` or composes steps of its own (0018, choice 10). The example adds a safety step, orders it, and removes state-based behavior by redefining it with multiplicity `[0]`.

```sysml
package HeaterProcess {
	private import MbseReference::Architecture::*;
	private import MbseReference::Process::*;

	action def DefineSafetyRequirements {
		@ProcessStep { technicalProcess = "System requirements definition"; }
		in requirements : SystemRequirement[1..*];
		out safetyRequirements : SystemRequirement[0..*];
	}

	action def HeaterTechnicalProcess :> TechnicalProcess {
		action safety : DefineSafetyRequirements;
		first systemRequirements then safety;
		first safety then verificationDefinition;
		action :>> stateBehavior[0];
	}
}
```

The project's criteria for `DefineSafetyRequirements` are shapes under the project's namespace that name the step's IRI. A project removes a guide shape with `sh:deactivated true` in a policy file of its own and does not edit the guide's shape file.

A project selects its process and templates in its `weft.toml` (0018, choice 11):

```toml
[guide]
process = "HeaterProcess::HeaterTechnicalProcess"
templates = ["modeling/templates/*"]
default-template = "heater-subsystem"
```

## Templates and the scaffold

A template is a directory with a manifest, `template.toml`, and the SysML v2 files it writes. The manifest gives the name, version, summary, files, and parameters, each parameter with the example value the files use.

```toml
name = "system"
version = "0.1.0"
summary = "A system of interest, its context, and one external entity."

[parameter.system]
example = "Heater"
description = "The system's name, used as a package name and as the prefix of its definitions."

[file."model/system.sysml"]
from = "system.sysml"
```

Instantiation replaces each example value where it occurs as a whole name or as the prefix of a name (`Heater`, `HeaterSystem`, `HeaterContext`), so every template file is checked as written. The packaged default template is `system`, whose file is the `Heater` package above.

## Tools

| Tool | Input | Output |
|---|---|---|
| `list_templates` | None | Each template's name, version, summary, parameters with their example values, the files it writes, and whether it is packaged or the project's; the project's default |
| `scaffold` | `{"template"?: string, "parameters": {name: string}}` | `{"written": [path], "record": {"template", "version"}, "configuration": [string]}`; `configuration` lists the `weft.toml` lines the project adds by hand. Refused, with nothing written, when a file exists, a path leaves the project root or passes through a symbolic link, or `check` reports a finding |
| `guide` | `{"topic"?: string}` | Without a topic, the list of topics. With one, `{"topic", "markdown", "related": [topic]}` |
| `reference` | `{"element": string}`, a qualified name in `MbseReference` | `{"qualified_name", "metaclass", "text", "doc", "topic", "specialization": string}`, where `specialization` is a checked example that specializes the element |
| `process_steps` | None | The steps of the selected process in succession order, each with its name, 15288 process, purpose, inputs, outputs, entry and exit criteria (shape IRIs and their text), technique topic, and intents |
| `next_steps` | `{"report": object}`, the output of 0017's `validate` | `{"steps": [{"step", "state": "satisfied" \| "ready" \| "waiting", "failing": [{"shape", "focus_node", "message"}]}], "recommended": [step], "reference_copy": "matches" \| "differs" \| "absent"}` |

Every tool except `scaffold` is declared `readOnlyHint: true`. `scaffold` is declared `readOnlyHint: false`, `destructiveHint: false`, and `idempotentHint: false`.

## Server instructions, prompts, and resources

The server instructions state, in a few sentences, that the guide offers templates, a reference package, guide topics, and a process; that a model starts from one scaffold; that every later edit goes through `weft mcp`'s capture tools, `check`, and `validate`; and that `next_steps` takes the report `validate` returns.

Each guide topic and each process step is also an MCP prompt, whose text is the topic's Markdown. Each topic, reference element, template, and step is also an MCP resource, whose URI uses a scheme of the guide's own and appears in no graph.

## User documentation

Weft's documentation shows a team how to model its own process and supply its own templates. This section outlines it; writing it is follow-on work and not part of the talk.

### Modeling your own process

1. When to tailor the default and when to write a process of your own.
2. A process step as an `action def`: its `ProcessStep` metadata, its `in` and `out` parameters, and the reference definitions or your own definitions that type them.
3. Composing the steps: successions as the usual order, flows for work products, and why a succession is not a gate.
4. Specializing `TechnicalProcess`: adding a step, ordering it, and removing a default step with multiplicity `[0]`.
5. Entry and exit criteria as SHACL shapes under your project's namespace: naming the step, selecting by metaclass or by specialization, keeping a criterion at Warning, and avoiding a vacuous pass.
6. Linking a step to an intent your project offers.
7. Selecting the process with `[guide] process` and checking the result with `process_steps` and `next_steps`.
8. Testing a process: a model in each state for each step, as Weft's corpus does.

### Authoring templates and setting the project default

1. What a template is for: a project's first files, instantiated once, and not a way to edit a model.
2. The template directory: `template.toml`, its parameters and example values, and the files it writes.
3. Writing template files that check as written, specialize reference definitions, write no `library package`, and apply `ScaffoldRecord` to their root package.
4. Versioning a template, and what its version means in a scaffolded model.
5. Selecting templates with `[guide] templates` and making one the default with `[guide] default-template`.
6. Testing a template: instantiating it with its example values and with other values, and checking both.

## Measurement

The measurement follows [zwelz3/weft#127](https://github.com/zwelz3/weft/issues/127). The parameters and the rubric are fixed and committed before the first run.

| Item | Value |
|---|---|
| Model | A model in this repository scaffolded from the default template, at a fixed commit, with the guide's shapes selected |
| Authoring tasks | Add an interface between two subsystems (step 4); add the modes of a system (step 6); refactor a requirement into subrequirements and derived requirements (step 3) |
| Process tasks | From a context and its stakeholder needs, define and break down the system requirements and define their verification (steps 2, 3, and 8); from a model at a stated state, choose and carry out the next step |
| Arm A | `weft mcp` and `weft guide` |
| Arm B | `weft mcp` only |
| Controls | The same language model, agent runtime, prompt, and number of runs in both arms |
| Scores | The exit criteria of each task's steps that hold; `check` findings; a hand rubric of fixed criteria, scored per run |
| Records | The parameters, the rubric, and the scores in the repository; raw transcripts outside it (AGENTS.md rule 15) |

## Optional demonstration row

The row below is for the fallback ladder of [docs/outreach/openmbee-2027-proposal.md](../outreach/openmbee-2027-proposal.md), with that table's columns. No level depends on it, and it is shown after step 4 at any level that runs step 4. The orchestrating session carries it to [zwelz3/weft#86](https://github.com/zwelz3/weft/pull/86).

| Level | Demonstration steps | Outcomes demonstrated | Outcomes presented as design | Measurement arm A | Other abstract claims dropped | Work required |
|---|---|---|---|---|---|---|
| Process (optional) | After step 4, `next_steps` on step 4's `validate` report shows the state of each process step on the captured model: verification definition is ready, with the profile's verification method and verification case shapes failing on SVC-COMQUEUE-013, and the step names the verification task intent that steps 6 to 8 run | None of the four; shown as an incentive for MBSE-driven agentic processes | None | Unchanged | None | `weft guide` with `next_steps`, the default process's criteria shapes, and the guide's shape file selected by the `shapes` patterns of the checkout the capture agent works in |

The stand-in model has no stakeholder needs and no scaffold, so `next_steps` reports stakeholder needs definition as ready and system requirements definition as waiting, and the segment says so. Whether the guide's shape file enters the commits of `fprime-base` and `fprime-capture`, which re-makes the demonstration pair a fourth time, or only the working tree of the live capture, is the maintainer's choice.

## Order of work

1. Decision 0018, proposed.
2. SPEC requirements for the guide, with acceptance criteria.
3. The reference package, the template format, the default template, `scaffold`, and the model in this repository scaffolded from it.
4. The guide topics, `guide`, `reference`, `list_templates`, the server instructions, the prompts, and the resources.
5. The criteria shapes, the `[guide]` table, `process_steps`, and `next_steps`, once `validate` ([zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90)) is built.
6. The step-to-intent links, once zwelz3/weft#40 ships the verification intents.
7. The user documentation.
8. The measurement.

## Acceptance criteria

1. A test drives every tool through the MCP SDK's client in the same process.
2. `scaffold` refuses a target file that exists and writes nothing; a scaffolded project passes `check`.
3. Every packaged template, instantiated with its example values and with other values, passes `check`.
4. `next_steps` gives each default step each of its three states on a model in this repository.
5. Every guide shape has a focus node in the corpus, and every property it requires is producible from textual notation.
6. A project process and a project template selected through `[guide]` are read by `process_steps`, `list_templates`, and `scaffold`.
7. The corpus's copy of the reference package matches the packaged one.
