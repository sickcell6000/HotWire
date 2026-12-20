# Pilot B2-Z low-voltage bench review

**20 December 2026 · Design review and supplier estimates only · Fabrication on hold**

The [B1 progress note](pilot-b1-progress.md) describes the earlier revision of the separate Pilotra bench project. B2-Z retains two independent boards, one for the vehicle side and one for the station side. Each design includes a Linux compute module and a role-specific PLC module. The intended build no longer needs parts recovered from a consumer modem.

## What the offline checks showed

| Area | Result | Limitation |
| --- | --- | --- |
| CAD and assembly | Both board designs cleared the configured electrical, routing, connectivity and schematic-to-board checks. Assembly review covered 420 physical items across the pair. | The two PLC variants share a footprint. A separate part-number check caught the swapped pair. Receiving inspection still matters. |
| Power | All 3,888 steady-state cases at a modeled 6.75 W host load met the base screen. A load step before settling reached about 4.741 V, below the 4.75 V screen. A finer numerical run reproduced it. | Initial charge and timing changed the outcome. The contact current, startup, shutdown and thermal limits need measurements. No operating rating has been assigned. |
| Local harnesses | Eight variants gave 65,016 distinct continuity maps after removing equivalent permutations within each variant. The checker accepted the eight expected maps. | 328 incorrect maps still showed the expected local code. Each loose harness needs an independent continuity check. |
| Control pilot | 118 of 120 low-frequency cases met both state checks at both ends. Two high-capacitance cases missed the state B screen. | The model uses prescribed low-voltage signals. It does not exercise a PLC carrier or a physical cable. |
| Rust reference | The isolated session and sampling checks reproduced 26 reference files. The DIN 70121 and ISO 15118-2 comparison set contains 22 sessions and 1,860 request/reply pairs. | The reference sessions are separate from the B2-Z hardware checks. Hardware interoperability and protocol conformance remain open. |

## Before a build

- Confirm the role-specific parts, module revisions, assembly tolerances, proposed stack-up and filled vias with suppliers.
- Review the transient and thermal exceptions and define acceptance limits for a current-limited, isolated, low-voltage fixture.
- Verify host boot and update recovery, both physical modem interfaces, and paired communication on actual samples in that order.

No physical charging system was connected. This is a progress record only. It contains no fabrication package, firmware, executable or change to the software in this repository.

## 中文摘要

兩張板均規劃獨立主機與車用 PLC。現階段可做製程審查與估價，尚未放行打樣。6.75 W 的直流試算通過，但加載前未穩定時仍有欠壓反例。另有 328 種線尾錯接仍能顯示正確鍵碼，組裝前要逐點確認導通。離線通訊重播與雙板實測分開驗收。本次更新只包含進度文件。
