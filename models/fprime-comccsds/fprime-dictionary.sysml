// Derived from the F Prime JSON dictionary specification,
// data/fprime-comccsds/source/docs/reference/fpp-json-dict.md (nasa/fprime
// 433db6e, Apache-2.0). A field the specification marks required has
// multiplicity 1, except formalParams, whose required array may be empty, and
// a command's priority and queueFullBehavior, which are required only for
// async commands.
library package FprimeDictionary {
	private import ScalarValues::*;

	abstract part def FprimeComponent;

	enum def TelemetryUpdateKind {
		always;
		on_change;
	}

	enum def EventSeverity {
		ACTIVITY_HI;
		ACTIVITY_LO;
		COMMAND;
		DIAGNOSTIC;
		FATAL;
		WARNING_HI;
		WARNING_LO;
	}

	enum def CommandKind {
		async;
		guarded;
		sync;
		set;
		save;
	}

	enum def QueueFullBehavior {
		'assert';
		block;
		drop;
	}

	item def FormalParameter {
		attribute name : String;
		attribute typeName : String;
		attribute byReference : Boolean;
		attribute annotation : String[0..1];
	}

	abstract item def DictionaryEntry {
		doc /* An entry is named by the qualified name of a component instance, a dot,
		 * and the entry's name in that component; entryName is the part after the
		 * last dot, and component is the instance the qualified name denotes.
		 */
		attribute name : String;
		attribute entryName : String;
		ref part component : FprimeComponent;
		attribute annotation : String[0..1];
	}

	item def Command :> DictionaryEntry {
		attribute opcode : Integer;
		attribute commandKind : CommandKind;
		attribute priority : Integer[0..1];
		attribute queueFullBehavior : QueueFullBehavior[0..1];
		item formalParams : FormalParameter[0..*] ordered;
	}

	item def TelemetryChannel :> DictionaryEntry {
		attribute id : Integer;
		attribute typeName : String;
		attribute telemetryUpdate : TelemetryUpdateKind;
		attribute format : String[0..1];
		attribute limit : String[0..1];
	}

	item def Event :> DictionaryEntry {
		attribute id : Integer;
		attribute severity : EventSeverity;
		attribute format : String;
		attribute throttle : Integer[0..1];
		item formalParams : FormalParameter[0..*] ordered;
	}
}
