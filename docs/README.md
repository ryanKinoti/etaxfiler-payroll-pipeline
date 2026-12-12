# Docs — Etaxfiler payroll pipeline

[Etaxfiler payroll pipeline](../README.md) › **Docs**

## Part 1 · At a glance

**What it is**

- A backend that turns a messy payroll file into clean, taxed records, and files them with a tax gateway.
- Built as the Etaxfiler internship assessment (Track B), in one 6-hour session.

**Where it stands**

```text
 plan ──▶ scaffold ──▶ tax ──▶ cleaning ──▶ pipeline ──▶ API ──▶ gateway ──▶ CLI/report ──▶ release
  ✔          ✔          ✔         ✔            ✔          ✔        ✔            ✔             …
```

**Next:** Ryan writes the "How I worked" note; then the release, and the repository goes public.

**Blocked:** nothing. One question to Etaxfiler is open, with a default in place
([Q-0001](questions/0001-how-are-conflicts-counted.md)).

**Waits for Ryan:** the "How I worked" note in the README, and the formal review of the proposed decisions
([decisions](decisions/README.md)).

The precise state for agents: [scratchpad/NOW.md](scratchpad/NOW.md).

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

