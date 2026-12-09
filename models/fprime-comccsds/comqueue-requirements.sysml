// Derived from Svc/ComQueue/docs/sdd.md under data/fprime-comccsds/source/
// (nasa/fprime 433db6e, Apache-2.0). Requirement text, rationale, and
// verification method are copied from data/fprime-comccsds/requirements.csv.
// Each requirement is satisfied by ComCcsds::comQueue, the Svc::ComQueue
// instance its `component` column names.
package ComQueueRequirements {
	private import ModelingMetadata::*;
	private import VerificationCases::*;
	private import Svc::*;

	requirement <'SVC-COMQUEUE-001'> queueIncomingBuffers {
		doc /* `Svc::ComQueue` shall queue `Fw::Buffer` and `Fw::ComBuffer` received on incoming ports. */
		subject queue : ComQueue;
		@Rationale { text = "The purpose of the queue is to store messages."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy queueIncomingBuffers by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-002'> sendOneBufferOnSuccess {
		doc /* `Svc::ComQueue` shall output exactly one `Fw::Buffer` (wrapping the queued data units) on a received `Fw::Success::SUCCESS` signal. `Fw::Success::SUCCESS` is valid at start-up (to initiate flow), in response to a sent message, or after a previous `Fw::Success::FAILURE` (to indicate recovery). */
		subject queue : ComQueue;
		@Rationale { text = "`Svc::ComQueue` obeys the [communication adapter interface protocol](../../../docs/reference/communication-adapter-interface.md#communication-queue-protocol)."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy sendOneBufferOnSuccess by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-003'> pauseOnFailure {
		doc /* `Svc::ComQueue` shall pause sending on `Fw::Success::FAILURE` and resume on the next `Fw::Success::SUCCESS` signal. */
		subject queue : ComQueue;
		@Rationale { text = "`Svc::ComQueue` should not send to a failing communication adapter."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy pauseOnFailure by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-004'> configurablePortCount {
		doc /* `Svc::ComQueue` shall have a configurable number of `Fw::Com` and `Fw::Buffer` input ports. */
		subject queue : ComQueue;
		@Rationale { text = "`Svc::ComQueue` should be adaptable for a number of projects."; }
		@VerificationMethod { kind = VerificationMethodKind::inspect; }
	}
	satisfy configurablePortCount by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-005'> sendNextPriorityMessage {
		doc /* `Svc::ComQueue` shall select and send the next priority `Fw::Buffer` and `Fw::ComBuffer` message in response to `Fw::Success::SUCCESS`. */
		subject queue : ComQueue;
		@Rationale { text = "`Svc::ComQueue` obeys the [communication adapter interface protocol](../../../docs/reference/communication-adapter-interface.md#communication-queue-protocol)."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy sendNextPriorityMessage by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-006'> telemeterQueueDepths {
		doc /* `Svc::ComQueue` shall periodically telemeter the number of queued messages per-port in response to a `run` port invocation. */
		subject queue : ComQueue;
		@Rationale { text = "`Svc::ComQueue` should provide useful telemetry."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy telemeterQueueDepths by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-007'> reportQueueOverflow {
		doc /* `Svc::ComQueue` shall emit a queue overflow event for a given port when the configured depth is exceeded. Messages shall be discarded. */
		subject queue : ComQueue;
		@Rationale { text = "`Svc::ComQueue` needs to indicate off-nominal events."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy reportQueueOverflow by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-008'> roundRobinSamePriority {
		doc /* `Svc::ComQueue` shall implement a round robin approach to balance between ports of the same priority. */
		subject queue : ComQueue;
		@Rationale { text = "Allows projects to balance between a set of queues of similar priority."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy roundRobinSamePriority by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-009'> throttleOverflowEvents {
		doc /* `Svc::ComQueue` shall keep track and throttle queue overflow events per port. */
		subject queue : ComQueue;
		@Rationale { text = "Prevents a flood of queue overflow events."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy throttleOverflowEvents by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-010'> returnBufferOwnership {
		doc /* `Svc::ComQueue` shall return ownership of incoming buffers once they have been enqueued. */
		subject queue : ComQueue;
		@Rationale { text = "Memory management"; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy returnBufferOwnership by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-011'> flushCommand {
		doc /* `Svc::ComQueue` shall provide a command to flush queued items. */
		subject queue : ComQueue;
		@Rationale { text = "Queue management"; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy flushCommand by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-012'> acceptZeroDepth {
		doc /* `Svc::ComQueue` shall accept a configured depth of 0 for a port, allocating no storage for that queue and treating any message received on that port as an overflow. */
		subject queue : ComQueue;
		@Rationale { text = "Deployments may leave a port unused (e.g. no file downlink) without allocating memory or crashing."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy acceptZeroDepth by ComCcsds::comQueue;

	requirement <'SVC-COMQUEUE-013'> reportDropCounts {
		doc /* `Svc::ComQueue` shall report cumulative, per-port message drops caused by async ingress and managed queue overflow separately, including both overflow policies and disabled queues. */
		subject queue : ComQueue;
		@Rationale { text = "Provide observability without generating additional messages during ingress saturation."; }
		@VerificationMethod { kind = VerificationMethodKind::test; }
	}
	satisfy reportDropCounts by ComCcsds::comQueue;
}
