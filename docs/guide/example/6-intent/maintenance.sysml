package ThermostatMaintenance {
	private import ISQ::*;
	private import SI::*;
	private import ScalarValues::*;

	metadata def Maintenance {
		attribute crew : String;
		attribute intervalDays : Integer;
	}

	part def Battery;

	part <'BAT-1'> battery : Battery {
		doc /* The cell that powers the display when the mains supply fails. */
		attribute cells : Integer = 2;
		attribute mass : MassValue = 23 [g];
		attribute specificEnergy : SpecificEnergyValue = 160 [W*h/kg];
		attribute tools : String [0..*] ordered = ("screwdriver", "gloves");
		@Maintenance {
			crew = "field service";
			intervalDays = 365;
		}
	}
}
