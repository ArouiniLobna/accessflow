# Decisions

A running record of the choices I've made on this project and why, so future me
(or anyone reading the code) doesn't have to guess.

---

## Using uv to manage Python

I needed a setup that works the same on any machine and later in CI. uv handles the
virtual environment, dependencies and Python version in one place, and the lockfile
means everyone installs exactly the same versions. The trade-off is that anyone
running the project needs uv installed, which is a quick one-line install.

## No database, LLM or cloud services to start with

The first milestone is about getting the API right: clear endpoints, validation,
errors and tests. Adding a database or a model now would just give me more things to
debug before the basics work. Sample audit data lives in JSON files for now, and
everything runs locally for free. I'll add persistence and AI when a feature actually
needs them.

## What makes this different: fixes that fit your design system

Before starting, I looked at what already exists. Deque (the team behind axe-core) has
AI tools for accessibility guidance and remediation, and GitHub has written about
using AI to triage their own accessibility feedback. Both are impressive, and both
confirm the problem is real.

Where I think there's room is in the fix suggestions. Generic advice like "add an
aria-label" is fine, but on a team with a design system, the right fix is usually
"use our Button component with the label prop." So when retrieval comes in later,
AccessFlow will draw on the team's own component docs as well as general
accessibility guidance. Until then, nothing in the early milestones changes.

## One issue per affected element

axe groups results by rule, so "form elements must have labels" can cover several
inputs at once. I split these into one issue per element, because that's how review
and fixing actually happen: someone might confirm one input is broken and dismiss
another as a false positive, and each fix is usually a separate change. Grouping
by rule is easy to add back in the UI; splitting grouped data apart later is not.

## Our own API shape, not axe's

Scanner evidence is copied into AccessFlow's own models rather than passed straight
through. If axe changes its output format, only the import code needs updating, and
the API and frontend stay the same.

## IDs that don't change between imports

Issue IDs are built from the page, the rule and the element's selector, so importing
the same scan twice gives the same IDs. This will matter later when comparing scans
and when making sure the same GitHub issue never gets created twice.

## Routes translate, services decide

Route handlers stay thin: they get their inputs, call a service, and turn the result
into an HTTP response. Services don't know HTTP exists. That keeps the logic testable
without a server, and it means the same code can be called from somewhere else later,
like an agent tool.

## Errors are safe by default

When something fails on our side, the client gets a short, generic message and a 500.
File paths and stack traces stay in the server logs. There's a test that checks the
error response never contains the file path.

## Triage uses rules, not AI

Prioritising issues is something a team needs to be able to trust and check, so it
runs on a small set of fixed rules rather than a model. axe's impact level sets the
starting priority, issues that aren't tied to a WCAG success criterion drop one level,
and every result lists the reasons it got its priority. If the scanner didn't report
an impact, the issue lands in the middle and is flagged for manual review, rather
than being quietly ranked lowest.

I kept the rules short on purpose. Weighting by WCAG level or by how many elements are
affected might make sense later, but I'd rather add those once there's a real reason
than guess at a policy now. AI will come in for explanations and fix suggestions,
where language and judgement actually help.

## Limits on what clients can send

Triage requests are capped: at least one issue, at most 500, with length limits on
IDs and a format check on WCAG criteria. Nothing else in the stack limits request
size yet, and these values end up in explanations and, later, in prompts and GitHub
issues, so it's worth stopping bad input at the door.

## Triage is a POST that returns 200

Triage takes a list of issues in the request body, so it's a POST: GET requests
shouldn't carry a body, and the input is too big for a query string. It returns 200
rather than 201 because nothing is stored. It's a calculation, and the same input
always gives the same result, which also means it's safe to retry.

Bad input never reaches the triage code. The request models define what's valid,
FastAPI returns a 422 listing every problem with its exact location, and the tests
check the error type and location rather than the wording.

## React and TypeScript for the frontend

I picked React with TypeScript. It's what I've used most recently, it's what most AI
product teams use, and it lets me spend my learning time on the backend and AI side
rather than relearning a framework.

## A dev proxy instead of CORS

In development the frontend and backend run on different ports, which the browser
treats as different sites. Instead of loosening the backend's CORS settings just for
local work, Vite forwards API requests to the backend, so the browser only ever talks
to one origin. The frontend uses relative URLs, which also matches how it will work
if both are served from one domain later.

## Frontend types are generated from the backend

The Pydantic models are the API contract, so the frontend shouldn't have its own
hand-written copies that can drift. A small script exports FastAPI's OpenAPI schema
to `frontend/openapi.json`, and openapi-typescript turns it into TypeScript types.
If the backend changes in a way that breaks the frontend, it shows up as a type
error instead of a runtime bug.

I'm generating types only, not a full API client. The fetch functions stay small and
written by hand, which keeps them easy to read and explain. Both the schema and the
generated types are committed, so contract changes show up in pull requests, and a
backend test fails if the committed schema is out of date.

## TanStack Query for server data

The summary, issue list and detail view all need the same audit, and errors need a
retry. I'd already written one request by hand with useEffect and an AbortController,
and saw how many details it needs to get right. TanStack Query handles caching,
sharing one request between components, cancellation and retries, much like Apollo
does for GraphQL. There's no global state library: server data lives in the query
cache and UI state stays in components.

## Loading states are announced, not just shown

Each section has one status message that's always on the page and changes text as
data loads, fails or retries, so screen reader users hear what happened. An empty
audit doesn't just say "no issues": it says automated checks can't catch everything,
because that's exactly when someone might wrongly assume their page is accessible.

## Imported URLs are shown as text

The audited page URL comes from an imported file, so it's displayed as plain text
rather than a link. A link built from untrusted data could run code if it used a
`javascript:` URL. If it needs to be clickable later, it'll be checked first.

## The issue list is a real data table

Issues are shown in a proper HTML table: a caption that names it, column headers, and
the issue title as each row's header, so screen reader users always hear which issue
a cell belongs to. Impact is always written as a word, never shown only by colour.
The table sits in a focusable, named region so keyboard users can scroll it when it's
wider than the screen.

Issues are listed most severe first. Issues without a reported impact go between
moderate and minor, the same reasoning as the triage rules: don't bury them, don't
inflate them. The list doesn't announce loading or errors itself, because the audit
summary already does, and hearing everything twice would be worse.

## Filtering by impact

Filters are native checkboxes in a fieldset, so people can pick several severities
and it all works with a keyboard and screen reader without custom code. Each option
shows how many issues it covers, so nobody clicks into an empty result by surprise.
When the filters change, a status message announces how many issues are now shown.
If nothing matches, the table goes away but the filters stay exactly where they were,
so focus isn't lost and getting back is one click.

Filter state lives in the issue list component for now, since it's UI state and not
server data. Once there's routing, I'll consider moving it into the URL so a filtered
view can be bookmarked or shared.

## Sortable columns

Only the Issue and Impact columns can be sorted. Sorting CSS selectors or a list of
WCAG criteria doesn't help anyone, and every extra control is one more tab stop.

Each sortable header contains a real button, so it works with Enter and Space and is
announced as a button. The sort direction is set with aria-sort on the sorted column
only. The arrow icon is hidden from screen readers so the column is just called
"Impact", because that name is read out with every cell in the column. Screen readers
don't reliably announce aria-sort changes, so the status message also says how the
list is sorted.

Clicking a column uses its natural first direction (most severe first for impact,
A to Z for titles), and clicking it again flips it. Issues that tie keep their
original order in both directions.

## Issue details get their own page

Each issue has its own address, `/issues/<id>`, so it can be bookmarked or shared and
the Back button works. Because issue IDs are stable, the same issue keeps the same
address every time the same scan is imported. I use React Router in its simplest
mode, just mapping addresses to pages; data loading stays with TanStack Query, so
opening an issue from the list doesn't fetch anything again.

When a page opens, its main heading takes focus and the tab title changes, so screen
reader users hear that the page changed instead of silence.

## Scanner evidence is shown as text, never rendered

The offending HTML from the scan is displayed as text inside a code block. Rendering
it would let a crafted audit file run its own scripts in the app. A test checks that
HTML with an onerror handler shows up as text and creates no element. The detail page
also keeps what the scanner reported separate from what AccessFlow adds, under two
clearly labelled sections.

## Links built from data are checked first

The rule documentation link is only made clickable if it's an http or https address,
even though the backend already validates it. Anything else is shown as plain text.

## The list's view lives in the address

Filters and sort are stored in the URL, like `/?impact=critical&sort=title`, so a view
survives a reload, works with the Back button and can be shared. The address is
treated as user input: anything unrecognised is ignored and falls back to the
default. The default view is plain `/`, and options are written in a fixed order so
the same view always has the same address.

Changing a filter or sort replaces the current history entry instead of adding one,
so Back takes you to the previous page, not the previous checkbox click.

## Going back returns you to where you were

When you open an issue, the list remembers which one in its own history entry. When
you come back, focus goes to that issue's link instead of the top of the page. This
matters most for keyboard and screen reader users, who can't just look to see where
they were.

"Back to all issues" goes back in history when you came from the list, so it behaves
exactly like the browser's Back button and doesn't stack up extra history entries.
If you opened the issue from a shared link, it goes to the list instead. Ctrl-click
and middle-click still open the list in a new tab.

## Priorities come from the backend, shown with their reasons

The frontend never recalculates priorities: the rules live in the backend's triage
service, so the UI, the API and later the agent can't disagree. The list shows each
issue's priority, and the issue page shows the reasons and says plainly that the
priority comes from fixed rules, not AI.

Only the fields triage needs are sent, so evidence HTML from the scanned page isn't
sent anywhere it isn't needed. An empty audit isn't sent at all, because the backend
would reject it.

## Triage is a query, even though it's a POST

TanStack Query splits reading from changing, not GET from POST. Triage changes
nothing on the server and always gives the same answer for the same audit, so it's
cached and shared like any other read. Audits and their priorities never go stale:
a scan result is a snapshot, and a new scan would be a new audit.

## Optional extras fail softly

If priorities can't be calculated, the issue list still works. The column says
"Unavailable", the status message explains, and there's a button to try again.

## Testing the app's own accessibility

The test suite runs axe-core, the same engine AccessFlow imports results from, on
every screen state, including loading, errors and empty results, since those are the
states that get looked at least. I use axe-core directly through a small helper
rather than a wrapper library, so the failure output lists the rule and the failing
elements in plain text.

Two rules are turned off in those tests, and only two: colour contrast, because the
simulated browser can't compute rendered colours, and landmarks, because the tests
render parts of the page on their own. Both are checked by hand, along with keyboard
use, screen reader output, zoom, reflow and contrast themes, and the results are
written down in docs/accessibility-testing.md.

## Talking to language models through one small interface

The app never calls an AI provider directly. Everything goes through one interface:
a request goes in (instructions, the specific job, a cap on reply length) and a reply
comes out (the text, which model answered, and how many tokens it used). Providers
only move text; checking that a reply is usable happens in one place in our own code,
so every provider gets the same checks. Providers turn their own errors into a single
error type, so switching providers doesn't mean rewriting error handling.

A mock provider follows the same interface. It returns scripted replies and errors,
records what it was sent, and always labels itself "mock" with estimated token
counts, so a mock reply can never be mistaken for a real one. All development and
tests run on it, for free.

## A type checker for the backend

The provider interface is a Python Protocol, which Python itself never checks. mypy
now runs locally and in CI, so a provider that doesn't match the interface fails the
build, the same way a broken interface does in TypeScript.

## AI explanations follow a fixed form

An explanation has six parts: a summary, who it affects, how to fix it, an optional
code example, manual checks and caveats. Manual checks are required, so an answer
that skips them is rejected. There's no field for links or references: a model asked
for sources from memory tends to invent them. Real sources come later, from
retrieved documents.

The form described in the prompt is generated from the same Pydantic model that
checks the reply, so the two can't drift apart. Every reply is checked before use;
anything that isn't valid JSON in the right shape is rejected with a clear error,
and extra fields the model adds are ignored.

## Prompts are versioned code

Prompts live in their own module with a version string, and are tested like other
code. Only the issue fields the model needs are sent, long HTML is cut short, and
the issue data is fenced off as data, not instructions. That fence isn't watertight
yet; prompt injection gets its own task.

## The explanation endpoint

`POST /api/v1/issues/{id}/explanation` takes an issue ID, never issue text. The
server looks up the evidence itself, so nobody can use the endpoint to send their
own text to a paid model. It's a POST because GET requests get prefetched and
followed by crawlers, and none of that should ever trigger a model call.

Each call has a timeout. If the provider fails or times out, it's tried once more
after a short pause. If the model answers but the answer is unusable, it isn't
retried: that doubles the cost of something already failing. A provider that's
down gives a 503, an unusable answer gives a 502, and both tell the user to try
again without revealing what the model said.

Successful explanations are cached in memory, keyed by issue, prompt version and
provider, so nothing is paid for twice and a changed prompt or provider gets fresh
answers. Failures are never cached.

## Configuration comes from the environment

Settings like the provider, timeout and retry delay are read from environment
variables or a local .env file, and validated when the server starts, so a typo
stops it straight away. `.env.example` lists every setting; `.env` itself is never
committed. While the app runs on the mock provider, it returns a demo explanation
that says plainly no AI model was used, and the response is marked as mock.

## Defending against prompt injection

The issue data in a prompt comes from someone else's page, so it's treated as hostile.
`<` and `>` are escaped inside it, which makes it impossible to close the data block
early or plant fake tags, while the model still reads the exact HTML. I considered a
random block name per request instead, but escaping keeps prompts identical for the
same issue, which matters for tests and evaluations. Every text field is capped, the
instructions explain that the data may be trying to manipulate the model, and the
model is asked to flag anything that looks like instructions. The prompt version
moved to v2, so no answer from the weaker prompt is reused.

The main protection is still that the model can't do anything: no tools, no secrets,
and its output is only shown as labelled text. The details are in docs/security.md.
