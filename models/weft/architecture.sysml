package WeftArchitecture {
	private import WeftProfile::*;

	item def ModelSources {
		doc /* The `.sysml` and `.kerml` files a project's source patterns select, read from the working tree or from a commit. */
	}
	item def ProjectConfiguration {
		doc /* What `weft.configuration.read_configuration` reads from a project's `weft.toml` and the configuration of each library package. */
	}
	item def ToolkitJson {
		doc /* sysml-toolkit's full interchange JSON for the sources, one object per element. */
	}
	item def ClaimVerdicts {
		doc /* The verdict sysml-toolkit's `verify` gives each `satisfy` usage. */
	}
	item def LibraryNames {
		doc /* The qualified and the short name of each feature of the standard library that an expression of the sources references, a unit among them. The normative graph holds no element of that library. */
	}
	item def NormativeGraph {
		doc /* The model's content as RDF (`docs/graph-contract.md`, Normative graph). */
	}
	item def ProjectionGraph {
		doc /* The normative graph restated in the thread's vocabulary (`docs/graph-contract.md`, Projection vocabulary). */
	}
	item def ReportGraph {
		doc /* The terms a report or an intent reads over the projection (decision 0016). */
	}
	item def ContentGraph {
		doc /* The documentation text, the feature values, a quantity among them as a number with a reference to its unit or the factors of the unit, and the project's own metadata of the model's elements, which only an intent that asks for element content reads (`docs/graph-contract.md`, Content graph). */
	}
	item def StandardLibrary {
		doc /* The `sysml.library` directory of SysML-v2-Release, which a derivation resolves the model against and which gives the units their names. `weft library install` checks it out at the commit the package pins. */
	}
	item def IntentDefinition {
		doc /* An intent's `intent.toml`, its shape graph, and its queries (decision 0010). An intent Weft ships is read from the installed package. A project's own intent is read from the working tree, from the directory that the `intents` key of `weft.toml` names, and states the version of the graph contract it was written against. */
	}
	item def IssueSnapshot {
		doc /* A file that holds the state of the issues of one issue system, the status the system gives each issue when it states one, the time the file was synchronized, the base of the issues' IRIs, and, when a scope line states them, the key prefixes the file covers (`docs/graph-contract.md`, Issue snapshots). */
	}
	item def SourceGraph {
		doc /* The graph an adapter gives for one source outside the model (`docs/graph-contract.md`, Adapters). */
	}
	item def HolonDataset {
		doc /* The model holon, the version holons, and the source holons in one holonic dataset (`docs/graph-contract.md`, Holons). */
	}
	item def VersionHolonDataset {
		doc /* One version holon in a holonic dataset of its own, with the policy boundary and no model holon or source holon (`weft.holons.build_version_holon`). */
	}
	item def ValidationReport {
		doc /* The result of membrane validation of one version holon against the project's policy shapes. */
	}
	item def ThreadReport {
		doc /* The traceability matrix, the component sections, and the gap analysis of one ref. */
	}
	item def ModelViews {
		doc /* The PlantUML text of each view the toolkit renders over the sources of one ref. */
	}
	item def DocumentationPages {
		doc /* The Markdown pages `weft docs` writes for one ref: an index, one page for each package, the views, and the report. */
	}
	item def IntentResult {
		doc /* The result of one run of an intent: the content the intent's shape reaches from the focus element, the findings, the denial when an input is closed, which names the content projection when that is the closed input, the provenance record, and whether Weft ships the intent or the project defines it. */
	}

	enum def Command {
		doc /* The subcommands of the `weft` command (`weft.cli.COMMANDS`). Three take an action or a system: `intent run`, `library install` and `library path`, and `sync issues`. */
		enum report;
		enum docs;
		enum mcp;
		enum check;
		enum validate;
		enum intent;
		enum init;
		enum 'library';
		enum sync;
	}

	enum def McpTool {
		doc /* The tools `weft.service.server` registers. */
		enum check;
		enum describe_element;
		enum list_members;
		enum render_view;
		enum apply_transformation;
		enum validate;
		enum list_intents;
		enum run_intent;
	}

	port def <'Weft.ConfigurationFile'> ConfigurationFile {
		@Interface;
		doc /* A project's `weft.toml`: the IRI bases, the model settings, the key kinds, the recorded refs, the sources, the offered intents, the directory of the project's own intents, and the policy shapes. */
		in item configuration : ProjectConfiguration;
	}

	port def <'Weft.IntentDefinitions'> IntentDefinitions {
		@Interface;
		doc /* The definitions of the intents a project's `weft.toml` offers, each stating the projections and the sources it reads. */
		in item definitions : IntentDefinition[0..*];
	}

	port def <'Weft.CommandLine'> CommandLine {
		@Interface;
		doc /* The `weft` command on a git checkout. */
		in attribute command : Command;
	}

	port def <'Weft.McpTools'> McpTools {
		@Interface;
		doc /* The MCP service's tools, served to one local client over standard input and output (decision 0017). */
		in attribute tool : McpTool;
	}

	port def <'Weft.ToolkitBindings'> ToolkitBindings {
		@Interface;
		doc /* The Python bindings of sysml-toolkit, import name `sysmlv2`, at the commit of `toolkit/pins.toml` with the patch series of `toolkit/patches/` (decisions 0002 and 0011). */
		in item sources : ModelSources;
		in item standardLibrary : StandardLibrary;
		out item elements : ToolkitJson;
		out item verdicts : ClaimVerdicts;
		out item libraryNames : LibraryNames;
		out item views : ModelViews;
	}

	port def <'Weft.HolonicApi'> HolonicApi {
		@Interface;
		doc /* `holonic.HolonicDataset`: holons, layers, portals, portal templates, and membrane validation (decision 0003). Provisional: also `holonic.RdflibBackend`, which `weft.referenced_graphs.ReferencingBackend` extends, until zwelz3/weft#270 removes that module. */
	}

	port def <'Weft.NormativeGraphOutput'> NormativeGraphOutput {
		@Interface;
		out item graph : NormativeGraph;
	}

	port def <'Weft.ProjectionOutput'> ProjectionOutput {
		@Interface;
		out item projection : ProjectionGraph;
		out item reportGraph : ReportGraph;
		out item contentGraph : ContentGraph[0..1];
	}

	port def <'Weft.SourceGraphOutput'> SourceGraphOutput {
		@Interface;
		out item graph : SourceGraph;
	}

	port def <'Weft.HolonsOutput'> HolonsOutput {
		@Interface;
		out item dataset : HolonDataset;
		out item versionHolon : VersionHolonDataset;
	}

	port def <'Weft.ClaimVerdictsOutput'> ClaimVerdictsOutput {
		@Interface;
		out item verdicts : ClaimVerdicts;
	}

	port def <'Weft.LibraryNamesOutput'> LibraryNamesOutput {
		@Interface;
		out item libraryNames : LibraryNames;
	}

	port def <'Weft.ViewsOutput'> ViewsOutput {
		@Interface;
		out item views : ModelViews;
	}

	port def <'Weft.ValidationOutput'> ValidationOutput {
		@Interface;
		out item result : ValidationReport;
	}

	port def <'Weft.IntentResultOutput'> IntentResultOutput {
		@Interface;
		out item result : IntentResult;
	}

	port def <'Weft.ReportOutput'> ReportOutput {
		@Interface;
		out item result : ThreadReport;
		out item pages : DocumentationPages;
	}

	port def <'Weft.IssueSnapshotOutput'> IssueSnapshotOutput {
		@Interface;
		out item issueSnapshot : IssueSnapshot;
	}

	interface def <'Weft.ToolkitUse'> ToolkitUse {
		@Interface;
		end provider : ToolkitBindings;
		end user : ~ToolkitBindings;
	}

	interface def <'Weft.HolonicUse'> HolonicUse {
		@Interface;
		end provider : HolonicApi;
		end user : ~HolonicApi;
	}

	interface def <'Weft.NormativeGraphContract'> NormativeGraphContract {
		@Interface;
		end producer : NormativeGraphOutput;
		end consumer : ~NormativeGraphOutput;
	}

	interface def <'Weft.ProjectionContract'> ProjectionContract {
		@Interface;
		end producer : ProjectionOutput;
		end consumer : ~ProjectionOutput;
	}

	interface def <'Weft.SourceGraphContract'> SourceGraphContract {
		@Interface;
		end producer : SourceGraphOutput;
		end consumer : ~SourceGraphOutput;
	}

	interface def <'Weft.HolonsContract'> HolonsContract {
		@Interface;
		end producer : HolonsOutput;
		end consumer : ~HolonsOutput;
	}

	interface def <'Weft.ClaimVerdictsContract'> ClaimVerdictsContract {
		@Interface;
		end producer : ClaimVerdictsOutput;
		end consumer : ~ClaimVerdictsOutput;
	}
	interface def <'Weft.LibraryNamesContract'> LibraryNamesContract {
		@Interface;
		end producer : LibraryNamesOutput;
		end consumer : ~LibraryNamesOutput;
	}

	interface def <'Weft.ViewsContract'> ViewsContract {
		@Interface;
		end producer : ViewsOutput;
		end consumer : ~ViewsOutput;
	}

	interface def <'Weft.ValidationContract'> ValidationContract {
		@Interface;
		end producer : ValidationOutput;
		end consumer : ~ValidationOutput;
	}

	interface def <'Weft.IntentResultContract'> IntentResultContract {
		@Interface;
		end producer : IntentResultOutput;
		end consumer : ~IntentResultOutput;
	}

	interface def <'Weft.ReportContract'> ReportContract {
		@Interface;
		end producer : ReportOutput;
		end consumer : ~ReportOutput;
	}

	interface def <'Weft.IssueSnapshotContract'> IssueSnapshotContract {
		@Interface;
		end producer : IssueSnapshotOutput;
		end consumer : ~IssueSnapshotOutput;
	}

	part def SysmlToolkit {
		doc /* sysml-toolkit, a dependency built from source (decision 0002). Not a component of Weft. */
		port bindings : ToolkitBindings;
	}

	part def Holonic {
		doc /* holonic, a dependency installed from PyPI (decision 0003). Not a component of Weft. */
		port api : HolonicApi;
	}

	part def <'src/weft/adapters.py'> AdaptersModule {
		doc /* Turns a source outside the model into the graph a source holon holds. */
	}

	part def <'src/weft/cli.py'> CliModule {
		doc /* The `weft` command. */
	}

	part def <'src/weft/configuration.py'> ConfigurationModule {
		doc /* Reads a project's `weft.toml` and the configuration of each library package. */
	}

	part def <'src/weft/settings.py'> SettingsModule {
		doc /* Finds a project's configuration and settles the model settings a command runs with (decision 0021). */
	}

	part def <'src/weft/standard_library.py'> StandardLibraryModule {
		doc /* Finds the SysML v2 standard library a derivation resolves against, and installs it for `weft library install` (decision 0021). */
	}

	part def <'src/weft/reference.py'> ReferenceModule {
		doc /* Renders the reference page of `weft.toml` from the schema the configuration reader checks a file against. */
	}

	part def <'src/weft/markdown.py'> MarkdownModule {
		doc /* Writes Markdown in which text from a model or a configuration is text and never markup. */
	}

	part def <'src/weft/junit.py'> JunitModule {
		doc /* The identifier pytest's JUnit XML report gives a test (decision 0022). */
	}

	part def <'src/weft/documentation.py'> DocumentationModule {
		doc /* Renders the documentation of one recorded ref of a model as Markdown pages for `weft docs`. */
	}

	part def <'src/weft/issues.py'> IssuesModule {
		doc /* Reads the state of a repository's issues from GitHub's REST API and renders it as an issue snapshot, for `weft sync issues`. */
	}

	part def <'src/weft/pytest_plugin.py'> PytestPluginModule {
		doc /* The pytest plugin `weft-inventory`, which writes the test inventory of a collected suite. */
	}

	part def <'src/weft/holons.py'> HolonsModule {
		doc /* Organizes a project's derived graphs and its sources as holons. */
	}

	part def <'src/weft/intent.py'> IntentModule {
		doc /* Reads the intents Weft ships and those a project defines, each a shape graph and one CONSTRUCT query per input, the content projection of the version holon among the inputs when the definition names it, and refuses a definition that does not meet the rules of decision 0010. */
	}

	part def <'src/weft/metamodel.py'> MetamodelModule {
		doc /* Reads the SysML metaclasses of sysml-toolkit's JSON Schema from the installed package. */
	}

	part def <'src/weft/normative.py'> NormativeModule {
		doc /* Derives the normative graph from sysml-toolkit's full interchange JSON. */
	}

	part def <'src/weft/ontology.py'> OntologyModule {
		doc /* Exports the classes and object properties of one library package as OWL. */
	}

	part def <'src/weft/profile.py'> ProfileModule {
		doc /* Gives the profile library package and its SHACL shapes as the package ships them. */
	}

	part def <'src/weft/projection.py'> ProjectionModule {
		doc /* Derives the projection, the report graph, and the content graph from the normative graph. */
	}

	part def <'src/weft/referenced_graphs.py'> ReferencedGraphsModule {
		doc /* A holonic backend that holds the interior of a version holon by reference, read-only. Provisional: zwelz3/weft#270 replaces it. */
	}

	part def <'src/weft/refs.py'> RefsModule {
		doc /* Resolves a project's recorded refs and reads its files at a commit from a git checkout. It also reads a tracked file from the working tree, and names the files that differ from the commit `HEAD` names. */
	}

	part def <'src/weft/report.py'> ReportModule {
		doc /* Renders the traceability matrix and the gap analysis of one ref, and compares two refs. */
	}

	part def <'src/weft/runner.py'> RunnerModule {
		doc /* Runs an intent on a recorded ref or the working tree and a focus element, or on a recorded ref and several focus elements over one derivation. */
	}

	part def <'src/weft/service.py'> ServiceModule {
		doc /* The MCP service's capture tools, `validate`, and serve tools. */
	}

	part def <'src/weft/sources.py'> SourcesModule {
		doc /* Reads the source holons a project's configuration names, each through its adapter. */
	}

	part def <'src/weft/toolkit.py'> ToolkitModule {
		doc /* Runs sysml-toolkit's Python bindings over a project's sources, finds the requirement short names that two requirements of one base declare, and renders the views of a project as PlantUML. */
	}

	part def <'src/weft/versions.py'> VersionsModule {
		doc /* Derives the version of each recorded ref from the commit it resolves to, and the version of the working tree from the files git tracks, and names each recorded ref whose commit holds no model. */
	}

	part def <'src/weft/vocabulary.py'> VocabularyModule {
		doc /* The one definition of the namespace of Weft's own vocabulary. */
	}

	part def <'scripts/build_docs_pages.py'> BuildDocsPagesScript {
		doc /* Writes the reference page of `weft.toml` and the pages `weft docs` writes for each model in `models/`, which the documentation build reads. */
	}

	part def <'scripts/build_toolkit.py'> BuildToolkitScript {
		doc /* Builds the sysml-toolkit bindings at the pinned commit with the patch series applied. */
	}

	part def <'scripts/check_release_tag.py'> CheckReleaseTagScript {
		doc /* Checks that a release tag is on the commit that puts its version on `main`. CI runs it on a tag, and `RELEASING.md` runs it before the tag is made. */
	}

	part def <'scripts/measurement.py'> MeasurementScript {
		doc /* The measurement of requirement-to-test link recovery (zwelz3/weft#127). */
	}

	part def <'scripts/schema_table.py'> SchemaTableScript {
		doc /* Generates the metaclass table the derivation reads from the toolkit's JSON Schema. */
	}

	part def <'Weft.Repository'> Repository {
		@Component { bearer = information; }
		doc /* The git repository zwelz3/weft: its documents, decision records, and pins, and the script that writes the generated pages of its documentation. */
		part docsPages : BuildDocsPagesScript;
	}

	part def <'Weft.ToolkitBuild'> ToolkitBuild {
		@Component { bearer = information; }
		doc /* The one script that builds the sysml-toolkit bindings. */
		part script : BuildToolkitScript;
	}

	part def <'Weft.HandoffHook'> HandoffHook {
		@Component { bearer = information; }
		doc /* `.claude/hooks/handoff.py`. */
	}

	part def <'Weft.IdentityPatches'> IdentityPatches {
		@Component { bearer = information; }
		doc /* The identity changes of `docs/plans/toolkit-identity-patch.md`. `toolkit/patches/` holds none of them. */
	}

	part def <'Weft.Profile'> Profile {
		@Component { bearer = information; }
		doc /* The library package `src/weft/library/WeftProfile.sysml`, its shapes in `src/weft/shapes/weft-profile.ttl`, and the module that gives both. */
		part module : ProfileModule;
	}

	part def <'Weft.Derivation'> Derivation {
		@Component { bearer = information; }
		doc /* The derivation of the normative graph from a project's sources, with the metaclass table `src/weft/data/sysml-metaclasses.json`, and the views the toolkit module renders of the sources for `weft docs`. */
		part toolkitRunner : ToolkitModule;
		part metamodel : MetamodelModule;
		part normative : NormativeModule;
		port configuration : ConfigurationFile;
		port toolkit : ~ToolkitBindings;
		port normativeGraph : NormativeGraphOutput;
		port verdicts : ClaimVerdictsOutput;
		port libraryNames : LibraryNamesOutput;
		port views : ViewsOutput;
	}

	part def <'Weft.Projection'> Projection {
		@Component { bearer = information; }
		doc /* The derivation of the projection, the report graph, and, when Holons asks for it, the content graph, with the CONSTRUCT queries of `src/weft/construct/` and the vocabulary `src/weft/vocabularies/projection.ttl`. */
		part module : ProjectionModule;
		port configuration : ConfigurationFile;
		port normativeGraph : ~NormativeGraphOutput;
		port verdicts : ~ClaimVerdictsOutput;
		port libraryNames : ~LibraryNamesOutput;
		port projectionGraphs : ProjectionOutput;
	}

	part def <'Weft.DictionaryAdapter'> DictionaryAdapter {
		@Component { bearer = information; }
		doc /* The function `read_dictionary` of the adapters module, which resolves each record's keys against the normative graph. Its vocabulary is `src/weft/vocabularies/dictionary.ttl`. */
		ref part module : AdaptersModule;
		port normativeGraph : ~NormativeGraphOutput;
		port records : SourceGraphOutput;
	}

	part def <'Weft.TestInventoryAdapter'> TestInventoryAdapter {
		@Component { bearer = information; }
		doc /* The function `read_test_inventory` of the adapters module, which resolves each record's keys against the normative graph, and the pytest plugin that writes the inventory it reads. Its vocabulary is `src/weft/vocabularies/test.ttl`. */
		ref part module : AdaptersModule;
		part plugin : PytestPluginModule;
		port normativeGraph : ~NormativeGraphOutput;
		port records : SourceGraphOutput;
	}

	part def <'Weft.TestResultAdapter'> TestResultAdapter {
		@Component { bearer = information; }
		doc /* The function `read_test_results` of the adapters module. Its vocabulary is `src/weft/vocabularies/test.ttl`, as for TestInventoryAdapter. */
		ref part module : AdaptersModule;
		port records : SourceGraphOutput;
	}

	part def <'Weft.IssueAdapter'> IssueAdapter {
		@Component { bearer = information; }
		doc /* The function `read_issues` of the adapters module, which reads an issue snapshot from git into the graph of a source holon, and the issues module, which reads the issues of a repository from GitHub as a separate step. The adapter resolves a snapshot's keys under the key kind its source names, so a project can commit a snapshot of another issue system, whose keys need not be numbers. The issue's status and the snapshot's scope reach the source holon's graphs (decision 0026). The issues module serves the key kind `issue` only. Its vocabulary is `src/weft/vocabularies/issue.ttl`. Validation and reports read snapshots and never call the issues module. */
		ref part module : AdaptersModule;
		part synchronization : IssuesModule;
		port records : SourceGraphOutput;
		port issueSnapshot : IssueSnapshotOutput;
	}

	part def <'Weft.Holons'> Holons {
		@Component { bearer = information; }
		doc /* The version holons, the source holons, and the model holon of a project. The versions module is a part of this component because it gives what a version holon holds (`weft.holons.Version`); it calls the modules of Derivation and Projection to derive it. The model holon offers the intents its caller gives the definitions of, and holds no version holon for a recorded ref that holds no model. For a run of an intent on the working tree, its one version holon is the working tree's, and it names no recorded ref. `weft.holons.build_holons` holds each version's normative graph as the interior of its version holon by reference, and a write to it through the dataset is refused. When an intent the model holon offers reads element content, it derives the content graph of each version with `weft.projection.element_content` and holds it as a third projection graph in the same way, and the version holon's context then states the use of each projection graph. The vocabulary `src/weft/vocabularies/model.ttl` declares the terms of the model holon's description, of a version or source holon's context, and of the provenance record of an intent run, and no module of Weft reads the file. */
		part referencedGraphs : ReferencedGraphsModule;
		part refs : RefsModule;
		part versions : VersionsModule;
		part sources : SourcesModule;
		part module : HolonsModule;
		port configuration : ConfigurationFile;
		port normativeGraph : ~NormativeGraphOutput;
		port projectionGraphs : ~ProjectionOutput;
		port dictionary : ~SourceGraphOutput;
		port testInventory : ~SourceGraphOutput;
		port testResults : ~SourceGraphOutput;
		port issues : ~SourceGraphOutput;
		port holonic : ~HolonicApi;
		port dataset : HolonsOutput;
	}

	part def <'Weft.Validation'> Validation {
		@Component { bearer = information; }
		doc /* No module of its own. `weft.service.validate` calls holonic's membrane validation on one version holon that `weft.holons.build_version_holon` builds. That holon's boundaries are the policy boundary, which holds the profile's shapes, and the project's policy shapes that `weft.versions.policy_at` reads. `weft.runner.run_intent` validates the membrane of its working holon, whose one boundary is a copy of the intent's shape graph, and applies no policy shape. */
		port dataset : ~HolonsOutput;
		port holonic : ~HolonicApi;
		port result : ValidationOutput;
	}

	part def <'Weft.IntentRunner'> IntentRunner {
		@Component { bearer = information; }
		doc /* The run of an intent in a working holon, with the intents of `src/weft/intents/` and those a project defines. `weft.runner.run_in_checkout` starts from a git checkout: it reads the configuration and the definition of the intent, derives every recorded ref, reads the sources, and builds the holons with the modules of Holons, and then runs the intent. The command `weft intent run` given a ref and the service's `run_intent` both call it. `weft.runner.run_in_working_tree` derives the files git tracks, with the contents the working tree holds, and no recorded ref, and reads the sources paired with the ref marked current. The command calls it when it is given `--working-tree`, and the service does not call it. A run reads no other project intent's definition, and a run of an intent Weft ships reads none. Provisional: while a template of the version holon is traversed, `weft.runner.reading_only` removes from the dataset the registration of the projection graphs the template does not read, until zwelz3/weft#280 replaces it. */
		part intents : IntentModule;
		part runner : RunnerModule;
		port configuration : ConfigurationFile;
		port definitions : IntentDefinitions;
		port dataset : ~HolonsOutput;
		port holonic : ~HolonicApi;
		port result : IntentResultOutput;
	}

	part def <'Weft.Reports'> Reports {
		@Component { bearer = information; }
		doc /* The traceability matrix, the gap analysis, and the documentation pages of a recorded ref, with the SELECT queries of `src/weft/queries/`. The report of a ref reads the interior of the model holon, the projection graphs and the context of the ref's version holon, the interior of each source holon paired with the ref, the context of a paired issue snapshot's source holon, and the interior of every test report's source holon, which pairs with no ref. It reads the ref's normative graph, the interior of the version holon, only for which elements `src/weft/construct/report/labels.rq` names (`weft.report.report_elements`). Provisional: zwelz3/weft#268 removes this reading, which departs from decision 0016. The documentation pages also read the ref's normative graph and the views of its sources. */
		part module : ReportModule;
		part documentation : DocumentationModule;
		port normativeGraph : ~NormativeGraphOutput;
		port views : ~ViewsOutput;
		port dataset : ~HolonsOutput;
		port holonic : ~HolonicApi;
		port result : ReportOutput;
	}

	part def <'Weft.McpService'> McpService {
		@Component { bearer = information; }
		doc /* The local MCP service (decision 0017). Its capture tools call sysml-toolkit and the derivation. `validate` gives the validation report of Validation, `run_intent` the result of the intent runner, and `list_intents` the definitions of the offered intents. The service builds no model holon: the intent runner builds the holons a run reads. Its module also holds `weft.service.validate`, the call of Validation, which has no module of its own. */
		part module : ServiceModule;
		port tools : McpTools;
		port configuration : ConfigurationFile;
		port toolkit : ~ToolkitBindings;
		port normativeGraph : ~NormativeGraphOutput;
		port definitions : IntentDefinitions;
		port validation : ~ValidationOutput;
		port intentResult : ~IntentResultOutput;
	}

	part def <'Weft.Cli'> Cli {
		@Component { bearer = information; }
		doc /* The `weft` command. `report` derives the versions, reads the sources, builds the holons, and renders the report. `docs` does the same, renders the views of the ref's sources at its commit with `weft.toolkit.plantuml_views`, and gives them with the report to `weft.documentation.pages`, whose pages it writes. Both skip a recorded ref that holds no model and name it on standard error, and both read the names of a project's intents and none of their definitions. `check` and `validate` call `weft.service.checking` and `weft.service.validation`, the functions the tools of McpService call, in the same process. `intent run` calls `weft.runner.run_in_checkout` for a recorded ref, and `weft.runner.run_in_working_tree` for `--working-tree`, and writes the run as JSON with the fields of the service's `run_intent`. For the working tree it adds a field that names the commit `HEAD` names, the files that differ from it, the files git does not track that the source patterns match, the source tables read, and those of the checked-out branch that were not. `init` writes a first `weft.toml`, and `library` finds or installs the standard library, at the commit the package's `src/weft/data/pins.toml` pins. `sync issues` writes the issue snapshot that the issues module of IssueAdapter renders to the path of each `[source.<name>]` table whose adapter is `issues`, whose key kind is `issue`, and that names no `at` commit. `mcp` passes the paths and options of the command line to `weft.service.serve`, which serves the tools of McpService in the same process. McpService reads the configuration and the sources itself, so no item crosses from Cli to McpService and the model has no connection between them. */
		part module : CliModule;
		part settings : SettingsModule;
		part standardLibrary : StandardLibraryModule;
		part reference : ReferenceModule;
		port commandLine : CommandLine;
		port configuration : ConfigurationFile;
		port dataset : ~HolonsOutput;
		port report : ~ReportOutput;
		port validation : ~ValidationOutput;
		port intentResult : ~IntentResultOutput;
		port issueSnapshot : ~IssueSnapshotOutput;
	}

	part def <'Weft.OntologyExport'> OntologyExport {
		@Component { bearer = information; }
		doc /* The export of a model's definitions as OWL. */
		part module : OntologyModule;
	}

	part def <'Weft.DerivedShapes'> DerivedShapes {
		@Component { bearer = information; }
		doc /* Not built. No module derives shapes from a model's definitions. */
	}

	#Process action def <'Weft.DeriveThread'> DeriveThread {
		doc /* What `weft report`, `weft docs`, `weft intent run`, and the service's `run_intent` run for a recorded ref. `weft.cli.derived_project` calls the first steps for the first two commands, and `weft.runner.run_each_in_checkout` for the other two. `weft intent run --working-tree` runs the same steps once, for the working tree, with `weft.runner.run_in_working_tree`. A recorded ref that holds no model is skipped for a report and fails a run of an intent. The service's `validate` derives one ref and runs `buildVersionHolon` and `validatePolicy`; it reads no source and builds no model holon. */
		in item sources : ModelSources;
		in item configuration : ProjectConfiguration;

		action exportModel {
			doc /* `weft.toolkit.export_texts` */
			in item sources : ModelSources = DeriveThread::sources;
			out item elements : ToolkitJson;
			out item verdicts : ClaimVerdicts;
			out item libraryNames : LibraryNames;
		}
		action deriveNormativeGraph {
			doc /* `weft.normative.derive` */
			in item elements : ToolkitJson;
			in item configuration : ProjectConfiguration = DeriveThread::configuration;
			out item graph : NormativeGraph;
		}
		action deriveProjection {
			doc /* `weft.projection.project` */
			in item graph : NormativeGraph;
			in item verdicts : ClaimVerdicts;
			in item configuration : ProjectConfiguration = DeriveThread::configuration;
			out item projection : ProjectionGraph;
			out item reportGraph : ReportGraph;
		}
		action deriveContent {
			doc /* `weft.projection.element_content`, which `weft.holons.build_holons` calls when an intent it offers reads element content */
			in item graph : NormativeGraph;
			in item libraryNames : LibraryNames;
			out item contentGraph : ContentGraph[0..1];
		}
		action readSources {
			doc /* `weft.sources.read_sources` */
			in item graph : NormativeGraph;
			in item configuration : ProjectConfiguration = DeriveThread::configuration;
			out item graphs : SourceGraph[0..*];
		}
		action readIntents {
			doc /* `weft.intent.shipped_definitions` and, for a run of a project's own intent, `weft.intent.read_project_intent` */
			in item configuration : ProjectConfiguration = DeriveThread::configuration;
			out item definitions : IntentDefinition[0..*];
		}
		action buildHolons {
			doc /* `weft.holons.build_holons` */
			in item configuration : ProjectConfiguration = DeriveThread::configuration;
			in item graph : NormativeGraph;
			in item projection : ProjectionGraph;
			in item reportGraph : ReportGraph;
			in item contentGraph : ContentGraph[0..1];
			in item sourceGraphs : SourceGraph[0..*];
			in item definitions : IntentDefinition[0..*];
			out item dataset : HolonDataset;
		}
		action buildVersionHolon {
			doc /* `weft.holons.build_version_holon`, with the profile's shapes and the project's policy shapes */
			in item configuration : ProjectConfiguration = DeriveThread::configuration;
			in item graph : NormativeGraph;
			out item dataset : VersionHolonDataset;
		}
		action validatePolicy {
			doc /* `weft.service.validate` */
			in item dataset : VersionHolonDataset;
			out item result : ValidationReport;
		}
		action runIntent {
			doc /* `weft.runner.run_intent` */
			in item dataset : HolonDataset;
			in item definition : IntentDefinition;
			out item result : IntentResult;
		}
		action renderReport {
			doc /* `weft.report.report` and `weft.report.render_report` */
			in item dataset : HolonDataset;
			out item result : ThreadReport;
		}
		action renderViews {
			doc /* `weft.toolkit.plantuml_views`, for `weft docs` */
			in item sources : ModelSources = DeriveThread::sources;
			out item views : ModelViews;
		}
		action writePages {
			doc /* `weft.documentation.pages` and `weft.documentation.write_pages` */
			in item views : ModelViews;
			in item graph : NormativeGraph;
			in item report : ThreadReport;
			out item pages : DocumentationPages;
		}

		flow from exportModel.elements to deriveNormativeGraph.elements;
		flow from exportModel.verdicts to deriveProjection.verdicts;
		flow from deriveNormativeGraph.graph to deriveProjection.graph;
		flow from deriveNormativeGraph.graph to deriveContent.graph;
		flow from exportModel.libraryNames to deriveContent.libraryNames;
		flow from deriveNormativeGraph.graph to readSources.graph;
		flow from deriveNormativeGraph.graph to buildHolons.graph;
		flow from deriveNormativeGraph.graph to buildVersionHolon.graph;
		flow from deriveProjection.projection to buildHolons.projection;
		flow from deriveProjection.reportGraph to buildHolons.reportGraph;
		flow from deriveContent.contentGraph to buildHolons.contentGraph;
		flow from readIntents.definitions to buildHolons.definitions;
		flow from readIntents.definitions to runIntent.definition;
		flow from readSources.graphs to buildHolons.sourceGraphs;
		flow from buildVersionHolon.dataset to validatePolicy.dataset;
		flow from buildHolons.dataset to runIntent.dataset;
		flow from buildHolons.dataset to renderReport.dataset;
		flow from deriveNormativeGraph.graph to writePages.graph;
		flow from renderReport.result to writePages.report;
		flow from renderViews.views to writePages.views;
	}
}

package Weft {
	private import WeftArchitecture::*;

	part sysmlToolkit : SysmlToolkit;
	part holonic : Holonic;

	part configuration : ConfigurationModule;
	part vocabulary : VocabularyModule;
	part markdown : MarkdownModule;
	part junit : JunitModule;
	part checkReleaseTag : CheckReleaseTagScript;
	part measurement : MeasurementScript;
	part schemaTable : SchemaTableScript;

	part <'weft.repository'> repository : Repository;
	part <'weft.toolkitBuild'> toolkitBuild : ToolkitBuild;
	part <'weft.handoffHook'> handoffHook : HandoffHook;
	part <'weft.identityPatches'> identityPatches : IdentityPatches;
	part <'weft.profile'> profile : Profile;
	part <'weft.derivation'> derivation : Derivation;
	part <'weft.projection'> projection : Projection;
	part <'weft.dictionaryAdapter'> dictionaryAdapter : DictionaryAdapter;
	part <'weft.testInventoryAdapter'> testInventoryAdapter : TestInventoryAdapter;
	part <'weft.testResultAdapter'> testResultAdapter : TestResultAdapter;
	part <'weft.issueAdapter'> issueAdapter : IssueAdapter;
	part <'weft.holons'> holons : Holons;
	part <'weft.validation'> validation : Validation;
	part <'weft.intentRunner'> intentRunner : IntentRunner;
	part <'weft.reports'> reports : Reports;
	part <'weft.mcpService'> mcpService : McpService;
	part <'weft.cli'> cli : Cli;
	part <'weft.ontologyExport'> ontologyExport : OntologyExport;
	part <'weft.derivedShapes'> derivedShapes : DerivedShapes;

	interface : ToolkitUse connect sysmlToolkit.bindings to derivation.toolkit;
	interface : ToolkitUse connect sysmlToolkit.bindings to mcpService.toolkit;
	interface : HolonicUse connect holonic.api to holons.holonic;
	interface : HolonicUse connect holonic.api to validation.holonic;
	interface : HolonicUse connect holonic.api to intentRunner.holonic;
	interface : HolonicUse connect holonic.api to reports.holonic;
	interface : NormativeGraphContract connect derivation.normativeGraph to projection.normativeGraph;
	interface : NormativeGraphContract connect derivation.normativeGraph to holons.normativeGraph;
	interface : NormativeGraphContract connect derivation.normativeGraph to dictionaryAdapter.normativeGraph;
	interface : NormativeGraphContract connect derivation.normativeGraph to testInventoryAdapter.normativeGraph;
	interface : NormativeGraphContract connect derivation.normativeGraph to mcpService.normativeGraph;
	interface : NormativeGraphContract connect derivation.normativeGraph to reports.normativeGraph;
	interface : ViewsContract connect derivation.views to reports.views;
	interface : ClaimVerdictsContract connect derivation.verdicts to projection.verdicts;
	interface : LibraryNamesContract connect derivation.libraryNames to projection.libraryNames;
	interface : ProjectionContract connect projection.projectionGraphs to holons.projectionGraphs;
	interface : SourceGraphContract connect dictionaryAdapter.records to holons.dictionary;
	interface : SourceGraphContract connect testInventoryAdapter.records to holons.testInventory;
	interface : SourceGraphContract connect testResultAdapter.records to holons.testResults;
	interface : SourceGraphContract connect issueAdapter.records to holons.issues;
	interface : HolonsContract connect holons.dataset to validation.dataset;
	interface : HolonsContract connect holons.dataset to intentRunner.dataset;
	interface : HolonsContract connect holons.dataset to reports.dataset;
	interface : HolonsContract connect holons.dataset to cli.dataset;
	interface : ValidationContract connect validation.result to mcpService.validation;
	interface : ValidationContract connect validation.result to cli.validation;
	interface : IntentResultContract connect intentRunner.result to mcpService.intentResult;
	interface : IntentResultContract connect intentRunner.result to cli.intentResult;
	interface : ReportContract connect reports.result to cli.report;
	interface : IssueSnapshotContract connect issueAdapter.issueSnapshot to cli.issueSnapshot;
}
