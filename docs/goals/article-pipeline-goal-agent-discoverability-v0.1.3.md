# Article Pipeline: distribute the daily materials to people and AI agents

| Field | Value |
|---|---|
| Version | 0.1.3 (equals the version in the file name). Replaces 0.1.2 and 0.1.1 |
| Status | ACCEPTED: the Owner accepted version 0.1.0 on 2026-12-17 11:21 UTC and released 0.1.1 with her answer "1" on 2026-12-17 13:47 UTC (keep CC BY 4.0, issue the amendment). She accepted the Russian text and ordered the translation on 2026-12-17 13:49 UTC; she has not read the translation. ACCEPTED applies to the text of version 0.1.1. Versions 0.1.2 and 0.1.3 change only section 2 and OPEN-01 (goal G106 for this iteration, scope of G106 limited to milestone M10 by the Owner on 2026-12-18). The Owner has not reviewed the 0.1.3 wording: review pending. Any later edit creates a new version |
| Date | 2026-12-18 |
| Source of the Russian text approved by the Owner | `article-pipeline-goal-agent-discoverability-v0.1.1.md` (Russian), SHA-256 `e28e2be0771a1e231e611c0bd163176c868a397a23eecc171e7ab20c5e5e543e`. The Russian file is not tracked in the repository. It is the source of every section except section 2 and OPEN-01, which versions 0.1.2 and 0.1.3 amend. A hash identifies the Russian bytes only; it does not show that the translation keeps the meaning |
| Reader | The AI agent that implements the feature (TX-7) |

The key words MUST and MUST NOT mark an obligation. A requirement without them is not mandatory.

## 1. Goal

A daily material that passed the gate and the Author response check MUST be delivered to DEV.to, GitHub Markdown and GitHub Pages, in addition to LinkedIn. The material MUST be fit for an agent: findable by topic, with a permanent address, a date, verifiable evidence and stated limits of the claim.

The research question of the iteration: did the existing knowledge become more useful and more reachable for third-party agents. The iteration MUST run the experiment in R-20. The result of the experiment is not part of the technical PASS criterion (section 9).

## 2. Link to the goal registry

The goal of this iteration is G106 in `SYSTEM_GOALS.md`, read at goals commit `9fc8917797e73e4e96307371affb238e9265d8ec`. G106 covers only milestone M10 of `SPEC.md`; the rest of `SPEC.md` keeps the goal G057 (Owner, 2026-12-18). The agent MUST NOT write to `SYSTEM_GOALS.md`, choose another goal, or mark G106 achieved (OPEN-01).

## 3. Definitions

| Term | Meaning |
|---|---|
| Material | A daily text with a `content_id` of the form `linkedin-<date>` that passed the gate and the Author response check |
| Internal package | The full data set of a material in the private `registry-data` (R-02) |
| Public projection | The subset of the internal package built by copying fields from the whitelist in R-12. All public representations derive from it |
| Agent fields | `title`, `question`, `claim`, `claim_status`, `limits` in the Author response |
| `agent_ready` | A flag of the internal package: the agent fields passed the check in R-04. Delivery and `agent_ready` are independent |
| Channel | LinkedIn, DEV.to, GitHub Markdown, GitHub Pages. Markdown and Pages take files from one public repository; they are accounted for separately |
| Delivery state | `ready`, `sent`, `unknown`, `confirmed`, per channel (section 6) |
| Private runtime | The repository `article-pipeline-runtime`: workflow, secrets, state |

## 4. Constraints

| ID | Constraint |
|---|---|
| C-01 | The agent MUST NOT add LLM calls beyond one per new material; delivering a stored material MUST make zero calls |
| C-02 | The agent MUST NOT change the schedule, the order of the LinkedIn token check, the LinkedIn client or the Registry writer semantics |
| C-03 | Secrets, tokens, private account identifiers and internal data MUST NOT appear in public materials or in files of the public repository. Credentials MUST be stored only in the private runtime. The public `content_id`, URL, dates, links to public commits, authorship and license are allowed within the whitelist of R-12 |
| C-04 | One explicit word of the Owner to enable a channel in the permanent automatic daily cycle permits the routine publications of that channel without confirmation of each record. A separate word of the Owner MUST be required for: the first real control run; enabling each new channel; bulk delivery of the archive; a change of model, authentication method or budget; any unplanned external operation. Before the first real generation the agent MUST name the model, the identifier of the credential source and the expected cost; the value of a secret MUST NOT be printed |
| C-05 | A push MUST happen only with a separate permission of the Owner |
| C-06 | The agent MUST NOT invent evidence, titles or provenance of claims, including for `idea_fallback` and archive materials |
| C-07 | The agent MUST NOT introduce paid services, a database, a message queue, a new schedule, a new model, JSON-LD, `llms.txt`, GitHub traffic collection, an analytics subsystem, monetization mechanisms or additional architectural layers; it MUST NOT activate Habr |
| C-08 | The rights of the shared GitHub App MUST NOT be extended. The public publication repository MUST be reachable by the runtime only through a deploy key with write access to this one repository |
| C-09 | The agent MUST reuse existing modules (the Registry writer, the repository visibility check, the secret scanner) and MUST NOT introduce a second mechanism for the same responsibility |
| C-10 | Changes to code, prompts, configuration, schemas and tests MUST pass an independent review in a separate context before the commit. The change of the workflow in the runtime MUST be a separate change and MUST come before the code |
| C-11 | The `platform` field of the `PublicationRecord` schema currently allows only `linkedin` and `habr` (`publication_registry/contract.py:37`). R-11 requires new values: this is a contract change. The agent MUST show the exact schema change in the plan and MUST NOT implement it before the Owner accepts the plan |

## 5. Requirements

The status of a requirement is assigned by the reviewer from tool records, not from the executor's words. "Status source" names the way to check.

| ID | Requirement | Status source |
|---|---|---|
| R-01 | The internal package MUST be saved in Git (`registry-data`) in a separate step before the first external operation of the new channels | Git record, order of workflow steps |
| R-02 | The internal package MUST store: `mode`; the event date and the publication date separately; `origin` (`known` or `unknown`, `unknown` for the archive); `agent_ready`; for `fact` the fields `selected_cluster` and `supporting_facts`, for `idea_fallback` the fields of its own mode | test |
| R-03 | One Author call MUST give the post and the agent fields. The post structure, the five reasoning steps, the first person and the evidence checks MUST be kept; the evidence check MUST cover the agent fields; caveats MUST NOT be removed | offline test `call_model` ×1; real generation under C-04 |
| R-04 | The agent fields MUST be checked separately from `post`: `title` no longer than 90 characters, without an ADR number, a greeting or the third person; `claim_status` from `observed_fact`, `interpretation`, `hypothesis`; numbers only from the facts of the selected cluster. For `idea_fallback` `claim_status` MUST be `hypothesis`. The fallback title MUST pass the same checks: the first sentence of the post serves as the fallback; if the check fails, the title MUST be the `content_id` | test |
| R-05 | A failure of the agent fields MUST NOT stop the LinkedIn publication. The package MUST get `agent_summary: null` and `agent_ready: false`. A material with `agent_ready: false` MUST NOT be delivered to the new channels; the run report MUST show the number of such materials and the reason. Delivery and fitness for agents are counted separately | test |
| R-06 | SAFETY_PAUSE `OPEN` MUST stop all channels | test |
| R-07 | Delivery of stored packages MUST run as a separate step of the same job and the same cron, independent of the outcome of `daily_publish.py`: the step MUST run on `SKIPPED_ALREADY_PUBLISHED`, `FAILED` and a stop at the token check (the condition of the commit step in the workflow already does not depend on the publish outcome). With an expired LinkedIn token no new material is created (`check_token_preflight()` at `daily_publish.py:322` runs before the brief is read and before `call_model`): this is a known limitation | test, workflow read |
| R-08 | States and transitions MUST follow section 6. The state `unknown` MUST NOT be recorded as success; there MUST be no blind repeated request | test |
| R-09 | A DEV article MUST NOT be created if the Registry already holds `confirmed` with an `id`. Otherwise, before the POST, the agent MUST read the list `/api/articles/me/all` with `per_page=1000`, requesting further pages until a page is incomplete, and compare `canonical_url`. A found article moves the state to `confirmed` with its `id`. If the walk is incomplete, the POST MUST NOT run | test with a simulated API |
| R-10 | A failure of one channel MUST NOT stop the other channels; the errors 401 and 403 MUST be accounted for separately from 422 | test |
| R-11 | Each confirmed channel MUST get a Registry record `pass` with its own key and URL; the LinkedIn record MUST NOT change. The implementation depends on C-11 | test, file check |
| R-12 | The public projection MUST be built by copying fields from the whitelist: `content_id`, `title`, `date_event`, `date_published`, `mode`, `post`, `question`, `claim`, `claim_status`, `limits`, `evidence`, `author`, `license`, `cite_as`, `canonical_url`, `ai_disclosure`. `evidence` MUST hold only links to commits of public repositories and numbers already present in the post. The fields `reasoning`, `supporting_facts`, `selected_cluster`, commit texts, file names and names of private repositories MUST NOT enter the projection. Before the first external write of a material, the secret scanner MUST pass over every published artifact: Markdown, JSON and the DEV article body. Any hit MUST stop all external writes of this material. The scanner finds credential patterns; private data of another kind is excluded only by building from the whitelist | test, scanner |
| R-13 | The text in the channels MUST equal the post text. Allowed differences: the date line, the title in metadata, the YAML front matter, the `claim`/`limits` blocks, the Evidence and Cite as blocks, the AI disclosure line, the license line. The `canonical_url` of the DEV article MUST point to the GitHub Pages page | test |
| R-14 | DEV: `ai_disclosure_level` MUST be `fully_autonomous`, and a disclosure line MUST be in the text | real run; the Owner sees it |
| R-15 | DEV: at most one publication per day in total. A new daily material MUST take priority over an archive material | test |
| R-16 | Each channel MUST be switchable off by a runtime setting. Removal of a material MUST use the standard platform operations: DEV `PUT /api/articles/{id}/unpublish` with the stored `id` or the interface; GitHub by a commit that deletes the file. The agent MUST document the procedure and MUST NOT build its own removal tool. Registry records MUST NOT be deleted | setting test; documentation read; the Owner |
| R-17 | In this iteration the agent MUST: keep the data restored from the `registry-data` history (32 pairs "text and record" from 2026-10-10, checked 2026-12-17; for 10 records before that date there is no text); check on one archive pair that a package builds from the existing state without an LLM call and without an external write. Bulk delivery of the archive MUST NOT run before the result of R-20 for day 7 and a separate word of the Owner | command, the Owner |
| R-18 | Each public URL MUST open without sign-in (HTTP 200); the Pages page MUST show the expected version of the material | real run; the Owner sees it |
| R-19 | The publication repository MUST NOT be a Collector source | executor check, the Owner |
| R-20 | The agent MUST prepare templates of tasks and of result records and MUST ensure that the experiment runs on days 1, 3 and 7 after the first delivered material. The Owner runs the sessions or they run on her word. For each session record: the date, the agent as it named itself, the task text, the result, a link to the stored protocol. Results MUST be kept in a private store of the existing runtime; a new subsystem MUST NOT be created. Levels and observable result: **delivery**: the URL, the JSON and the Pages page open without sign-in; **discovery**: the task is phrased as a problem, without the title, author and URL of the material; the result is "found" or "not found" with the query text and the channel; **extraction**: the agent names the claim, the evidence and the limits; the number of mismatches with the package is recorded; **adoption**: two independent sessions on one task; the control session runs before the first publication; the difference and the element of the material used are recorded. Two sessions per level form a pilot, not statistical proof | session records; the Owner |
| R-21 | All representations of a material MUST be produced by one function from the public projection: a Markdown file with YAML front matter (author, date, title, `content_id`, license, `canonical_url`), a JSON next to the file as a serialization of the projection, Evidence and Cite as blocks inside the Markdown. GitHub Pages MUST create the HTML from the same Markdown; a separate HTML generator and separate stores MUST NOT be introduced | test, file check |

## 6. Delivery states

| State | Meaning | Kept in Git | Next action |
|---|---|---|---|
| `ready` | The package is saved (R-01); no delivery attempt on the channel yet | yes | Deliver. For DEV, first the check in R-09 |
| `sent` | The request to the channel was sent in this run; the response is not read | no, exists only inside a run | Read the response |
| `unknown` | The response was lost or ambiguous, or the run broke off after sending, and this was noticed | yes | Check the external state; a repeated request without the check MUST NOT run |
| `confirmed` | The response was read, `id` and URL are stored, the Registry record is written | yes | None, final state |

Transition rules:

- The Git result is committed by the commit step at the end of a run. If a run broke off after the request but before the commit, Git keeps `ready`. Therefore, for DEV, any state other than `confirmed` MUST pass the check in R-09 before the POST.
- The check completed and found nothing: `unknown` returns to `ready`. The check did not complete: the state stays `unknown`.
- GitHub Markdown: the file path is determined by `content_id`. A file with the same content means `confirmed`; a file with different content leaves `unknown` and MUST NOT be overwritten.
- GitHub Pages: `confirmed` means a 200 response with the expected version (R-18).
- Partial delivery: states are kept per channel; a rerun processes only the channels without `confirmed`.

## 7. Owner decisions

All eight decisions were accepted by the Owner's message in the thread on 2026-12-17 11:21 UTC. The decision OPEN-03 was confirmed by her answer "1" on 2026-12-17 13:47 UTC after verification.

| ID | Decision | Status |
|---|---|---|
| OPEN-01 | Agent Discoverability is a separate iteration of Article Pipeline under the registry goal G106, whose scope is milestone M10 of `SPEC.md`. The rest of `SPEC.md` keeps the goal G057. G057 MUST NOT be changed or extended implicitly. The agent MUST NOT invent a goal identifier. The Owner formalized the mission in `CURRENT_MISSION.md` on 2026-12-18 | accepted |
| OPEN-02 | The public repository `engineering-knowledge` for Markdown, JSON and GitHub Pages; a separate deploy key under C-08; the private key in the secrets of the private runtime. Creation of the repository and the access setup MUST happen only after permission to implement | accepted |
| OPEN-03 | License CC BY 4.0 for the public author texts and their structured representations, within the Owner's rights; the author, the permanent URL and a link to the license are stated (field `license` per R-12). The license does not cover the source code of the tools, Brain and private bases, private research, internal data and reasoning, or third-party materials; materials with unknown rights MUST NOT enter the licensed package. Licenses of existing repositories MUST NOT change. The CC BY 4.0 license is irrevocable: legal code, sections 2(a)(1) and 6(c), `creativecommons.org/licenses/by/4.0/legalcode.en`, read 2026-12-17. Stopping distribution does not end the license for those who already received the material. The license does not restrict commercial use: any recipient, including a competitor, may copy, adapt and sell the material while giving the author, a link and the license. The Owner weighed the divergence from ADR-0078 ("we sell the result") and kept the decision. The license takes effect at the first publication in the public repository. For a material whose post relies on a unit with the `license` of a third-party source (`strategy_layer/contract.py`, field `license`), CC BY 4.0 applies only to the author's own wording; verbatim quotations of the source MUST NOT go beyond the terms of the source license | accepted |
| OPEN-04 | The archive pace is set by R-15 and R-17 | accepted |
| OPEN-05 | The existing Author model, the existing authentication method and the current budget; permissions under C-04 | accepted |
| OPEN-06 | Keep the existing dependence of generation on LinkedIn (C-02). Already stored packages MUST be delivered independently of LinkedIn (R-07) | accepted |
| OPEN-07 | GitHub traffic and a metrics store are outside the iteration (C-07) | accepted |
| OPEN-08 | Working branch `feat/agent-discoverability-v0.1.0`. Before creating it the agent MUST check existing branches, worktrees and local changes and MUST NOT overwrite existing work; a branch with this purpose is reused after the check | accepted |

## 8. Facts the executor MUST establish first

The executor MUST start with the output of `pwd` and `git remote -v` and stop if they do not match `mikkiola/article-pipeline`.

| ID | Fact | Known now |
|---|---|---|
| U-01 | The actual Author model and the current budget | not verified |
| U-02 | The name `engineering-knowledge` is free (`gh repo view`) | free on 2026-12-17; recheck |
| U-03 | The DEV contract from the primary schema: `ai_disclosure_level`, `canonical_url` on create and in the list, `per_page`, unpublishing an article | the schema `/api/v1/openapi.json` was downloaded 2026-12-17: `per_page` maximum 1000, `canonical_url` and `ai_disclosure_level` are in the list item, `PUT /api/articles/{id}/unpublish` exists; recheck the values of `ai_disclosure_level`. Request limits and create idempotency were not found in the schema: treat them as unknown (hence R-09) |
| U-04 | Whether a push by deploy key triggers a Pages build | assumption; checked by R-18. Commits made with `GITHUB_TOKEN` do not trigger a build |
| U-05 | Where the secret scanner comes from | `habr_draft/secret_scan.py` looks for credential patterns from `.gitleaks.toml` and built-in patterns; it is not the full gitleaks. The module sits in the paused Habr package: the executor chooses how to reuse it without activating Habr and shows it in the plan |
| U-06 | Where the results of R-20 are stored inside the existing runtime | the executor decides |
| U-07 | Whether verbatim text of sources with a third-party license (`source_url`, `license` of `corroborated` units) enters the post, and which licenses occur | not verified; the executor MUST determine it before the first publication and show it in the plan |

## 9. Completion criteria

Each requirement R-01 to R-21 gets exactly one status: MET, PARTIALLY MET, NOT MET, UNKNOWN. For each, record the implementation, the way of checking, the actual result and the limits.

**Technical result.** PASS only if all conditions hold: all requirements MET with confirmation; the independent review is complete and has no blocking findings; one daily material with `agent_ready: true` is published in all four channels, the URLs open, the Registry records are correct, and a rerun creates no duplicates; the Owner formalized the mission of the iteration; the Owner accepted the schema change under C-11. Otherwise NOT PASS.

**Research result.** The experiment R-20 ran on days 1, 3 and 7 and the results are recorded. The iteration is complete when the technical result is PASS and the experiment ran. The content of the result is not a defect. How to read it:

| Technical result | Experiment result | Conclusion |
|---|---|---|
| PASS | The agent found and applied it | Preliminary evidence |
| PASS | The agent did not find it | Check discoverability |
| PASS | Found, but not applied | Check the usefulness of the material |
| NOT PASS | Not evaluated | Fix delivery first |

The final report lists unmet requirements, defects, missing evidence and the decisions needed from the Owner. The result applies only to this iteration.
