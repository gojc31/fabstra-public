# Public MCP tool guide

The service exposes public read tools. Discover their schemas on the current connection;
this guide describes the contract verified against Inspicado's registry and live server.
The structured result is in `structuredContent` when the client exposes it. A tool response
with `isError: true` is not a successful search, even if its text looks descriptive.

## Choose the tool

| Need | Tool | Important arguments |
| --- | --- | --- |
| Coverage and limitations | `get_capabilities` | none |
| Valid filter labels and counts | `get_search_filters` | `kind`, optionally app/category/platform or another supported scope |
| Discovery across content types | `search_catalog` | `kind`, `q`, `mode`, relevant filters |
| App identity and business context | `search_apps` | `q`, `platform`, `category`, `minRevenue`, `minDownloads` |
| An app's editions, screens and flows | `get_app` | `appId`, optionally `edition`, `page`, `limit` |
| Screen text or design patterns | `search_screens` | `q`, `pattern`, `element`, `app`, `platform`, `edition`, `textMode`, `diverse` |
| Actual screenshot, OCR and linked flows | `get_screen` | required `screenId`; optional `appId`, `includeImage` |
| Journey discovery | `search_flows` | `q`, `app`, `flowType`, `slug`, `edition` |
| Ordered journey steps | `get_flow` | returned `appId` + `flowId`, or a discovered `slug`; `page`, `limit` |
| Website discovery | `search_sites` | `q`, `category` or `cat`, `style` |
| A site's pages and sections | `get_site` | required `siteId`; `page`, `limit` |
| Complete website captures | `search_pages` | `q`, `site`, `style`, `category` or `cat` |
| Individual website sections | `search_sections` | `q`, `section`, `pattern`, `site` or `sites`, `style`, `textMode` |
| A selected public reference | `get_resource` | required `resourceId`; optional `includeImage`, `page`, `limit` |
| Creator video discovery | `search_ugc` | `q`, `brand`, `creator`, `format`, `language`, `platform`, duration/view/date filters |
| Hook, script, transcript, analysis and playback | `get_video` | required `videoId`; optional `includeImage` (cover only) |
| Creator discovery | `search_creators` | `q`, `platform`, `brand`, `gen` |
| Creator profile and videos | `get_creator` | required `creatorId`; `page`, `limit` |
| Brand discovery | `search_brands` | `q`, relevant advertised common filters |
| Brand context and videos | `get_brand` | required `brandId`; `page`, `limit` |
| Recorded opening hooks | `top_hooks` | video search filters, pagination |
| Compare selected references | `compare_resources` | `resourceIds`: 2–8 IDs from results |

`kind` values are `app`, `screen`, `flow`, `site`, `site_page`, `site_section`,
`video`, `creator`, and `brand`.

## Search arguments

Most search tools support `q` (not `query`), `platform`, `category`, `app`, `sort`,
`page`, `limit`, `cursor`, and `view`. Use only fields advertised for that tool.

- `limit` defaults to 8, maximum 100. `view` defaults to `summary`; `full` is an explicit
  request for richer results, not a reason to fetch every record.
- Text is limited to 200 characters. `platform` is normalized to lowercase.
- `match` is `exact` or `prefix`. `mobile` and `profile`, when used, are the strings
  `"true"` or `"false"`, not booleans.
- Screen text mode is `ocr` or `all`; `diverse: true` helps compare different apps.
  `metrics` is `yes` or `no`; `excludeApp` and `edition` are optional screen filters.
- Video ranges: `minDuration`, `maxDuration` (seconds), `minViews`, `maxViews`,
  `minLikes`, `maxLikes`, `after`, `before`. Use date-only ISO values for date examples.
- Video analysis filters include `production`, `voice`, `hookType`, `hookTechnique`,
  and `setting`; `gen` supports All/Male/Female (also lowercase). These recorded labels
  describe the reference; do not infer a person's identity from appearance.
- Use the discovered filter vocabulary. Do not assume a supported `sort` spelling from
  another tool or product; retaining the default is fine when it meets the task.
- `search_catalog` modes are `lexical`, `semantic`, `hybrid`. The latter two are usable
  only if `get_capabilities` explicitly reports support. `search_screens` has no `mode` input.

## IDs and links

`id` is a native entity identifier; `resourceId` identifies a public reference across
content types. Keep both as returned strings, including numeric-looking IDs. Do not
coerce them to numbers, invent prefixes or construct CDN paths.

Use `resourceId` with `get_resource` / `compare_resources`; use the tool-specific native
ID with `get_screen`, `get_video`, `get_creator`, `get_brand`, etc. `get_app` also accepts
recorded store/route IDs; `get_site` accepts the recorded site slug or ID.

For a user-supplied Inspicado link:

- `/apps/<storeId>/<slug>` identifies an app for `get_app`.
- `/reference/<appId>/<screenId>` identifies a screenshot for `get_screen`.
- `/journey/<appId>/<flowId>` identifies a flow for `get_flow`; a `step` query is a UI
  position, not an MCP argument.
- `/ugc/<videoId>` identifies a video for `get_video`.
- For site sections or full-page links, use `get_site` to resolve the matching returned
  reference; do not guess its `resourceId` from the URL or confuse a section with a page.

Use the returned canonical `url` in citations. Media URLs are for viewing; the public
reference URL and ID are the durable research note. Refresh an unavailable media link
through its detail tool rather than assuming a fixed expiry or rebuilding the path.

## Continuation and ordered detail

Search list results contain a kind-specific array (`apps`, `screens`, `flows`, `sites`,
`pages`, `sections`, `videos`, `creators`, `brands`; hooks use `hooks`). Cross-kind
search may return `groups` or `items`. Read the result envelope instead of guessing.

Keep every filter and `limit` unchanged when following `nextCursor`; pass it as `cursor`.
Alternatively pass returned `nextPage` as `page`. Pages are one-based. A changed query
or catalog may invalidate a cursor; restart once and deduplicate discovered resources.
Do not reuse a cursor between tools, kinds or editions.

Detail tools paginate child lists with `page` / `limit`. In a flow, preserve recorded
step order, including repeated screens. Do not globally deduplicate steps or claim a
complete journey until every relevant page is read. Retain an edition's identity rather
than stitching captures from different releases into an invented sequence.

## Media and supplementary MCP features

Selected image details (`get_screen`, `get_resource`, and a video's cover via `get_video`)
request inline images by default. The server can omit an image when media is absent,
unsupported, unavailable or exceeds its visual budget. Check `preview` status and the
actual image content blocks; a successful text response is not visual verification.
Set `includeImage: false` for a deliberately text-only follow-up. Video playback is a
resource link, not proof that the client played it.

The server also exposes `inspicado://guide`, `inspicado://capabilities`, and the
`inspicado://reference/{resourceId}` template through MCP resource discovery. Optional
prompts `compare_design_patterns`, `study_user_flow`, `study_creator_ad` take a `question`.
Use them when the host supports prompts; ordinary tools remain sufficient.

[examples.json](examples.json) contains schema-checked argument examples. Values in angle
brackets represent IDs or cursors from an earlier response; substitute actual returned
values before making a call.
