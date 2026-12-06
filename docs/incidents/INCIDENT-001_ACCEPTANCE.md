# INCIDENT-001 — Human Operator Acceptance Gate (`Section 19`)

**Status:** **PENDING HUMAN OPERATOR EXECUTION** (INCIDENT-001 remains **OPEN** until all items below are signed off after owner authorizes controlled restart in Manual mode.)

| # | Acceptance Check | Expected Result | Operator Sign-Off | Notes |
|---|---|---|---|---|
| 1 | Start Menu launches visible desktop app | Clicking **Start -> PHONE** opens centered AJDS dark Control Center (`no Vite`) | `[ ] PASS / [ ] FAIL` | |
| 2 | Control Center is interactive | All tabs (**Overview**, **Listening Modes**, **Sessions**, **Speech Queue**, **Audio**, **Voices**) respond cleanly | `[ ] PASS / [ ] FAIL` | |
| 3 | Startup mode is **Manual** | Header displays `MODE: MANUAL` and `Auto: OFF` | `[ ] PASS / [ ] FAIL` | |
| 4 | No unexpected speech occurs | Running unrelated Codex/Claude sessions produces **zero** automatic speech | `[ ] PASS / [ ] FAIL` | |
| 5 | Speak test produces audible output | Clicking **Speak** on Overview speaks cleanly through selected audio output | `[ ] PASS / [ ] FAIL` | |
| 6 | Bluetooth headset selection works | Selecting headset in **Audio** routes speech cleanly to headset | `[ ] PASS / [ ] FAIL` | |
| 7 | Master Mute works immediately | Clicking **Master Mute** (or `ajphone mute` / `Ctrl+Alt+M`) silences active speech & keeps queue at `0` | `[ ] PASS / [ ] FAIL` | |
| 8 | Stop & Clear works immediately | Clicking **Stop & Clear** (or `ajphone stop --clear` / `Ctrl+Alt+S`) stops active audio & empties queue | `[ ] PASS / [ ] FAIL` | |
| 9 | Queue remains bounded | Rapid incoming turns never exceed `10` queued / `120 s` estimated duration | `[ ] PASS / [ ] FAIL` | |
| 10 | CLI works from fresh PowerShell | Opening a brand-new PowerShell and running `ajphone status` / `ajphone stop --clear` works without PATH hacks | `[ ] PASS / [ ] FAIL` | |
| 11 | Single Codex session selected | Focusing one Codex session in **Sessions** speaks ONLY that session | `[ ] PASS / [ ] FAIL` | |
| 12 | Unrelated sessions remain silent | Other active Codex/Claude/subagent sessions appear as suppressed in **Sessions** and stay silent | `[ ] PASS / [ ] FAIL` | |
| 13 | Selected Codex response spoken once | Completed turn speaks once (no duplicates, no streaming partials) | `[ ] PASS / [ ] FAIL` | |
| 14 | Hex interrupts playback cleanly | Starting Hex dictation pauses PHŌNĒ immediately without acoustic self-capture | `[ ] PASS / [ ] FAIL` | |
| 15 | Manual stop / mute respected | Ending Hex dictation NEVER resumes playback after manual stop or master mute | `[ ] PASS / [ ] FAIL` | |
| 16 | Claude integration toggleable | Subscribing/unsubscribing or muting Claude session/source works independently | `[ ] PASS / [ ] FAIL` | |
| 17 | Closing vs exiting vs shutdown | Window close hides to tray; tray **Exit Desktop** keeps runtime; **Shutdown Speech Runtime** / `ajphone shutdown` stops port `7865` cleanly | `[ ] PASS / [ ] FAIL` | |
| 18 | Resource consumption stable | Runtime stays near ~210–250 MB RSS and <1% idle CPU | `[ ] PASS / [ ] FAIL` | |
