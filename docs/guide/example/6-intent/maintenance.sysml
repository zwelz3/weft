package ThermostatMaintenance {
	private import ScalarValues::*;

	metadata def Maintenance {
		attribute crew : String;
		attribute intervalDays : Integer;
	}

	part def Battery;

	part <'BAT-1'> battery : Battery {
		doc /* The cell that powers the display when the mains supply fails. */
		attribute voltage : Real = 1.5;
		attribute tools : String [0..*] ordered = ("screwdriver", "gloves");
		@Maintenance {
			crew = "field service";
			intervalDays = 365;
		}
	}
}
