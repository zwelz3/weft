package GapFixture {
	private import ISQ::*;
	private import SI::*;
	private import RequirementDerivation::*;
	private import VerificationCases::*;
	private import WeftProfile::*;

	part def Pump {
		attribute mass : MassValue;
	}

	requirement def MassLimit {
		subject pump : Pump;
		attribute limit : MassValue;
		require constraint { pump.mass <= limit }
	}

	part <'CMP-1'> mainPump : Pump {
		@Component { bearer = material; }
		attribute :>> mass = 30 [kg];
	}

	part <'CMP-2'> heavyPump : Pump {
		@Component { bearer = material; }
		attribute :>> mass = 50 [kg];
	}

	part <'CMP-3'> sparePump : Pump {
		@Component { bearer = material; }
	}

	requirement <'GAP-1'> pumpMass : MassLimit {
		doc /* The pump shall have a mass of no more than 40 kg. */
		attribute :>> limit = 40 [kg];
		@VerificationMethod { kind = VerificationMethodKind::test; }
		@TraceLinks {
			trackedBy = "issue:1";
			implementedBy = "commit:0123456789abcdef0123456789abcdef01234567";
			validatedBy = "test:pump.test_mass";
		}
		requirement <'GAP-2'> pumpMassMargin {
			doc /* The pump's mass leaves a margin of 5 kg. */
			@VerificationMethod { kind = VerificationMethodKind::analyze; }
			@TraceLinks { trackedBy = "issue:2"; }
		}
	}
	satisfy pumpMass by mainPump;
	satisfy pumpMass by heavyPump;

	requirement <'GAP-3'> unsatisfied {
		doc /* Has no satisfying element. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
		@TraceLinks { trackedBy = "issue:3"; }
	}

	requirement <'GAP-4'> unverified {
		doc /* No verification case verifies it. */
		@VerificationMethod { kind = VerificationMethodKind::demo; }
		@TraceLinks { trackedBy = "issue:4"; }
	}
	satisfy unverified by mainPump;

	requirement <'GAP-5'> untracked {
		doc /* No issue tracks it. */
		@VerificationMethod { kind = VerificationMethodKind::analyze; }
	}
	satisfy untracked by mainPump;

	requirement <'GAP-6'> flowDown {
		doc /* Derived from GAP-1. */
		@VerificationMethod { kind = VerificationMethodKind::test; }
		@TraceLinks {
			trackedBy = "issue:6";
			validatedBy = "test:pump.test_flow";
		}
	}
	satisfy flowDown by mainPump;

	requirement <'GAP-7'> orphanFlowDown {
		doc /* Derived, with no original requirement. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
		@TraceLinks { trackedBy = "issue:7"; }
	}
	satisfy orphanFlowDown by mainPump;

	requirement <'GAP-8'> untested {
		doc /* Its method is test, and no test is traced to it. */
		@VerificationMethod { kind = VerificationMethodKind::test; }
		@TraceLinks { trackedBy = "issue:8"; }
	}
	satisfy untested by mainPump;

	#derivation connection {
		end #original ::> pumpMass;
		end #derive ::> flowDown;
	}

	#derivation connection {
		end #derive ::> orphanFlowDown;
		end ::> flowDown;
	}

	verification def <'VER-1'> Checks {
		objective {
			verify pumpMass;
			verify pumpMass.pumpMassMargin;
			verify unsatisfied;
			verify untracked;
			verify flowDown;
			verify orphanFlowDown;
			verify untested;
		}
	}
}
