package ReportCases {
	private import VerificationCases::*;
	private import WeftProfile::*;

	part def Pump;
	part <'P-1'> pump : Pump { @Component { bearer = material; } }

	requirement def <'MD-1'> Measured {
		@VerificationMethod { kind = VerificationMethodKind::analyze; }
	}
	requirement <'M-1'> onDefinition : Measured;
	requirement <'M-2'> onCase;
	requirement <'M-3'> onObjective;
	requirement <'M-4'> onCaseUsage;
	requirement <'M-5'> onDefinitionObjective;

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

	requirement noShortName {
		doc /* A requirement with no short name. */
	}
	requirement def <'D-1'> Budget {
		requirement <'D-1.1'> share;
	}
	requirement <'U-1'> budget : Budget;
	satisfy budget by pump;
}
