# Contributing to PHŌNĒ

1. Read [AGENTS.md](AGENTS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) before modifying code.
2. Keep speech infrastructure strictly decoupled from UI shells (`ADR-002`).
3. Never commit model weights, generated WAV files, pairing tokens, or user transcripts.
4. Run `.\scripts\ajphone.ps1 check` and ensure every contract, unit, integration, security, and build check passes before opening a pull request.
5. Update `docs/STATUS.md` using only the approved status classifications (`Proposed`, `Investigating`, `Scaffolded`, `Implemented`, `Tested`, `Verified`, `Blocked`, `Deferred`).
