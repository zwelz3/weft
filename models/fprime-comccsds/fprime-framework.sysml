// Derived from Svc/ComQueue/ComQueue.fpp, ComQueueCommands.fppi,
// ComQueueEvents.fppi, ComQueueTelemetry.fppi, and
// Svc/Subtopologies/ComCcsds/ComCcsds.fpp under data/fprime-comccsds/source/
// (nasa/fprime 433db6e, Apache-2.0).
library package Fw {
	private import StandInProfile::*;

	#Interface port def <'Fw.Com'> Com;
	#Interface port def <'Fw.BufferSend'> BufferSend;
	#Interface port def <'Fw.SuccessCondition'> SuccessCondition;
}

library package Svc {
	private import StandInProfile::*;
	private import FprimeDictionary::*;
	private import Fw::*;

	#Interface port def <'Svc.ComDataWithContext'> ComDataWithContext;
	#Interface port def <'Svc.Sched'> Sched;

	part def <'Svc.ComQueue'> ComQueue :> FprimeComponent {
		@Component { bearer = information; }

		out port dataOut : ComDataWithContext;
		in port comStatusIn : SuccessCondition;
		in port comPacketQueueIn : Com[1..*];
		in port bufferQueueIn : BufferSend[1..*];
		out port bufferReturnOut : BufferSend[1..*];
		in port dataReturnIn : ComDataWithContext;
		in port run : Sched;

		item FLUSH_QUEUE : Command;
		item FLUSH_ALL_QUEUES : Command;
		item SET_QUEUE_PRIORITY : Command;

		item QueueOverflow : Event;
		item QueuePriorityChanged : Event;

		item comQueueDepth : TelemetryChannel;
		item buffQueueDepth : TelemetryChannel;
		item comIngressDropped : TelemetryChannel;
		item buffIngressDropped : TelemetryChannel;
		item comManagedDropped : TelemetryChannel;
		item buffManagedDropped : TelemetryChannel;
	}

	part def <'Svc.FrameAccumulator'> FrameAccumulator :> FprimeComponent {
		@Component { bearer = information; }
	}

	part def <'Svc.BufferManager'> BufferManager :> FprimeComponent {
		@Component { bearer = information; }
	}

	part def <'Svc.FprimeRouter'> FprimeRouter :> FprimeComponent {
		@Component { bearer = information; }
	}

	part def <'Svc.ComAggregator'> ComAggregator :> FprimeComponent {
		@Component { bearer = information; }
	}

	part def <'Svc.ComStub'> ComStub :> FprimeComponent {
		@Component { bearer = information; }
	}

	library package Ccsds {
		part def <'Svc.Ccsds.TcDeframer'> TcDeframer :> FprimeComponent {
			@Component { bearer = information; }
		}

		part def <'Svc.Ccsds.SpacePacketDeframer'> SpacePacketDeframer :> FprimeComponent {
			@Component { bearer = information; }
		}

		part def <'Svc.Ccsds.TmFramer'> TmFramer :> FprimeComponent {
			@Component { bearer = information; }
		}

		part def <'Svc.Ccsds.SpacePacketFramer'> SpacePacketFramer :> FprimeComponent {
			@Component { bearer = information; }
		}

		part def <'Svc.Ccsds.ApidManager'> ApidManager :> FprimeComponent {
			@Component { bearer = information; }
		}
	}
}
