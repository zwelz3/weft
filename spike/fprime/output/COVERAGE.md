# Step 5 export coverage

41 definitions declared in the model JSON, 36 exported as `owl:Class`.

| Metaclass | Name | Exported as |
|---|---|---|
| AttributeDefinition | BearerKind | owl:Class |
| MetadataDefinition | Component | owl:Class |
| MetadataDefinition | Interface | owl:Class |
| MetadataDefinition | Process | owl:Class |
| PartDefinition | SpacePacketFraming | owl:Class |
| PartDefinition | SpacePacket | owl:Class |
| PartDefinition | TmTcFraming | owl:Class |
| PartDefinition | FramingSubtopology | owl:Class |
| PartDefinition | Subtopology | owl:Class |
| AttributeDefinition | ComCcsdsConfiguration | owl:Class |
| PartDefinition | FprimeComponent | owl:Class |
| EnumerationDefinition | TelemetryUpdateKind | owl:Class |
| EnumerationDefinition | EventSeverity | owl:Class |
| EnumerationDefinition | CommandKind | owl:Class |
| EnumerationDefinition | QueueFullBehavior | owl:Class |
| PortDefinition | Com | owl:Class |
| ConjugatedPortDefinition | ~Com | owl:Class |
| PortDefinition | BufferSend | owl:Class |
| ConjugatedPortDefinition | ~BufferSend | owl:Class |
| PortDefinition | SuccessCondition | owl:Class |
| ConjugatedPortDefinition | ~SuccessCondition | owl:Class |
| PortDefinition | ComDataWithContext | owl:Class |
| ConjugatedPortDefinition | ~ComDataWithContext | owl:Class |
| PortDefinition | Sched | owl:Class |
| ConjugatedPortDefinition | ~Sched | owl:Class |
| PartDefinition | ComQueue | owl:Class |
| PartDefinition | FrameAccumulator | owl:Class |
| PartDefinition | BufferManager | owl:Class |
| PartDefinition | FprimeRouter | owl:Class |
| PartDefinition | ComAggregator | owl:Class |
| PartDefinition | ComStub | owl:Class |
| PartDefinition | TcDeframer | owl:Class |
| PartDefinition | SpacePacketDeframer | owl:Class |
| PartDefinition | TmFramer | owl:Class |
| PartDefinition | SpacePacketFramer | owl:Class |
| PartDefinition | ApidManager | owl:Class |
| FeatureMembership | Component.bearer | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.comQueue | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.commsBufferManager | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.fprimeRouter | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.spacePacketDeframer | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.spacePacketFramer | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.apidManager | owl:ObjectProperty |
| FeatureMembership | SpacePacketFraming.aggregator | owl:ObjectProperty |
| FeatureMembership | SpacePacket.comStub | owl:ObjectProperty |
| FeatureMembership | TmTcFraming.framer | owl:ObjectProperty |
| FeatureMembership | TmTcFraming.tcDeframer | owl:ObjectProperty |
| FeatureMembership | TmTcFraming.frameAccumulator | owl:ObjectProperty |
| FeatureMembership | Subtopology.comStub | owl:ObjectProperty |
| FeatureMembership | ComQueue.dataOut | owl:ObjectProperty |
| FeatureMembership | ComQueue.comStatusIn | owl:ObjectProperty |
| FeatureMembership | ComQueue.comPacketQueueIn | owl:ObjectProperty |
| FeatureMembership | ComQueue.bufferQueueIn | owl:ObjectProperty |
| FeatureMembership | ComQueue.bufferReturnOut | owl:ObjectProperty |
| FeatureMembership | ComQueue.dataReturnIn | owl:ObjectProperty |
| FeatureMembership | ComQueue.run | owl:ObjectProperty |

## Not exported

| Metaclass | Identifier | Why |
|---|---|---|
| ItemDefinition | FormalParameter | metaclass not handled by this exporter |
| ItemDefinition | DictionaryEntry | metaclass not handled by this exporter |
| ItemDefinition | Command | metaclass not handled by this exporter |
| ItemDefinition | TelemetryChannel | metaclass not handled by this exporter |
| ItemDefinition | Event | metaclass not handled by this exporter |
| FeatureMembership | ComCcsdsConfiguration.baseId | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.comQueueQueueSize | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.aggregatorQueueSize | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.comQueueStackSize | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.aggregatorStackSize | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.comQueuePriority | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.aggregatorPriority | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.eventsQueueDepth | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.tlmQueueDepth | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.fileQueueDepth | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.eventsQueuePriority | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.tlmQueuePriority | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.fileQueuePriority | feature's type is not an exported class (scalar-valued or untyped) |
| FeatureMembership | ComCcsdsConfiguration.enablePacketSpanning | feature's type is not an exported class (scalar-valued or untyped) |
