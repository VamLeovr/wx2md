# WeChat Title Extraction Design

## Summary

`wx2md` currently extracts WeChat article bodies successfully in many cases, but title extraction is inconsistent across WeChat-specific paths. The most visible failure is `wechat_basic` producing `Untitled`, which then propagates into the normalized Markdown title and output filename.

The approved direction is to unify WeChat title extraction behavior across the three WeChat paths:

- `wechat_basic`
- `wechat_enhanced`
- `web_access`

The design goal is a shared WeChat-specific title extraction strategy with a stable fallback order, while keeping generic webpage extraction behavior unchanged.

## Problem

Today the three WeChat paths use different title strategies:

- `wechat_basic` uses generic HTML `<title>` extraction
- `wechat_enhanced` reads `h1` from the live page
- `web_access` reads `h1` from the live DOM

This creates inconsistent outcomes for the same article. In practice, WeChat article pages often expose a weak or missing `<title>` while still rendering the article title correctly in article-specific nodes such as `h1` or `.rich_media_title`.

The result is:

- `Untitled` in output Markdown
- `untitled` in file names
- inconsistent provider behavior for the same URL

## Goal

Introduce one WeChat-specific title extraction policy and apply it consistently across all WeChat-specific providers.

Desired behavior:

1. Prefer the real article title exposed in WeChat page structure
2. Fall back through metadata and document title only when needed
3. Preserve current behavior for non-WeChat pages

## Recommended Approach

Use a shared WeChat title extraction helper and route all WeChat providers through it.

This approach keeps the logic close to the WeChat providers, avoids changing generic extraction behavior, and gives the repo one place to evolve future WeChat-specific heuristics.

## Fallback Order

The shared WeChat title strategy should use this priority order:

1. WeChat article title node
   - `h1`
   - `.rich_media_title`
2. Metadata title
   - `meta[property="og:title"]`
   - `meta[name="twitter:title"]`
3. Document title
   - `<title>`
4. Hard fallback
   - `Untitled`

Whitespace must be trimmed at every stage.

## Scope

In scope:

- `src/wx2md/providers/wechat_basic.py`
- `src/wx2md/providers/wechat_enhanced.py`
- `src/wx2md/providers/web_access.py`
- targeted WeChat title tests

Out of scope:

- generic webpage title extraction
- markdown normalizer changes
- vault naming logic beyond receiving a better title
- a broader "bad title repair" system for every provider

## Code Shape

The preferred code shape is a shared WeChat helper with two thin front doors:

- one for raw HTML
- one for browser DOM / page evaluation

This can be implemented either:

- as a small helper module in `src/wx2md/providers/`
- or as helper functions colocated near the WeChat providers if the code stays compact

The important property is behavioral reuse, not the exact filename.

## Testing Strategy

The implementation should follow TDD and prove the exact bug before touching production code.

Required coverage:

1. Raw HTML path
   - `<title>` is weak or empty
   - `h1` or `.rich_media_title` contains the correct article title
   - expected result: the WeChat title helper returns the article title

2. Enhanced browser path
   - page has `h1`
   - expected result: `_extract_title` returns the same title chosen by the shared policy

3. `web_access` WeChat DOM path
   - the DOM extraction logic returns the same title for the same page structure

4. Fallback path
   - no WeChat title nodes
   - no metadata title
   - valid document title exists
   - expected result: document title is used

5. Final hard fallback
   - everything missing
   - expected result: `Untitled`

## Risks

1. Divergence between HTML parsing and browser DOM parsing
The shared policy should be represented explicitly in both contexts so they evolve together.

2. Overreaching into generic behavior
The change must stay WeChat-only. Generic title extraction has different tradeoffs and should remain untouched.

3. Hidden title noise from metadata
Metadata fallback is useful, but it should remain below WeChat article nodes in priority.

## Success Criteria

The work is successful when:

- the provided article no longer lands as `Untitled`
- all three WeChat paths share the same title priority order
- no generic title behavior changes
- the new tests fail before implementation and pass after implementation
