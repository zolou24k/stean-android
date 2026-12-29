# BMO Bot, Agent, and Small-Model Factory

## Goal

BMO should eventually help companies create tailored:
- Workflow bots for repetitive, bounded tasks.
- AI agents that use approved tools and follow defined workflows.
- Small or compact AI models adapted to a company's permitted data and use cases.

The Android dashboard now includes an initial local project-brief intake for these solution types. It stores a brief in the on-device queue and checks the bundled project knowledge index. This is not yet a build/train/deploy engine; full company solution development remains future work.

## Important distinction: bot vs agent vs model

- **Bot:** a focused interface or automation with a narrow set of rules and actions. It may not require a custom model.
- **Agent:** a system that reasons through a task, uses a limited set of approved tools, maintains task state, and reports results. It should operate within explicit permissions.
- **Small model:** a compact model that can be run efficiently for a defined task, potentially using retrieval, prompt/configuration, fine-tuning, or adapters. It is not necessarily trained from scratch.

Prefer the simplest reliable solution. A company often needs a well-designed workflow, retrieval over its documents, and a suitable existing model—not an expensive model-training project.

## Company creation workflow

1. **Discover requirements**
   - Business problem, intended users, success criteria, current workflow, and expected workload.
   - Data sources, data ownership, confidentiality, retention, and permitted use.
   - Required integrations, environment, budget, latency, availability, and accessibility.
   - What the system may do automatically and what requires human approval.

2. **Choose an implementation type**
   - Rule-based workflow or conventional automation.
   - Retrieval-augmented assistant over approved company documents.
   - Tool-using agent with narrow permissions.
   - Existing small model with configuration or retrieval.
   - Fine-tuned/adapted model only when justified by evidence and permitted data.
   - Training a model from scratch only when there is a strong, reviewed reason and adequate resources.

3. **Design**
   - Write a clear scope and non-goals.
   - Define inputs, outputs, tools, permissions, state, and escalation paths.
   - Create a data-flow and threat model.
   - Define evaluation tests before implementation.

4. **Build in isolation**
   - Use a separate project workspace and environment.
   - Use synthetic or approved test data by default.
   - Keep company data separated by tenant/customer.
   - Store secrets in a secrets manager, never in source code or prompts.
   - Pin dependencies and record model/provider/version information.

5. **Evaluate**
   - Task success and quality against representative test cases.
   - Hallucination and uncertainty behavior.
   - Prompt injection and data-exfiltration resistance.
   - Permission boundaries and tool-use correctness.
   - Privacy, retention, and tenant isolation.
   - Latency, cost, reliability, accessibility, and maintainability.
   - Human review for high-impact or customer-facing outcomes.

6. **Review and approve**
   - Produce a plain-language report, test evidence, limitations, and operating cost estimate.
   - Require the authorized company owner to approve deployment and external integrations.
   - Require explicit approval for actions with financial, legal, safety, privacy, or reputational impact.

7. **Deploy and monitor**
   - Start with a limited pilot and least-privilege credentials.
   - Log actions and decisions without unnecessarily collecting sensitive data.
   - Monitor quality, drift, cost, security, and incidents.
   - Provide pause, revoke, rollback, and human escalation controls.

8. **Document and learn**
   - Save the architecture, prompts/configuration, model identifiers, tool permissions, data lineage, tests, evaluation results, deployment settings, and known limitations.
   - Record failures and corrections in the BMO knowledge base.
   - Make lessons reusable without leaking one company's confidential data into another company's project.

## Non-negotiable safeguards

- Company data must only be used with documented authorization and within the agreed purpose.
- Never train on one customer's confidential data for another customer without explicit legal authorization.
- Do not clone proprietary model weights, private source code, or restricted datasets.
- Do not expose arbitrary shell, unrestricted network, or broad filesystem access to generated agents.
- Use least privilege, sandboxing, scoped credentials, rate limits, audit logs, and revocation.
- Generated agents must identify their capabilities and limitations accurately.
- Do not deploy an agent or model to a customer's live environment without an authorized approval.
- Keep human review for consequential decisions and actions.
- Keep a rollback path and a documented owner for every deployed system.

## Deliverables for each company project

- Requirements and scope document.
- Architecture and data-flow diagram.
- Data and permission inventory.
- Implementation repository or package.
- Evaluation dataset and test report (using approved data).
- Security and privacy review.
- Deployment and rollback plan.
- User and operator instructions.
- Cost, maintenance, and support estimate.
- Versioned lessons learned.

## Future BMO integration

The factory should be coordinated by BMO, with:
- Caesar: project planning and delivery coordination.
- Vegapunk: public research and technical option comparisons.
- MUSE SPARK: architecture reasoning and evaluation planning.
- SENTINEL: permission, privacy, safety, and deployment approval review.

These role assignments describe the intended future design; the current Android panels are placeholders until actual agents are implemented.
