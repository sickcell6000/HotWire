# Pilot B1 low-voltage bench progress

**2026-12-15 · Design review · Hardware validation pending**

B1 is a proposed pair of self-contained low-voltage controllers. The goal is to eliminate manual modem rework for repeatable, isolated bench tests. No boards have been assembled. Manufacture, vehicle connection and power switching remain on hold.

B1 目前有車端與樁端兩套工程設計及離線模擬結果。尚未完成打樣、實機 PLC 互通或充電驗證。兩路低壓訊號僅保留介面，不提供高壓控制。

## Scope

| Design goal | EVCC | SECC |
| --- | --- | --- |
| Host and communication | Dedicated Linux host and onboard PLC | Dedicated Linux host and onboard PLC |
| Power | Individual USB-C PD input | Individual USB-C PD input |
| Low-voltage connections | Pilot sensing and replaceable inlet harness | Pilot generation and sensing, replaceable tethered cable harness |
| Auxiliary signals | Harness identification and status | Harness identification, status and two reserved low-voltage signal pairs |

The design targets separate CCS1 and CCS2 harnesses. Final pin assignments at the cable end depend on the selected hardware. The signal reference cannot serve as a protective earth conductor. The reserved pairs have no assigned load. There is no high-voltage output or contactor driver.

## Evidence from the local engineering model

| Check | Current observation | Remaining work |
| --- | --- | --- |
| Schematic and PCB | Both KiCad projects report zero ERC and DRC violations and zero unrouted pads. | Independent review of the circuit, tolerances, footprint dimensions and factory capabilities. |
| Mechanical fit | No component-to-component intersections in the nominal models. Two EVCC headers and five SECC headers need a pin-to-hole fit check. | Inspect the actual terminals, assembled stack, plug access and cable clearances. |
| Pilot and proximity | The simulator covers 24 pilot scenarios and 30 proximity operating points. Some stress conditions fall outside the model's acceptance window. | Compare waveforms to calibrated measurements on an isolated low-voltage fixture. |
| Power | Ten DC operating cases across both boards, including deliberately over-budget loads. | Confirm negotiation, start-up, load steps, ripple and temperature on assembled hardware. |
| PLC | A module is represented in each design. | Verify supply, module configuration, coupling and link stability on a pair of owned prototypes. |

## Release status

- [x] Separate EVCC and SECC design drafts
- [x] Offline circuit checks and initial 3D inspection
- [ ] Complete the Rust application and verify independent start-up on both physical hosts
- [ ] Confirm vendor parts, fit, harnesses and assembly process
- [ ] Validate a paired low-voltage prototype and record the measurements
- [ ] Complete an independent safety and manufacturing review

The results above describe a separate offline engineering project. They make no claim of protocol conformance, production readiness or integration with the software in this repository. This progress note contains no executable code, board production files or live charging procedure.
