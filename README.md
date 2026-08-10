# PaperCloak Scout

**The fastest, most advanced proxy collecting and verifying software.**

PaperCloak Scout is a Python-first application for collecting publicly listed proxy candidates, verifying their behavior, filtering results, and presenting useful working endpoints through a modern desktop interface.

This repository is an independent project. It does not contain or import ProxyGather source code.

## Project status

Early development. The first milestone is the foundation and benchmark sprint:

- define the domain models
- build the source registry
- create the scraper and checker contracts
- measure representative workloads
- establish the PaperCloak Compass project trail

## Planned capabilities

- Configurable public source collection
- Generic source strategies for text, HTML, JSON, and paginated APIs
- Isolated handlers for genuinely unusual sources
- Country and CIDR filtering
- Proxy protocol and liveness verification
- Source accuracy and health evidence
- Pause, resume, cancel, and recovery
- CSV, TXT, and JSON export
- Cross-platform Python-first desktop application

## Development principles

- Measure before optimizing.
- Prefer configuration over duplicated source code.
- Treat source-provided country labels as hints, not authority.
- Keep local CIDR matching as the final country check.
- Preserve source provenance and verification evidence.
- Keep the application core independent from the UI shell.
- Use responsible collection practices and respect applicable terms and laws.

## License

PaperCloak Scout is released under the MIT License. See [LICENSE](LICENSE).
