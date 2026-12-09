// Not derived from F Prime. F Prime has no verification case: its FPP files
// and design documents state no element that this package restates. Weft adds
// the case to express Svc::ComQueue's existing unit tests in the model. The
// test identifiers are the 26 rows of
// data/fprime-comccsds/at/fbdc473/trace/tests.csv (nasa/fprime fbdc473, the
// parent of fa2fe56, Apache-2.0).
package ComQueueVerification {
	private import WeftProfile::*;
	private import Svc::*;

	verification comQueueUnitTests {
		doc /*
		 * Added by Weft, not restated from F Prime's FPP: the unit tests of
		 * Svc::ComQueue at F Prime commit fbdc473, the parent of fa2fe56, with
		 * ComCcsds::comQueue as their subject. The case verifies no requirement.
		 */
		subject queue : ComQueue = ComCcsds::comQueue;
		objective {
			doc /* Exercise ComCcsds::comQueue as its existing unit tests do. */
		}
		@TraceLinks {
			validatedBy = (
				"test:Nominal.Send",
				"test:Nominal.Flush",
				"test:OffNominal.FlushInvalidIndex",
				"test:Nominal.FlushAll",
				"test:Nominal.Pause",
				"test:Nominal.Priority",
				"test:Nominal.ExternalQueueOverflow",
				"test:Nominal.InternalQueueOverflow",
				"test:Nominal.DepthZeroQueue",
				"test:OffNominal.AllQueuesDisabled",
				"test:Nominal.ReadyFirst",
				"test:Nominal.ContextData",
				"test:QueueModes.FIFOMode",
				"test:QueueModes.LIFOMode",
				"test:OverflowModes.DropNewest",
				"test:OverflowModes.DropOldest",
				"test:CombinedModes.LIFOWithDropOldest",
				"test:BufferQueueModes.FIFOMode",
				"test:BufferQueueModes.LIFOMode",
				"test:BufferQueueOverflowModes.DropOldest",
				"test:Commands.SetQueuePriority",
				"test:Commands.SetQueuePriorityInvalidIndex",
				"test:Commands.SetQueuePriorityInvalidBufferIndex",
				"test:Commands.SetQueuePriorityNegativeIndex",
				"test:Commands.SetQueuePriorityInvalidPriority",
				"test:Commands.SetQueuePriorityNegativePriority"
			);
		}
	}
}
