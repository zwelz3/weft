// Requirements on the pump skid, with the profile's trace metadata.
package PlantRequirements {
	private import ISQ::*;
	private import SI::*;
	private import VerificationCases::*;
	private import WeftProfile::*;
	private import Plant::*;
	private import Plant::Components::*;

	requirement def MassLimit {
		subject pump : Pump;
		attribute limit : MassValue;
		require constraint { pump.mass <= limit }
	}

	/*
	 * Mass budget. The two mass requirements share one definition.
	 */
	requirement <'SYS-001'> pumpMass : MassLimit {
		doc /* The pump shall have a mass of no more than 40 kg. */
		attribute :>> limit = 40 [kg];
		@VerificationMethod { kind = VerificationMethodKind::test; }
		@TraceLinks {
			trackedBy = "issue:21";
			decidedBy = "decision:0008";
		}
	}

	requirement <'SYS-002'> motorMass : MassLimit {
		doc /* The motor shall have a mass of no more than 25 kg. */
		attribute :>> limit = 25 [kg];
	}


	// Transfer requirements, listed out of short-name order on purpose.
	requirement <'SYS-004'> transferRateDetail {
		doc /* The skid shall transfer at least 2 L/s. */
	}
	requirement <'SYS-003'> transferRate {
		doc /* The skid shall transfer fluid from the pump to the tank. */
		@VerificationMethod { kind = VerificationMethodKind::demo; }
	}

	requirement <'SYS-005'> cabling {
		doc /* The pump and the tank shall be joined by one fluid link. */
	}

	requirement draining {
		doc /* The tank shall drain without removing the pump. */
	}

	#trace dependency cabling to transferRate;

	part pump1 : Pump {
		attribute :>> mass = 38 [kg];
	}
	satisfy pumpMass by pump1;   // the only satisfy claim before the edits
}
