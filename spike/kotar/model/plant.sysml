// Pump skid for the Kotar round-trip spike (zwelz3/weft#13).
// Derived from models/profile-corpus on the profile branch.
package Plant {
	private import ISQ::*;
	private import SI::*;
	private import WeftProfile::*;


	attribute firmware : BearerKind;   // a bearer value declared outside the profile

	/* Interfaces come first in this file, ahead of the components. */
	package Interfaces {
		port def <'IF-001'> FluidPort {
			@Interface;
		}

		interface def <'IF-002'> FluidLink {
			@Interface;
			end <'IF-003'> inlet : FluidPort { @Interface; }
			end outlet : FluidPort;
		}
	}

	package Components {
		private import Interfaces::*;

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
		part def <'CMP-004'> ControlLaw { @Component { bearer = information; } }
		part def <'CMP-005'> BootLoader {
			@Component { bearer = firmware; }
		}

		// Spare parts are not stereotyped.
		part def Gasket;
		part def Valve;
	}

	part def <'CMP-006'> Skid {
		private import Components::*;
		private import Interfaces::*;

		part <'CMP-007'> pump : Pump {
			@Component { bearer = material; }
		}
		part tank : Tank;
		part controller : PumpController;
		interface <'IF-005'> supply : FluidLink connect pump.outlet to tank.inlet {
			@Interface;
		}
	}

	#Process action def <'PRC-001'> TransferFluid;
}
