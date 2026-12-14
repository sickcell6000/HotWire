# Pilot B1 low-voltage bench progress

**2026-12-15 · Design review · Hardware validation pending**

B1 is a proposed pair of self-contained low-voltage controllers. The goal is to eliminate manual modem rework for repeatable, isolated bench tests. No boards have been assembled. Manufacture, vehicle connection and power switching remain on hold.

B1 目前有車端與樁端兩套工程設計及離線模擬結果。尚未完成打樣、實機 PLC 互通或充電驗證。兩路低壓訊號僅保留介面，不提供高壓控制。原型未接入 HotWire，也未執行論文的實車或公共站點實驗。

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

## Evidence boundaries for the WOOT 2026 study

The [published study](https://www.usenix.org/conference/woot26/presentation/chen) reports physical experiments. The separate B1 work has no vehicle or station results. The following review questions reflect the defensive discussion in Sections 7.1–7.3 of the paper.

| Review question | Evidence available here | Conclusion |
| --- | --- | --- |
| Does billing reflect an authorized account and scope? | No operator authorization or billing records | Unverified |
| Do independently measured conditions agree with the reported state and permitted energy direction? | Synthetic model values only | Unverified |
| Is cessation independently confirmed? | Model shutdown indicators only | Unverified |

A standalone Rust document-review exercise classified 243 synthetic records across these three questions. It passed eight unit tests. Debug and optimized builds produced identical classifications. These are examples of evidence handling, not a count of charging tests. The review has no connection to a device, billing system or network.

## Engineering checks

A local geometry comparison matched the drill coordinates and sizes against the design for both boards. Stencil release and terminal fit still require review. The pilot simulation screened 12 cases inside its chosen window. Seven capacitive stress cases and five fault cases were outside it. The window is project-specific and provides no certification. Earlier closed protocol-model tests do not establish interoperability or completion of the full application.

## Release status

- [x] Separate EVCC and SECC design drafts
- [x] Offline circuit checks and initial 3D inspection
- [x] Document the distinction between synthetic examples and independent physical evidence
- [ ] Complete the Rust application and verify independent start-up on both physical hosts
- [ ] Confirm vendor parts, fit, harnesses and assembly process
- [ ] Validate a paired low-voltage prototype and record the measurements
- [ ] Complete an independent safety and manufacturing review

The results above describe a separate offline engineering project. They make no claim of protocol conformance, production readiness or integration with the software in this repository. This progress note contains no executable code, board production files or live charging procedure.
