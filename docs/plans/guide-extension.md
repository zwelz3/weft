# MBSE guide extension

Decision [0019](../decisions/0019-mbse-guide-extension.md), accepted on 2026-12-09, makes the MBSE guide an optional extra of the `weft` package, `weft[guide]`, started with `weft guide` as a second MCP server beside `weft mcp`. The reference package reaches a project's derivation as a packaged source through the start-up option `--guide` of `weft mcp` and `weft report` (choice 5). This plan states the reference package, the catalog of default process steps, the templates and the scaffold, the tools, the user documentation, the measurement, and an optional row for the workshop demonstration. Decision 0019 supersedes this plan where the two differ, and the choice numbers below are its own.

Every SysML v2 block in this plan is valid textual notation. The nine blocks were checked together, as nine units, with `sysmlv2.check` from the bindings built from sysml-toolkit `c8d256b` with the patch series of `toolkit/patches/`, against the standard library at `de1070a`, with no finding. The bindings do not report unused private imports ([zwelz3/weft#125](https://github.com/zwelz3/weft/issues/125)), so the blocks are not verified against `sysmlv2 check --strict`. The worked example names a generic heater; it stands for any system and is not a model Weft ships.

## Reference package

The reference package is abstract and generic. Its definitions carry no feature a project must redefine, so a project specializes one without restating anything. `ScaffoldRecord` is the provenance a scaffold writes (choice 3). `ProcessStep` makes each step self-describing: it names the ISO/IEC/IEEE 15288 technical process the step belongs to, whether the step is that process or a technique within it, the IRIs of its entry and exit criteria shapes, and the intents that serve it (choice 10). The criteria IRIs of the verification step are three guide shapes (choice 15, option c).

```sysml
library package MbseReference {
	doc /* Draft. The reference architecture and process of the MBSE guide (decision 0019). */

	private import ScalarValues::String;

	metadata def ScaffoldRecord {
		doc /* The template a scaffold instantiated, applied to the root package the scaffold wrote. */
		:> annotatedElement : SysML::Package;
		attribute template : String[1];
		attribute version : String[1];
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

		enum def StepKind {
			doc /* A process is an ISO/IEC/IEEE 15288 technical process; a technique is a part of one. */
			process;
			technique;
		}

		metadata def ProcessStep {
			doc /* A step of a technical process, with the criteria shapes and intents that belong to it. */
			:> annotatedElement : SysML::ActionDefinition;
			attribute technicalProcess : String[1];
			attribute kind : StepKind[1];
			attribute entryCriteria : String[0..*];
			attribute exitCriteria : String[0..*];
			attribute intents : String[0..*];
		}

		action def StakeholderNeedsAndRequirementsDefinition {
			@ProcessStep {
				technicalProcess = "Stakeholder needs and requirements definition";
				kind = StepKind::process;
				entryCriteria = "https://example.org/weft/guide/shapes#StakeholderNeedsEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#StakeholderNeedsExit";
			}
			in context : SystemContext;
			out needs : StakeholderNeed[1..*];
		}

		action def SystemRequirementsDefinition {
			@ProcessStep {
				technicalProcess = "System requirements definition";
				kind = StepKind::process;
				entryCriteria = "https://example.org/weft/guide/shapes#SystemRequirementsEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#SystemRequirementsExit";
			}
			in needs : StakeholderNeed[1..*];
			out requirements : SystemRequirement[1..*];
		}

		action def RequirementsBreakdown {
			@ProcessStep {
				technicalProcess = "System requirements definition";
				kind = StepKind::technique;
				entryCriteria = "https://example.org/weft/guide/shapes#RequirementsBreakdownEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#RequirementsBreakdownExit";
			}
			in requirements : SystemRequirement[1..*];
			out subrequirements : SystemRequirement[0..*];
		}

		action def ArchitectureDefinition {
			@ProcessStep {
				technicalProcess = "Architecture definition";
				kind = StepKind::process;
				entryCriteria = "https://example.org/weft/guide/shapes#ArchitectureEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#ArchitectureExit";
			}
			in requirements : SystemRequirement[1..*];
			out elements : SystemElement[1..*];
			out interfaces : SystemInterface[0..*];
		}

		action def FunctionalBehaviorDefinition {
			@ProcessStep {
				technicalProcess = "Architecture definition";
				kind = StepKind::technique;
				entryCriteria = "https://example.org/weft/guide/shapes#FunctionalBehaviorEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#FunctionalBehaviorExit";
			}
			in requirements : SystemRequirement[1..*];
			out functions : Function[1..*];
		}

		action def StateBehaviorDefinition {
			@ProcessStep {
				technicalProcess = "Architecture definition";
				kind = StepKind::technique;
				entryCriteria = "https://example.org/weft/guide/shapes#StateBehaviorEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#StateBehaviorExit";
			}
			in requirements : SystemRequirement[1..*];
			out states : OperatingStates[0..*];
		}

		action def FunctionAllocationDefinition {
			@ProcessStep {
				technicalProcess = "Architecture definition";
				kind = StepKind::technique;
				entryCriteria = "https://example.org/weft/guide/shapes#FunctionAllocationEntry";
				exitCriteria = "https://example.org/weft/guide/shapes#FunctionAllocationExit";
			}
			in functions : Function[1..*];
			in elements : SystemElement[1..*];
			out allocations : FunctionAllocation[1..*];
		}

		action def Verification {
			@ProcessStep {
				technicalProcess = "Verification";
				kind = StepKind::process;
				entryCriteria = "https://example.org/weft/guide/shapes#VerificationEntry";
				exitCriteria = (
					"https://example.org/weft/guide/shapes#VerificationMethodExit",
					"https://example.org/weft/guide/shapes#VerificationCaseExit",
					"https://example.org/weft/guide/shapes#VerificationSubjectExit"
				);
				intents = ("verification-task", "verification-status");
			}
			in requirements : SystemRequirement[1..*];
			out cases : SystemVerification[1..*];
		}

		action def TechnicalProcess {
			action stakeholderNeeds : StakeholderNeedsAndRequirementsDefinition;
			action systemRequirements : SystemRequirementsDefinition;
			action breakdown : RequirementsBreakdown;
			action architecture : ArchitectureDefinition;
			action functionalBehavior : FunctionalBehaviorDefinition;
			action stateBehavior : StateBehaviorDefinition;
			action functionAllocation : FunctionAllocationDefinition;
			action verificationDefinition : Verification;

			first stakeholderNeeds then systemRequirements;
			first systemRequirements then breakdown;
			first breakdown then architecture;
			first breakdown then functionalBehavior;
			first breakdown then stateBehavior;
			first architecture then functionAllocation;
			first functionalBehavior then functionAllocation;
			first functionAllocation then verificationDefinition;

			flow stakeholderNeeds.needs to systemRequirements.needs;
			flow functionalBehavior.functions to functionAllocation.functions;
			flow architecture.elements to functionAllocation.elements;
		}
	}
}
```

`allocation`, `verification`, `decide`, `entry`, and `exit` are keywords of the textual notation, so the usages and features above and in the examples below avoid them as names.

### Reference architecture elements

| Element | Construct | Produced by step | Read by step |
|---|---|---|---|
| `SystemOfInterest` | `part def` | Scaffold | Every step, as the subject of requirements and verification |
| `SystemContext` | `part def` owning the system of interest and its external entities | Scaffold | Stakeholder needs and requirements definition |
| `ExternalEntity` | `part def` | Scaffold, stakeholder needs and requirements definition | Stakeholder needs and requirements definition, architecture definition |
| `SystemElement`, `Subsystem`, `Component` | `part def` | Architecture definition | Function allocation |
| `InterfacePort` | `port def` | Architecture definition | Architecture definition |
| `SystemInterface` | `interface def` | Architecture definition | Function allocation, verification |
| `Function` | `action def` | Functional behavior definition | Function allocation |
| `OperatingStates` | `state def` | State-based behavior definition | Verification |
| `FunctionAllocation` | `allocation def` from a function to a system element | Function allocation | Verification |
| `StakeholderNeed` | `concern def` | Stakeholder needs and requirements definition | System requirements definition |
| `SystemRequirement` | `requirement def` | System requirements definition, requirements breakdown | Every later step |
| `SystemVerification` | `verification def` | Verification | None |

## Process step catalog

Each step lists its purpose, its 15288 process and kind, its inputs and outputs, its entry and exit criteria as conditions a shape checks over the derived graph, its technique and the SysML v2 constructs it uses, and the intent Weft ships that serves it. An entry criterion holds when its shape selects at least one focus node. An exit criterion holds when its shape selects at least one focus node and no result is attributed to it (decision 0019, What next).

Every criterion selects work products by specialization of their reference definition (choice 11). "System requirement" means a requirement usage typed by a specialization of `SystemRequirement`, "stakeholder need" a concern usage typed by a specialization of `StakeholderNeed`, and likewise for each reference definition. A model that no scaffold wrote takes part by declaring those specializations. A criterion that tests for a subject reads the requirement's `SubjectMembership`, because `tk:subjectParameter` names the requirement itself when it has no subject ([zwelz3/weft#135](https://github.com/zwelz3/weft/issues/135)).

The worked example after each step is one model, split by package. Later packages import earlier ones.

### 1. Stakeholder needs and requirements definition

- Purpose: record who has a stake in the system and what each needs, before any system requirement is written.
- 15288 process and kind: stakeholder needs and requirements definition; the whole process, limited to what a model records.
- Inputs: the system context, a part definition specializing `SystemContext` that owns the system of interest and its external entities.
- Outputs: stakeholder needs.
- Entry criterion (`StakeholderNeedsEntry`): at least one part definition specializes `SystemContext`.
- Exit criterion (`StakeholderNeedsExit`): every stakeholder need has a declared short name, documentation text, a `stakeholder` parameter, and a subject; at least one exists.
- Technique: a concern usage per need, with the need in a `doc` comment as the stakeholder would state it, a `stakeholder` typed by an external entity of the context, and the context as `subject`. The template writes the context; the step adds the entities and the needs.
- Intent: none.

The default template writes the system and its context. Its example value for the system's name is `Heater`, so the template file below is valid textual notation as written. `scaffold` with `system = "Pump"` writes `package Pump`, `PumpSystem`, and `PumpContext`, and leaves `Occupant`, which does not begin with the example value (choice 7).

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
- 15288 process and kind: system requirements definition; the whole process.
- Inputs: the stakeholder needs.
- Outputs: system requirements.
- Entry criterion (`SystemRequirementsEntry`): at least one stakeholder need exists.
- Exit criterion (`SystemRequirementsExit`): every system requirement has a declared short name, documentation text, and a subject; every system requirement that no other requirement owns is the `#derive` end of a derivation connection whose `#original` end is a stakeholder need; at least one exists.
- Technique: a requirement usage per obligation, with one "shall" statement in its `doc`, the system of interest as `subject`, and a `#derivation connection` from the need it serves (the standard library's `RequirementDerivation`).
- Intent: none.

### 3. Requirements breakdown

- Purpose: decompose each system requirement until every leaf is a requirement one verification can decide.
- 15288 process and kind: a technique within system requirements definition.
- Inputs: the system requirements.
- Outputs: subrequirements and derived requirements.
- Entry criterion (`RequirementsBreakdownEntry`): at least one system requirement exists.
- Exit criterion (`RequirementsBreakdownExit`): every system requirement owns at least one system requirement, or is the `#original` end of a derivation connection to another system requirement, or has a verification method (the standard library's `VerificationMethod`); every owned system requirement has a declared short name, documentation text, and its own subject.
- Technique: a nested requirement usage for a part of the parent's content, with the subject restated, and a derivation connection for a requirement that follows from the parent and is not part of it. The guide topic states when each applies.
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
			subject heater : HeaterSystem;
		}
		requirement <'SYS-001.2'> limitOvershoot : SystemRequirement {
			doc /* The heater shall not exceed the setpoint by more than 1 K. */
			subject heater : HeaterSystem;
		}
	}

	#derivation connection {
		end #original ::> comfort;
		end #derive ::> holdTemperature;
	}
}
```

Under the profile's shapes, `STK-001` is a thread requirement and draws the profile's verification method and verification case warnings. The guide expects them: the verification step's exit criteria select system requirements only, so the warnings on stakeholder needs do not hold the step back (decision 0019, choice 15).

### 4. Architecture definition (structure and interfaces)

- Purpose: divide the system of interest into subsystems and components, and define every interface between them as a port definition and an interface definition.
- 15288 process and kind: architecture definition; the process, for the system's structure and interfaces.
- Inputs: the system requirements and the system of interest.
- Outputs: part definitions specializing `Subsystem` or `Component`, port definitions specializing `InterfacePort`, interface definitions specializing `SystemInterface`, and interface usages that connect the parts.
- Entry criterion (`ArchitectureEntry`): at least one system requirement exists and at least one part definition specializes `SystemOfInterest`.
- Exit criterion (`ArchitectureExit`): a specialization of `SystemOfInterest` owns at least one part usage typed by a specialization of `Subsystem` or `Component`; every port usage of those parts is typed by a specialization of `InterfacePort` or its conjugate; every interface definition specializing `SystemInterface` has two ends; every part usage typed by a subsystem is connected to another part by at least one interface usage typed by a specialization of `SystemInterface`.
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
- 15288 process and kind: a technique within architecture definition.
- Inputs: the system requirements.
- Outputs: action definitions specializing `Function`, with `in` and `out` parameters, successions, and flows.
- Entry criterion (`FunctionalBehaviorEntry`): at least one system requirement exists.
- Exit criterion (`FunctionalBehaviorExit`): in every action definition specializing `Function` that owns action usages, every action usage but one is the target of a succession, and every `in` parameter of an owned action usage is the target of a flow; at least one action definition specializes `Function`.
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
- 15288 process and kind: a technique within architecture definition.
- Inputs: the system requirements.
- Outputs: state definitions specializing `OperatingStates`.
- Entry criterion (`StateBehaviorEntry`): at least one system requirement exists.
- Exit criterion (`StateBehaviorExit`): every state definition specializing `OperatingStates` has an entry transition, every state it owns is the target of a transition, and every transition that is not the entry transition accepts an item definition; at least one such state definition exists.
- Technique: a `state def` with `entry; then s;`, one `state` per mode, and `transition first a accept E then b;` per event; a part usage of the system of interest exhibits it with `exhibit state`. A system without modes removes the step from its process (Tailoring).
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
- 15288 process and kind: a technique within architecture definition.
- Inputs: the functions and the system elements.
- Outputs: allocation usages typed by `FunctionAllocation`, and a part usage of the system of interest that performs the top function and exhibits the states.
- Entry criterion (`FunctionAllocationEntry`): at least one action definition specializes `Function` and at least one part definition specializes `Subsystem` or `Component`.
- Exit criterion (`FunctionAllocationExit`): every action usage typed by a specialization of `Function` that owns no action usage, within a performed action, is the `function` end of an allocation typed by `FunctionAllocation`, whose `performer` end is a part usage typed by a specialization of `SystemElement`; at least one such allocation exists.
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

### 8. Verification

- Purpose: state in the model how each leaf system requirement will be shown to hold, before the system is built.
- 15288 process and kind: verification; the process, limited to the verification definitions a model holds before implementation.
- Inputs: the system requirements.
- Outputs: verification definitions specializing `SystemVerification`, each with a verification method, a subject, and an objective that verifies requirements.
- Entry criterion (`VerificationEntry`): at least one system requirement exists.
- Exit criteria (choice 15, option c):
  - `VerificationMethodExit` and `VerificationCaseExit`, which state the conditions of the profile's `RequirementVerificationMethodShape` and `RequirementVerificationCaseShape` over system requirements only, with IRI-named property shapes;
  - `VerificationSubjectExit`: every verification definition specializing `SystemVerification` has a subject typed by a specialization of `SystemElement`, and at least one exists.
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

## Criteria and recommendations

The guide's shape file, `weft/guide/shapes/guide.ttl` in the package, holds every shape under `https://example.org/weft/guide/shapes#`. Each node shape and each property shape is named by an IRI, so every result names the shape that produced it, and every message names the reference element the shape concerns.

| Kind | Shapes | Named by a step | Deactivation |
|---|---|---|---|
| Entry criteria | `StakeholderNeedsEntry`, `SystemRequirementsEntry`, `RequirementsBreakdownEntry`, `ArchitectureEntry`, `FunctionalBehaviorEntry`, `StateBehaviorEntry`, `FunctionAllocationEntry`, `VerificationEntry` | Yes | Drops the criterion from its step (choice 13) |
| Exit criteria | The eight `...Exit` shapes of the catalog, `VerificationMethodExit`, `VerificationCaseExit`, and `VerificationSubjectExit` | Yes | Drops the criterion from its step (choice 13) |
| Recommendations | `ScaffoldRecordValues` (a `ScaffoldRecord` gives both values), `SubsystemHasPort` (every subsystem part definition owns at least one port usage), `InterfaceDefinitionUsed` (every interface definition specializing `SystemInterface` types at least one interface usage), `FunctionPerformed` (every function is performed or is a step of a performed function) | No | Removes the recommendation |

An entry criterion is a node shape with a target and no constraint, so its focus-node count is the whole test. Every node a guide shape targets stops counting as untargeted in a `validate` whose policy selects the shapes (decision 0019, Consequences). `next_steps` adds the criteria to its own validation whether or not the policy selects them.

## Tailoring

A project's process either specializes `TechnicalProcess` or composes steps of its own (choice 16). The example adds a safety technique with its own criteria under the project's namespace, orders it, and removes state-based behavior by redefining it with multiplicity `[0]`.

```sysml
package HeaterProcess {
	private import MbseReference::Architecture::*;
	private import MbseReference::Process::*;

	action def SafetyRequirementsDefinition {
		@ProcessStep {
			technicalProcess = "System requirements definition";
			kind = StepKind::technique;
			entryCriteria = "https://example.org/heater/shapes#SafetyRequirementsEntry";
			exitCriteria = "https://example.org/heater/shapes#SafetyRequirementsExit";
		}
		in requirements : SystemRequirement[1..*];
		out safetyRequirements : SystemRequirement[0..*];
	}

	action def HeaterTechnicalProcess :> TechnicalProcess {
		action safety : SafetyRequirementsDefinition;
		first systemRequirements then safety;
		first safety then verificationDefinition;
		action :>> stateBehavior[0];
	}
}
```

The criteria of `SafetyRequirementsDefinition` are shapes under the project's namespace, in a policy file the project's `shapes` patterns select. A project removes a guide recommendation with `sh:deactivated true` in a policy file of its own and does not edit the guide's shape file.

A project selects its process and templates in `weft-guide.toml`, beside `weft.toml` (choice 17):

```toml
process = "HeaterProcess::HeaterTechnicalProcess"
templates = ["modeling/templates/*"]
default-template = "heater-subsystem"
```

## Templates and the scaffold

A template is a directory with a manifest, `template.toml`, and the SysML v2 files it writes. The manifest gives the name, version, summary, root package, files, and parameters, each parameter with the example value the files use.

```toml
name = "system"
version = "0.1.0"
summary = "A system of interest, its context, and one external entity."
root-package = "Heater"

[parameter.system]
example = "Heater"
description = "The system's name, used as the root package's name and as the prefix of its definitions."

[file."model/system.sysml"]
from = "system.sysml"
```

Instantiation replaces an example value in every name that equals it or begins with it followed by an upper-case letter, a digit, or an underscore, and in no comment, documentation, string, or quoted name (choice 7). The packaged default template is `system`, whose file is the `Heater` package above.

A scaffold of the default template writes, under the project root:

- `model/system.sysml`, the instantiated template;
- `mbse/policy/guide-shapes.ttl`, the copy of the guide's shape file (choice 8), unless a file with the packaged shape file's bytes is already there.

It writes no copy of the reference package. Its `configuration` output lists the start-up option `--guide` for `weft mcp` and `weft report`, the `shapes` pattern `mbse/policy/*.ttl`, and a source pattern for each written file that the service's `--sources` patterns do not select (for example `model/*.sysml`).

## Tools

| Tool | Input | Output |
|---|---|---|
| `list_templates` | None | Each template's name, version, summary, root package, parameters with their example values, the files it writes, and whether it is packaged or the project's; the project's default |
| `scaffold` | `{"template"?: string, "parameters": {name: string}}` | `{"written": [path], "kept": [path], "record": {"template", "version"}, "configuration": [string]}`. `kept` lists a shape file already present with the packaged bytes. Refused, with nothing written, when the template's root package exists among the sources, a file to write exists, a path leaves the project root or passes through a symbolic link, a file at the shape file's path has other bytes, or `check` reports a finding |
| `guide` | `{"topic"?: string}` | Without a topic, the list of topics. With one, `{"topic", "markdown", "related": [topic]}` |
| `reference` | `{"element": string}`, a qualified name in `MbseReference` | `{"qualified_name", "metaclass", "text", "doc", "topic", "specialization": string}`, where `specialization` is a checked example that specializes the element, which a model that no scaffold wrote copies to take part in the criteria |
| `process_steps` | `{"ref"?: string}` | The steps of the selected process in succession order, each with its name, 15288 process, kind, purpose, inputs, outputs, entry and exit criteria (shape IRIs and their messages), technique topic, and intents |
| `next_steps` | `{"ref"?: string}`, a recorded ref; without it, the working tree | `{"ref": string \| null, "commit": string \| null, "steps": [{"step", "state": "satisfied" \| "ready" \| "waiting", "failing": [{"shape": string, "focus_node": string \| null, "path": string \| null, "message": string}], "deactivated": [string]}], "recommended": [step], "unattributed": [result]}`. `unattributed` lists the results whose `shape` is `null` or belongs to no criterion. Refused when a criterion's shape owns a blank property shape |

Every tool except `scaffold` is declared `readOnlyHint: true`. `scaffold` is declared `readOnlyHint: false`, `destructiveHint: false`, and `idempotentHint: false`.

## Server instructions, prompts, and resources

The server instructions state, in a few sentences, that the guide offers templates, a reference package, guide topics, and a process; that a model starts from one scaffold; that every later edit goes through `weft mcp`'s capture tools, `check`, and `validate`; and that `next_steps` states the steps ready to work on.

Each guide topic and each process step is also an MCP prompt, whose text is the topic's Markdown. Each topic, reference element, template, and step is also an MCP resource, under the `weft-guide:` scheme (choice 2), such as `weft-guide:topic/requirements-breakdown` and `weft-guide:reference/MbseReference::Architecture::SystemOfInterest`. No resource URI appears in any graph.

## User documentation

Weft's documentation shows a team how to model its own process and supply its own templates. This section outlines it; writing it is follow-on work and not part of the talk.

### Modeling your own process

1. When to tailor the default and when to write a process of your own.
2. A process step as an `action def`: its `ProcessStep` metadata (15288 process, kind, criteria, intents), its `in` and `out` parameters, and the reference definitions or your own definitions that type them.
3. Composing the steps: successions as the usual order, flows for work products, and why a succession is not a gate.
4. Specializing `TechnicalProcess`: adding a step, ordering it, and removing a default step with multiplicity `[0]`.
5. Entry and exit criteria as SHACL shapes under your project's namespace: naming every node and property shape by an IRI, selecting by specialization of a reference definition, keeping a criterion at Warning, avoiding a vacuous pass, and reading a subject through `SubjectMembership`.
6. Naming criteria from the step, and why a shape does not name a step: a step's IRI is minted from its `elementId`, which moves when its file is renamed or moved (decision 0014).
7. Deactivating a guide shape, and what deactivating a criterion does to its step.
8. Linking a step to an intent your project offers.
9. Selecting the process in `weft-guide.toml` and checking the result with `process_steps` and `next_steps`.
10. Testing a process: a model in each state for each step, as Weft's corpus does.

### Authoring templates and setting the project default

1. What a template is for: a project's first files, injected once, and not a way to edit a model.
2. The template directory: `template.toml`, its root package, its parameters and example values, and the files it writes.
3. Choosing example values the substitution rule replaces exactly, and keeping them out of names that must not change.
4. Writing template files that check as written, specialize reference definitions, write no `library package`, and apply `ScaffoldRecord` with both values to their root package.
5. Placing files where the project's `--sources` patterns select them, and starting `weft mcp` and `weft report` with `--guide`.
6. Versioning a template, and what its version means in a scaffolded model.
7. Selecting templates in `weft-guide.toml` and making one the default with `default-template`.
8. Testing a template: instantiating it with its example values and with other values, and checking both.

## Measurement

The measurement follows [zwelz3/weft#127](https://github.com/zwelz3/weft/issues/127). The parameters and the rubric are fixed and committed before the first run.

| Item | Value |
|---|---|
| Model | A model in this repository scaffolded from the default template, at a fixed commit |
| Authoring tasks | Add an interface between two subsystems (step 4); add the modes of a system (step 6); refactor a requirement into subrequirements and derived requirements (step 3) |
| Process tasks | From a context and its stakeholder needs, define and break down the system requirements and define their verification (steps 2, 3, and 8); from a model at a stated state, choose and carry out the next step |
| Arm A | `weft mcp` and `weft guide`, with the guide's shape file selected by the model's `shapes` patterns |
| Arm B | `weft mcp` only, on the same model with the guide's shape file not selected, so `validate` gives arm B no guide recommendation |
| Controls | The same language model, agent runtime, prompt, and number of runs in both arms |
| Scores | Computed after the runs on every result of both arms: the exit criteria of each task's steps that hold, by `next_steps`; `check` findings; a hand rubric of fixed criteria, scored per run |
| Records | The parameters, the rubric, and the scores in the repository; raw transcripts outside it (AGENTS.md rule 15) |

## Optional demonstration row

The row below is for the fallback ladder of [docs/outreach/openmbee-2027-proposal.md](../outreach/openmbee-2027-proposal.md), with that table's columns. No level depends on it. The orchestrating session carries it to [zwelz3/weft#86](https://github.com/zwelz3/weft/pull/86).

| Level | Demonstration steps | Outcomes demonstrated | Outcomes presented as design | Measurement arm A | Other abstract claims dropped | Work required |
|---|---|---|---|---|---|---|
| Process (optional) | After step 4, on the working tree of the live capture: one edit types SVC-COMQUEUE-013 by `SystemRequirement`, and `next_steps` shows each step's state. Verification is ready, with its exit criteria failing on SVC-COMQUEUE-013, and the step names the verification task intent that steps 6 to 8 run. The edit is then discarded | None of the four; shown as an incentive for MBSE-driven agentic processes | None | Unchanged | None | `weft guide` with `next_steps` and the default process's criteria shapes; `weft guide` on the live checkout, which derives with the packaged reference package (choice 5) |

The row leaves the thesis demonstration's output unchanged. `next_steps` adds the criteria shapes to its own validation, so the checkout's policy does not select the guide's shapes, and step 4's `validate` report is the same with the row as without it. The row's edit comes after step 4's report and diff and is discarded before step 5, so the captured ref and step 5's gap query are unchanged.

On the stand-in model, stakeholder needs and requirements definition is waiting, because no part definition specializes `SystemContext`. System requirements definition is waiting, because the model has no stakeholder need. Every other step whose entry criterion needs a specialization the model does not declare is waiting as well, and the segment says so.

The reference package reaches the row through `weft guide`, which always derives with the packaged reference package. The demonstration's `weft mcp` keeps its start-up options without `--guide`, so step 4's report and the commits of `fprime-base` and `fprime-capture` are unchanged. The row's edit is made in the working tree and read only by `next_steps`, because `weft mcp`'s `check` does not resolve `SystemRequirement` without `--guide`, and the edit is discarded before step 5. The verification step's exit criteria on SVC-COMQUEUE-013 are the guide's shapes (choice 15).

## Order of work

1. Decision 0019, accepted on 2026-12-09.
2. SPEC requirements for the guide, with acceptance criteria.
3. The reference package, `--guide` on `weft mcp` and `weft report`, the template format, the default template, `scaffold`, and the model in this repository scaffolded from it.
4. The guide topics, `guide`, `reference`, `list_templates`, the server instructions, the prompts, and the resources.
5. The criteria and recommendation shapes, `weft-guide.toml`, `process_steps`, and `next_steps`, once `validate` ([zwelz3/weft#90](https://github.com/zwelz3/weft/issues/90), built by #130) is on `main`.
6. The verification intents in the verification step, once zwelz3/weft#40 ships them.
7. The user documentation.
8. The measurement.

## Acceptance criteria

1. A test drives every tool through the MCP SDK's client in the same process.
2. `scaffold` refuses a template whose root package exists and a target file that exists, and writes nothing; a scaffolded project passes `check`.
3. Every packaged template, instantiated with its example values and with other values, passes `check`, and no name that does not begin with an example value changes.
4. `next_steps` gives each default step each of its three states on a model in this repository, drops a deactivated criterion, lists a result with `shape: null` as unattributed, and refuses a criterion whose shape owns a blank property shape.
5. Every guide shape has a focus node in the corpus, every property it requires is producible from textual notation, and every node and property shape is named by an IRI.
6. A project process and a project template selected through `weft-guide.toml` are read by `process_steps`, `list_templates`, and `scaffold`.
7. The corpus is derived with `--guide`, holds no copy of the reference package, and `apply_transformation` refuses an edit to the packaged reference package.
