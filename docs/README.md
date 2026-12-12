# Docs — Etaxfiler payroll pipeline

[Etaxfiler payroll pipeline](../README.md) › **Docs**

## Part 1 · At a glance

**What it is**

- A backend that turns a messy payroll file into clean, taxed records, and files them with a tax gateway.
- Built as the Etaxfiler internship assessment (Track B), inside its 6–8 hour time box (README, "How I worked").

**Where it stands**

```text
 plan ──▶ scaffold ──▶ tax ──▶ cleaning ──▶ pipeline ──▶ API ──▶ gateway ──▶ CLI/report ──▶ review ──▶ release
  ✔          ✔          ✔         ✔            ✔          ✔        ✔            ✔            ✔         v0.1.0
```

**Next:** the repository goes public, and the link goes to Etaxfiler.

**Blocked:** nothing. My one question to Etaxfiler had no answer by submission; the default stands
([Q-0001](questions/0001-how-are-conflicts-counted.md)).

**Still open:** my review of the decisions together; each was chosen during the build and is marked `proposed`
([decisions](decisions/README.md)).

The precise state, for whoever (or whichever coding agent) picks the work up next:
[scratchpad/NOW.md](scratchpad/NOW.md). The scratchpad also holds the dated working logs of each session.

## Part 2 · Index

| Folder | Holds |
| --- | --- |
| [decisions/](decisions/README.md) | Why the project looks the way it does (D-0001 …) |
| [questions/](questions/README.md) | What is still undecided (Q-0001 …) |
| [problems/](problems/README.md) | What cost time, and what to watch for |
| [architecture/](architecture/README.md) | How one run works and how it is filed with the gateway |
| [research/](research/README.md) | How the brief was read, and what the sample file holds |
| [features/](features/README.md) | The feature map |
| [testing/](testing/README.md) | The critical core and how to run the tests |
| [ci-cd/](ci-cd/README.md) | What CI checks, and when |
| [scratchpad/](scratchpad/NOW.md) | Hand-over between sessions |

