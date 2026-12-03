// Derived from Svc/Subtopologies/ComCcsds/ComCcsds.fpp,
// ComCcsdsConfig/ComCcsdsConfig.fpp, and docs/sdd.md under
// data/fprime-comccsds/source/ (nasa/fprime 433db6e, Apache-2.0). Requirement
// text, rationale, and verification method are copied from
// data/fprime-comccsds/requirements.csv; the satisfy claims follow
// data/fprime-comccsds/trace/satisfied-by.csv.
package ComCcsds {
	private import ScalarValues::*;
	private import ModelingMetadata::*;
	private import VerificationCases::*;
	private import StandInProfile::*;
	private import Svc::*;
	private import Svc::Ccsds::*;

	part <'ComCcsds.comQueue'> comQueue : ComQueue;
	part <'ComCcsds.frameAccumulator'> frameAccumulator : FrameAccumulator;
	part <'ComCcsds.commsBufferManager'> commsBufferManager : BufferManager;
	part <'ComCcsds.fprimeRouter'> fprimeRouter : FprimeRouter;
	part <'ComCcsds.tcDeframer'> tcDeframer : TcDeframer;
	part <'ComCcsds.spacePacketDeframer'> spacePacketDeframer : SpacePacketDeframer;
	part <'ComCcsds.aggregator'> aggregator : ComAggregator;
	part <'ComCcsds.framer'> framer : TmFramer;
	part <'ComCcsds.spacePacketFramer'> spacePacketFramer : SpacePacketFramer;
	part <'ComCcsds.apidManager'> apidManager : ApidManager;
	part <'ComCcsds.comStub'> comStub : ComStub;

	package Topologies {
		part def <'ComCcsds.SpacePacketFraming'> SpacePacketFraming {
			@Component { bearer = information; }
			ref part comQueue : ComQueue = ComCcsds::comQueue;
			ref part commsBufferManager : BufferManager = ComCcsds::commsBufferManager;
			ref part fprimeRouter : FprimeRouter = ComCcsds::fprimeRouter;
			ref part spacePacketDeframer : SpacePacketDeframer = ComCcsds::spacePacketDeframer;
			ref part spacePacketFramer : SpacePacketFramer = ComCcsds::spacePacketFramer;
			ref part apidManager : ApidManager = ComCcsds::apidManager;
			ref part aggregator : ComAggregator = ComCcsds::aggregator;
		}

		part def <'ComCcsds.SpacePacket'> SpacePacket :> SpacePacketFraming {
			ref part comStub : ComStub = ComCcsds::comStub;
		}

		part def <'ComCcsds.TmTcFraming'> TmTcFraming {
			@Component { bearer = information; }
			ref part framer : TmFramer = ComCcsds::framer;
			ref part tcDeframer : TcDeframer = ComCcsds::tcDeframer;
			ref part frameAccumulator : FrameAccumulator = ComCcsds::frameAccumulator;
		}

		part def <'ComCcsds.FramingSubtopology'> FramingSubtopology :> SpacePacketFraming, TmTcFraming;

		part def <'ComCcsds.Subtopology'> Subtopology :> FramingSubtopology {
			ref part comStub : ComStub = ComCcsds::comStub;
		}
	}

	part <'ComCcsds.SpacePacketFraming'> spacePacketFraming : Topologies::SpacePacketFraming;
	part <'ComCcsds.SpacePacket'> spacePacket : Topologies::SpacePacket;
	part <'ComCcsds.TmTcFraming'> tmTcFraming : Topologies::TmTcFraming;
	part <'ComCcsds.FramingSubtopology'> framingSubtopology : Topologies::FramingSubtopology;
	part <'ComCcsds.Subtopology'> subtopology : Topologies::Subtopology;

	attribute def ComCcsdsConfiguration {
		attribute baseId : Integer;
		attribute comQueueQueueSize : Integer;
		attribute aggregatorQueueSize : Integer;
		attribute comQueueStackSize : Integer;
		attribute aggregatorStackSize : Integer;
		attribute comQueuePriority : Integer;
		attribute aggregatorPriority : Integer;
		attribute eventsQueueDepth : Integer;
		attribute tlmQueueDepth : Integer;
		attribute fileQueueDepth : Integer;
		attribute eventsQueuePriority : Integer;
		attribute tlmQueuePriority : Integer;
		attribute fileQueuePriority : Integer;
		attribute enablePacketSpanning : Boolean;
	}

	attribute <'ComCcsdsConfig'> comCcsdsConfig : ComCcsdsConfiguration {
		attribute :>> baseId = 33554432;
		attribute :>> comQueueQueueSize = 50;
		attribute :>> aggregatorQueueSize = 10;
		attribute :>> comQueueStackSize = 65536;
		attribute :>> aggregatorStackSize = 65536;
		attribute :>> comQueuePriority = 29;
		attribute :>> aggregatorPriority = 30;
		attribute :>> eventsQueueDepth = 200;
		attribute :>> tlmQueueDepth = 500;
		attribute :>> fileQueueDepth = 100;
		attribute :>> eventsQueuePriority = 0;
		attribute :>> tlmQueuePriority = 2;
		attribute :>> fileQueuePriority = 1;
		attribute :>> enablePacketSpanning = false;
	}

	requirement <'SVC-COMCCSDS-001'> ccsdsFramer {
		doc /* Provide a **CCSDS framer** to convert COM buffers into CCSDS frames for downlink. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy ccsdsFramer by spacePacketFramer;
	satisfy ccsdsFramer by framer;

	requirement <'SVC-COMCCSDS-002'> ccsdsDeframingPath {
		doc /* Provide a **CCSDS deframing path** to parse incoming CCSDS frames into COM buffers for uplink. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy ccsdsDeframingPath by frameAccumulator;

	requirement <'SVC-COMCCSDS-003'> packetRouter {
		doc /* Provide an F´ **router** to route deframed packets (e.g., commands/files) into the flight software. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy packetRouter by fprimeRouter;

	requirement <'SVC-COMCCSDS-004'> comStubVariant {
		doc /* Provide a **subtopology variant that supplies `Svc::ComStub`** designed to connect to a ByteStream driver. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy comStubVariant by subtopology;

	requirement <'SVC-COMCCSDS-005'> externalComInterfaceVariant {
		doc /* Provide a **subtopology variant that expects an external `Svc::ComInterface`** supplied by the deployment. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy externalComInterfaceVariant by framingSubtopology;

	requirement <'SVC-COMCCSDS-006'> configurableInstanceProperties {
		doc /* Support **configurable instance properties** (IDs, queue sizes, stack sizes, priorities, CPU affinities, aggregation size, packet spanning) via `ComCcsdsConfig`. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy configurableInstanceProperties by comCcsdsConfig;

	requirement <'SVC-COMCCSDS-007'> composableLayerTopologies {
		doc /* Provide **composable layer topologies**: a Space Packet packet layer (`SpacePacketFraming`, `SpacePacket`) and a TM/TC transfer frame layer (`TmTcFraming`), from which the full stack is composed. */
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy composableLayerTopologies by spacePacketFraming;
	satisfy composableLayerTopologies by spacePacket;
	satisfy composableLayerTopologies by tmTcFraming;
}
