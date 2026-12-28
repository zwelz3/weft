package PlantRequirements {
	private import ISQ::*;
	private import SI::*;
	private import ModelingMetadata::*;
	private import RequirementDerivation::*;
	private import ScalarValues::*;
	private import VerificationCases::*;
	private import WeftProfile::*;
	private import Plant::*;

	requirement def MassLimit {
		subject pump : Pump;
		attribute limit : MassValue;
		require constraint { pump.mass <= limit }
	}

	requirement <'SYS-001'> pumpMass : MassLimit {
		doc /* The pump shall have a mass of no more than 40 kg. */
		attribute :>> limit = 40 [kg];
		@VerificationMethod { kind = VerificationMethodKind::test; }
		@TraceLinks {
			trackedBy = "issue:21";
			implementedBy = "commit:fee09d3824ce3b779af326e49a16b442bea487ba";
			validatedBy = ("test:pump/test_mass.py::test_dry_mass", "test:pump/test_mass.py::test_wet_mass");
			decidedBy = "decision:0008";
		}
		requirement motorShare {
			doc /* The motor's share of the mass budget is tracked separately. */
		}
		@Implementation { status = ImplementationKind::verified; }
	}

	requirement <'SYS-002'> motorMass : MassLimit {
		doc /* The motor shall have a mass of no more than 25 kg. */
		attribute :>> limit = 25 [kg];
		@VerificationMethod { kind = VerificationMethodKind::analyze; }
		@TraceLinks { trackedBy = "ticket:PROJ-7"; }
		@Implementation { status = ImplementationKind::implemented; }
	}

	requirement <'SYS-003'> transferRate {
		doc /* The skid shall transfer fluid from the pump to the tank. */
		@VerificationMethod { kind = VerificationMethodKind::demo; }
		@Implementation {
			status = ImplementationKind::'in-progress';
			constrains = (pump1, pump2.outlet);
		}
	}

	requirement <'SYS-004'> transferRateDetail {
		doc /* The skid shall transfer at least 2 L/s. */
		@VerificationMethod { kind = VerificationMethodKind::test; }
		@TraceLinks { trackedBy = ("ticket:PROJ-20", "ticket:OPS-3"); }
		@Implementation { status = ImplementationKind::'not-started'; }
	}

	requirement <'SYS-005'> cabling {
		doc /* The pump and the tank shall be joined by one fluid link. */
		frame pumpAccess;
	}

	concern def <'SYS-006'> Maintainability {
		doc /* Operators need to replace the pump without draining the tank. */
	}

	concern <'SYS-007'> pumpAccess : Maintainability {
		doc /* The pump can be lifted out of the skid from above. */
	}

	#derivation connection {
		end #original ::> pumpMass;
		end #derive ::> motorMass;
	}

	#refinement dependency transferRateDetail to transferRate;
	#trace dependency cabling to transferRate;

	metadata def Prerequisite :> Trace {
		doc /* The supplier is settled before the client. */
	}
	#Prerequisite dependency cabling to transferRate;
	dependency cabling to transferRate { @Prerequisite; }

	item def <'OPN'> OpenPoint {
		doc /* A question the design has not settled. */
	}
	item <'OPN-001'> sealMaterial : OpenPoint {
		doc /* Which material the seal of the pump is made of. */
	}

	part pump1 : Pump {
		attribute :>> mass = 38 [kg];
	}
	satisfy pumpMass by pump1;

	part pump2 : Pump {
		attribute :>> mass = 45 [kg];
	}
	satisfy pumpMass by pump2;

	verification def <'VER-001'> CablingInspection {
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
		objective {
			verify cabling;
			verify pumpAccess;
		}
	}

	verification def <'VER-002'> MassAnalysis {
		objective {
			verify pumpMass;
			verify motorMass;
		}
	}

	verification def <'VER-003'> TransferTest {
		@TraceLinks { validatedBy = "test:skid/test_transfer.py::test_transfer_rate"; }
		objective {
			verify transferRate;
			verify transferRateDetail;
		}
	}

	metadata def Maintenance {
		doc /* Who maintains a part, how often, with which tools, and after which parts. */
		attribute crew : String;
		attribute intervalDays : Integer;
		attribute isolated : Boolean default = true;
		attribute tools : String [0..*] ordered;
		ref follows : SysML::Usage [0..*];
		attribute storage {
			attribute shelf : Integer;
		}
	}

	part def SparePart {
		doc /* A part the store holds. */
	}
	part <'SPR-001'> sealKit : SparePart {
		doc /* The seals and the grease that replace those of one pump. */
		attribute mass : MassValue = 2 [kg];
		attribute greaseDensity : MassDensityValue = 900 [kg/m^3];
		attribute packedMass : MassValue = 2 [kg] + 300 [g];
		attribute serialNumber : String = "SK-0007";
		attribute inspectionDays : Integer [3] = (30, 90, 365);
		@Maintenance {
			crew = "mechanical";
			intervalDays = 90;
			tools = ("hoist", "torque wrench");
			follows = pump1;
			storage {
				shelf = 4;
			}
		}
	}
}
