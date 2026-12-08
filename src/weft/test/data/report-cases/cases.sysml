package ReportCases {
	private import VerificationCases::*;
	private import WeftProfile::*;

	part def Pump;
	part <'P-1'> pump : Pump { @Component { bearer = material; } }
	part noShortNamePump : Pump { @Component { bearer = material; } }
	part <'P-2'> plainPump : Pump;
	part : Pump { requirement innerLimit; }

	requirement def <'MD-1'> Measured {
		@VerificationMethod { kind = VerificationMethodKind::analyze; }
	}
	requirement <'M-1'> onDefinition : Measured;
	requirement <'M-2'> onCase;
	requirement <'M-3'> onObjective;
	requirement <'M-4'> onCaseUsage;
	requirement <'M-5'> onDefinitionObjective;
	requirement <'M-6'> onSequence {
		@VerificationMethod {
			kind = (VerificationMethodKind::test, VerificationMethodKind::analyze);
		}
	}

	verification <'VC-1'> caseUsage {
		@VerificationMethod { kind = VerificationMethodKind::test; }
		objective { verify onCase; }
	}
	verification <'VC-2'> objectiveUsage {
		objective { @VerificationMethod { kind = VerificationMethodKind::inspect; } verify onObjective; }
	}
	verification def <'VD-3'> Demonstration {
		objective { verify onCaseUsage; }
	}
	verification <'VC-3'> demonstration : Demonstration {
		@VerificationMethod { kind = VerificationMethodKind::demo; }
	}
	verification def <'VD-4'> Analysis {
		objective { @VerificationMethod { kind = VerificationMethodKind::analyze; } verify onDefinitionObjective; }
	}

	requirement <'S-1'> specification {
		doc /* The specification. */
		requirement <'1'> mass {
			doc /* The mass. */
			requirement <'1.1'> margin;
		}
		requirement unnamedPart;
		frame concern <'C-0'> ownedConcern;
	}
	concern <'C-1'> framed;
	requirement <'S-2'> framing { frame framed; }
	satisfy specification by pump;
	satisfy framing by pump;

	concern <'C-2'> firstOfCycle { frame secondOfCycle; }
	concern <'C-3'> secondOfCycle { frame firstOfCycle; }
	satisfy firstOfCycle by pump;

	requirement <'S-3'> plainlySatisfied;
	satisfy plainlySatisfied by plainPump;

	requirement noShortName {
		doc /* A requirement with no short name. */
	}
	requirement def <'D-1'> Budget {
		requirement <'D-1.1'> share;
		requirement unnamedShare;
	}
	requirement <'U-1'> budget : Budget;
	satisfy budget by pump;

	concern def <'CD-1'> Exposure {
		requirement <'CD-1.1'> exposureLimit;
		concern unnamedExposure;
	}
}
