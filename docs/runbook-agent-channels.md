# Runbook: agent channels

Scope: the delivery step `cross_post/deliver.py` (`SPEC.md` requirements 63 to
75). No channel has run for real.

## Switch a channel

A channel runs only when its variable is `true` in the runtime repository:
`CROSSPOST_DEVTO_ENABLED`, `CROSSPOST_GITHUB_MD_ENABLED`,
`CROSSPOST_GITHUB_PAGES_ENABLED`. To stop a channel, set its variable to
anything else. DEV then gets no request. The two GitHub channels share the
public repository: while either one is on, both files of a material
(`.md` and `.json`) are pushed there, because Pages is built from the Markdown
file. To stop every write to the public repository, switch both off. Enabling each new channel
needs the Owner's word (goal file, C-04). An open `SAFETY_PAUSE` stops every
channel.

## Remove a delivered material

Use the platform. No removal tool exists. Do not delete Registry records or the
files under `delivery/`: a `confirmed` state and a `pass` record are what stop a
second publication.

**DEV.** Unpublish the article in the DEV interface, or call
`PUT /api/articles/{id}/unpublish` with the `id` from
`delivery/devto-<content_id>.json` in `registry-data`.

**GitHub Markdown and Pages.** Commit the deletion of
`materials/<content_id>.md` and `materials/<content_id>.json` in the public
repository and push it. Pages drops the page on its next build. The delivery
step does not put a removed file back when its checkout holds the full history.

Removal does not withdraw the CC BY 4.0 license from a person who already has
the material.
