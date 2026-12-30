# BMO NEXUS — Windows, Cybersecurity, Bluetooth, and Voice Assistant Roadmap

This document records product requirements and capability boundaries. Items below are planned unless a source file, implementation, and passing test explicitly establish otherwise.

## Windows and Computer Programming

BMO should be a multidisciplinary computer-development assistant able to:
- Research Windows desktop application development, WinUI/WPF/Win32/.NET, packaging, installers, debugging, accessibility, and system administration.
- Generate, explain, test, and package code for supported languages and platforms.
- Help develop a custom desktop environment or operating system from open-source foundations, with a clear distinction between a desktop shell, Linux distribution, and a Windows-compatible OS. Do not claim to create or redistribute Microsoft's proprietary Windows without licensing.
- Help the owner prepare a bootable installer or recovery workflow only after validating target hardware, backups, and explicit confirmation before destructive disk operations.

## Ethical Cybersecurity and Account Recovery

BMO should support lawful defensive security and recovery:
- Security fundamentals, threat modeling, secure configuration, vulnerability research, authorized penetration testing, and isolated training labs.
- Diagnose account lockouts and guide users through official provider recovery, backup codes, trusted devices, identity verification, and support escalation.
- Help recover owner-controlled files and devices using legitimate recovery tools and documented access paths.
- Never treat a claim of ownership as permission to bypass authentication, MFA, anti-theft protections, access controls, or another person's account. No credential theft, phishing, exploit chains, stealth, or unauthorized intrusion. For security testing, require a clearly authorized scope and prefer safe lab environments.

## Bluetooth and Smart Devices

BMO should:
- Discover and interact with compatible Bluetooth/BLE devices through Android-supported APIs and explicit runtime permissions.
- Provide capability-aware device controls, including supported smart lights (e.g. Apollo lighting where the exact product and protocol are compatible).
- Explain pairing, permissions, connection status, and limitations; never claim a device is connected or controlled unless the operation returns verified success.
- Respect Android background, nearby-device, location (where applicable), and battery restrictions. Hardware vendors may require their own apps, bridges, or APIs.

## Voice Assistant Experience

Target a hands-free assistant experience inspired by familiar assistants, without copying proprietary implementation:
- User-configurable wake phrase such as “BMO,” subject to supported wake-word engine and Android background policy.
- Natural speech input, spoken responses, conversational follow-up, and interruption/stop controls.
- Configurable response style, voice, verbosity, and command confirmation.
- Foreground service / notification controls, transparent microphone permission and listening indicator, local wake detection where feasible, and privacy-conscious handling of audio.
- Avoid implying always-listening capability until it is implemented, battery-tested, and verified on the target device. Provide push-to-talk fallback and an obvious disable control.

## Agentic Computer Operations

BMO should orchestrate specialized agents for research, planning, coding, QA, and documentation; use bounded parallelism, task budgets, deduplication, and conflict resolution. Android and Windows computer control should use supported accessibility/UI automation, APIs, and user-granted permissions—not bypass security boundaries.

## Self-Knowledge and Capability Registry

Maintain a repository-derived, searchable inventory of:
- Modules, source files, dependencies, architecture, APIs, and agent responsibilities.
- Capability states: DESIGNED, IMPLEMENTED, CONFIGURED, CONNECTED, EXECUTING, TESTED, VERIFIED, BLOCKED.
- Test/build instructions, setup requirements, known limitations, and outstanding issues.
- Generated documentation synchronized with actual code and CI results.

Self-modification remains approval-gated: BMO proposes a patch, explains scope, runs tests, waits for explicit owner approval, and reports changes. Never self-approve or bypass this gate.

## Delivery Plan

1. Reach the current 80% foundation milestone with secure provider activation, readiness checks, and reliable core workflows.
2. Expand to 100% of the defined app scope with feature implementation, test coverage, integration checks, documentation, and a capability inventory. 100% means completion of the defined scope, not unlimited abilities or guaranteed perfect behavior.
3. After the core is stable, deliver Windows development support, safe computer-use integrations, Bluetooth controls, and voice assistant capabilities in staged, testable increments.
4. Verify on real Android/Windows hardware before marking device-dependent capabilities VERIFIED.

No feature in this roadmap should be reported as implemented merely because it is documented here.
