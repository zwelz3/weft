# F Prime ComCcsds model

A SysML v2 model of F Prime's `ComCcsds` communications subtopology and its `Svc::ComQueue` component, written for [zwelz3/weft#22](https://github.com/zwelz3/weft/issues/22) from the public dataset in [`data/fprime-comccsds/`](../../data/fprime-comccsds/README.md). F Prime publishes no SysML, so the model restates structure that F Prime's FPP files hold.

| File | Content |
|---|---|
| `fprime-dictionary.sysml` | `FprimeDictionary`: the command, telemetry channel, and event entries of an F Prime JSON dictionary, with multiplicities from the dictionary specification's Required column |
| `fprime-framework.sysml` | `Fw` and `Svc`: the port definitions `Svc::ComQueue` uses, `Svc::ComQueue` with its ports and dictionary entries, and the other component definitions `ComCcsds` instantiates |
| `comccsds.sysml` | `ComCcsds`: the eleven component instances, the five topologies, the configuration, and requirements SVC-COMCCSDS-001 to 007 with the `satisfy` claims of F Prime's traceability matrix |
| `comqueue-requirements.sysml` | `ComQueueRequirements`: requirements SVC-COMQUEUE-001 to 013, each satisfied by `ComCcsds::comQueue` |
| `weft.toml` | The IRI bases of the project and of its library packages `FprimeDictionary`, `Fw`, `Svc`, and `Svc::Ccsds` (decision 0009), and of the key kinds `command`, `event`, `telemetry`, `test`, and `commit`, under which the adapters mint the records of `data/fprime-comccsds/` (decision 0013); the repository; and the recorded refs (decision 0010): the branch `main`, marked current, and the baseline tags `fprime-base` at `e655863`, the model without SVC-COMQUEUE-013, and `fprime-capture` at `d61d80f`, the model with it, which re-make the stand-in profile's pair `659059a` and `59fe8e9` on `WeftProfile` ([zwelz3/weft#111](https://github.com/zwelz3/weft/issues/111)). This repository does not hold the two tags; `src/weft/test/test_holons.py` creates them in a clone. The file also names the source holons and the ref each pairs with (decision 0010, References to other sources): `dictionary-fbdc473` and `test-inventory-fbdc473` with `fprime-base`, `dictionary-fa2fe56` and `test-inventory-fbdc473-fprime-capture` with `fprime-capture`, each read from `data/fprime-comccsds/at/` at commit `9423484`, `test-inventory-433db6e` with `main`, and the unpaired test report `test-results-fa2fe56`. The commit of each tag holds a `weft.toml` with the same `[project]`, `[library-package]`, and `[key-kind]` tables, the `[source]` tables of the two source holons paired with that tag, and no `[branch]` or `[tag]` table, so each tag is derived with its own commit's file and pairs with its own sources. The derivation reads the file, together with the profile's `src/weft/library/weft.toml`, with the repository root as the project root |

The model imports `WeftProfile` (`src/weft/library/WeftProfile.sysml`, [docs/profile.md](../../docs/profile.md)) for the Component and Interface stereotypes, so the profile's shapes in `src/weft/shapes/weft-profile.ttl` apply to it. With the standard library of the pinned toolkit, the check passes with no finding:

```sh
sysmlv2 check --strict --lib <sysml.library dir> \
  src/weft/library/WeftProfile.sysml models/fprime-comccsds/*.sysml
```

## License and attribution

The model is derived from F Prime ([nasa/fprime](https://github.com/nasa/fprime)) at commit `433db6e24b6509130ff50ebf7d27920ab60b04e8`, which is distributed under the Apache License 2.0. F Prime's license and notice files are in [`data/fprime-comccsds/source/LICENSE.txt`](../../data/fprime-comccsds/source/LICENSE.txt) and [`data/fprime-comccsds/source/NOTICE.txt`](../../data/fprime-comccsds/source/NOTICE.txt). The requirement text and rationale are copied unchanged; the structure is restated in SysML v2 from the FPP files and design documents named at the top of each file. The notice restricts use of the names Caltech and the Jet Propulsion Laboratory to endorse derived products, and this model states no endorsement.
