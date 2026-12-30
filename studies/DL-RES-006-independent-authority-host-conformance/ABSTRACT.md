# Independent Authority, Scoped Custody, and Cross-Host Conformance Protocol (Including OpenComputer Follow-On)

**Study ID:** `DL-RES-006`  
**Author:** Alex H. Raber, Decapod Labs  
**Status:** `planned_not_executed` (Reusable cross-host conformance protocol defined under `DecapodLabs/decapod#2855`; OpenComputer comparative experiments have NOT been executed and zero results are claimed)  
**Peer-Reviewed:** No  
**Source Apparatus:** [DecapodLabs/decapod](https://github.com/DecapodLabs/decapod) (`#2855`, `#2852`–`#2854`), [DecapodLabs/memoria](https://github.com/DecapodLabs/memoria) (`#306`), and [DecapodLabs/dactyl](https://github.com/DecapodLabs/dactyl) (`#158`)

## Abstract

`DL-RES-006` defines a platform-agnostic cross-host conformance protocol for testing whether independent governance authority, scoped custody, and epistemic continuity persist across arbitrary third-party execution hosts without embedding host-specific adapters into the governance kernel. Grounded in a strict four-class enforcement hierarchy ($\mathcal{E}_1$ cooperative compliance, $\mathcal{E}_2$ host-mediated witness detection, $\mathcal{E}_3$ local OS/OCI confinement, $\mathcal{E}_4$ independently administered remote enforcement) and explicit transport-versus-durability separation (`DecapodLabs/dactyl#158`: `DirectResponse` vs. `ServerReadback`), the protocol mandates frozen disposable fixtures, read-only external behavior oracles, matched three-arm control profiles, and a five-state trial taxonomy (`pass`, `fail`, `blocked`, `unsupported`, `not_run`). The planned comparative execution-host study targeting OpenComputer (`DecapodLabs/decapod#2855`, `#2852`–`#2854`, `memoria#306`) is strictly `planned_not_executed`; zero OpenComputer runs have been conducted and no claims are asserted in advance of verified evidence.
