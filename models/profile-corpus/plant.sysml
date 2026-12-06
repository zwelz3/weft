package Plant {
	private import ISQ::*;
	private import SI::*;
	private import WeftProfile::*;

	attribute firmware : BearerKind;

	port def <'IF-001'> FluidPort {
		@Interface;
	}

	interface def <'IF-002'> FluidLink {
		@Interface;
		end <'IF-003'> inlet : FluidPort {
			@Interface;
		}
		end outlet : FluidPort;
	}

	individual interface def <'IF-004'> CableC7 :> FluidLink {
		@Interface;
	}

	part def <'CMP-001'> Pump {
		@Component { bearer = material; }
		attribute mass : MassValue;
		port outlet : FluidPort;
	}

	part def <'CMP-002'> Tank {
		@Component { bearer = material; }
		port inlet : FluidPort;
	}

	part def <'CMP-003'> PumpController {
		@Component { bearer = (material, information); }
	}

	part def <'CMP-004'> ControlLaw {
		@Component { bearer = information; }
	}

	part def <'CMP-005'> BootLoader {
		@Component { bearer = firmware; }
	}

	part def <'CMP-006'> Skid {
		part <'CMP-007'> pump : Pump {
			@Component { bearer = material; }
		}
		part tank : Tank;
		part controller : PumpController;
		part <'CMP-008'> chassis {
			@Component { bearer = material; }
		}
		interface <'IF-005'> supply : FluidLink connect pump.outlet to tank.inlet {
			@Interface;
		}
		individual interface <'IF-006'> cableC7 : CableC7 connect pump.outlet to tank.inlet {
			@Interface;
		}
	}

	#Process action def <'PRC-001'> TransferFluid;
}
