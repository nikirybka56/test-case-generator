# Web & Mobile Application Testing Reference

> Domain-specific test triggers, 3-tier architecture rules, web heuristics, accessibility checks, and mobile/device strategy. Pair with [test-design-core.md](./test-design-core.md) for core techniques and [heuristics-general.md](./heuristics-general.md) (Sections 1–5) for gap analysis and `Data Type Attacks`.

## 1. Architecture Segmentation & Component Sourcing (Web / Mobile C/S)

- **3-Tier Isolation**: Segment and test **Presentation (Tier 1)**, **Business Logic (Tier 2)**, and **Data Layer (Tier 3)** independently BEFORE running full E2E tests to isolate defect origin.
- **UI Test Boundary (`TuTTu`)**: Separate **Testing the UI** (layout, controls, browser/device rendering) from **Testing Through the UI** (business rules and workflows).
- **In-House Components**: Run White-Box + Black-Box unit/module tests and code reviews prior to integration.
- **Third-Party / Purchased Components** (payment, shipping, banking, hosted services): NEVER rely on vendor QA; run independent Black-Box system tests validating external interfaces and return payloads BEFORE integration.
- **Production Environment Parity**: For financial transactions or perf-sensitive systems, replicate prod hardware, OS/DB versions, routers, switches, and firewalls in test env; maintain prod-to-test sync.

## 2. Web Application Testing

### 2.1 3-Tier Architecture & Stateful Web Matrix (`Trigger -> Required Test Cases`)

| Tier & Trigger | Required Test Cases & Checks |
|---|---|
| **Tier 1 — UI Content & Copy** | Verify consistent fonts, colors, layout, and graphic size/resolution across browsers; audit spelling, grammar/style, terminology, and factual accuracy (legal/credibility risk). |
| **Tier 1 — Initial Page & Form UX** | Verify initial cursor focus lands in expected input on load, default action button is selected, and every user action returns clear acknowledgment feedback. |
| **Tier 1 — Site Navigation & Assets** | Run automated broken-link, missing-page, and missing/moved-graphic checks in regression; model complex multi-page click/button flows with White-Box branch/path coverage. |
| **Tier 1 — Cross-Browser & Client Scripting** | Test target `Browser x OS x Version` matrix (Chromium, WebKit/Safari, Gecko/Firefox); cover client-side JS/TS execution, HTML5/CSS3 layout, SPA routing / History API, Web Storage (`localStorage`/`sessionStorage`/`IndexedDB`), and Service Workers / PWA behavior; flag undefined browser support matrix as a spec gap. |
| **Tier 2 — User Input Collection** | Validate exact format/length (phone, IDs, currency, email, credit card); test localization and multibyte character sets for data truncation. |
| **Tier 2 — E-Commerce / Stateful Transactions** | Exercise full flow (`search -> cart -> cross-sell -> reviews read/write -> account create/login -> tax & shipping calc -> payment -> email confirm`); assert **100% rollback** on failed/cancelled transactions and external roundtrips (CC validation, banking, address verification). |
| **Tier 2 — Performance & Stress SLAs** | Audit routers, servers, and firewalls for throttling first; run multi-login **Stress Testing** executing full realistic journeys (search + cart + checkout, NOT just homepage loads) up to failure point vs. latency/throughput SLAs. |
| **Tier 3 — DB Operation Response Time** | Benchmark isolated SQL operations (`INSERT`, `DELETE`, `UPDATE`, `SELECT`) separately from business flows; audit RDBMS configuration for bottlenecks. |
| **Tier 3 — Data Storage Integrity** | Verify stored vs. collected data: datatype/length truncation, numeric precision loss, **Time Zone alignment** (client vs. web vs. app vs. RDBMS), multibyte storage doubling and padded query returns, and accuracy/freshness of reference tables (sales tax, ZIP codes, time zones). |
| **Tier 3 — Fault Tolerance & Recoverability** | Validate **MTBF** and **MTTR** targets: standby DB failover of active transactions, graceful handling when DB is down, destructive backup recovery tests (attempt unrecoverable DB), multi-site replication currency, DB node link cuts, server/power crash mid-write. |
| **Network Contingency** | Inject Internet, ISP, and internal LAN outages plus redundancy failover switches to test contingency plans and assert graceful degradation. |

### 2.2 Browser Navigation, Input, Syntax & Preferences Heuristics

| Category | Trigger | Required Test Cases & Checks |
|---|---|---|
| **Navigation & Session** | Multi-page form, tx, or routed flow | Click browser **Back** (check `'Expired'` messages & double-posted transactions); **Refresh** mid-flow and post-submit; **Bookmark** URL; **Open Bookmark when Logged Out** (verify access denial/redirect); **Hack URL** (alter/strip params + `Data Type Attacks`); open **Multiple Browser Instances** simultaneously; test `Swipe / Tap / Pinch`. |
| **HTML Form Input** | Text input or `<textarea>` | Apply Section 4 `Data Type Attacks` ([heuristics-general.md](./heuristics-general.md)); inject **HTML / JS payloads** (tags & scripts -> verify XSS prevention); check exact **Max Length** on inputs; enter **`> 5000` chars** in TextAreas. |
| **Frontend Syntax** | Rendered HTML/CSS | Run **HTML Syntax Checker** and **CSS Syntax Checker**. |
| **Browser Preferences & Storage** | Settings, cookies & responsive view | Toggle **JavaScript Off**; block **Cookies** / inspect auth cookie flags (`Secure`, `HttpOnly`, `SameSite`); test cleared/quota-exceeded `localStorage`/`sessionStorage`; **Resize Browser Window** (breakpoints); **Change Font Size** / **Zoom 200%**. |

### 2.3 Web Accessibility (A11y) Checklist

| A11y Surface | Mandatory Verification Checks |
|---|---|
| **Keyboard** | Full **Keyboard Navigation** (all functionality operable); **Skip-to link** on first tab; **No traps** in menus/subsections; **visible focus indicator**; pop-ups receive focus and can be dismissed. |
| **Context & Semantics** | Descriptive **Links**; descriptive **Alt-text** (or hidden if decorative); explicit **Form input labels**; **only one `<main>` element**; **Country and language** defined; **plain language**. |
| **Content & Media** | **CamelCase in hashtags** (e.g., `#TestCaseGenerator` for screen readers); **No all-capitals text**; **No justified text**; **Zoom to 200%**; **Gender-neutral** copy; **acronyms explained**; **clear instructions**; **Good contrast**; **More than just color** for status (e.g., green tick); **`Seen and Heard`** (visible content announced by screen reader; audio content has transcript, subtitles, captions, or audio descriptions). |

## 3. Mobile, Device & Tablet Testing

### 3.1 Mobile Network, Carrier & Device Environment Triggers

- **Cellular / Unstable RF Links** (`3G/4G/5G`, weak Wi-Fi, captive portals, Airplane Mode): Assume variable bandwidth, high latency, packet loss, and IPv6-only/NAT64 carrier networks (NEVER rely solely on stable office Wi-Fi).
- **Carrier Proxies & Throttling**: Test for (1) carrier compression/proxy interference or stripped HTTP headers; (2) TLS/VPN/corporate proxy failures; (3) throttled high-volume responses; (4) blocked ports/endpoints; (5) seamless handoff between Wi-Fi and cellular.
- **Regional / Multi-Carrier Scope**: Test on target carrier networks and locales in actual operating regions (via local testers or remote device farms).
- **Device & Runtime Universe**: Explicitly define supported OS/device matrix (iOS/Android versions, screen sizes/densities, notches/safe areas, foldables), **mobile browsers & WebViews** (`WKWebView`, Android System WebView), Dark Mode, system font scaling (Dynamic Type), multitasking/split-screen, local cache limits, **distinct mobile user personas** (accessibility), and **analytics/event tracking** accuracy & privacy.

### 3.2 Unified Mobile & Device Test Matrix

| Category / Dimension | Required Test Cases & Checks |
|---|---|
| **Install, Upgrade & Platform Guidelines** | Store compliance (Apple App Store / Google Play): clean install, upgrade preserving user data/sessions, complete uninstall (no orphaned state), downgrade/migration handling, and OS HIG/Material conformance. |
| **Network & Offline Resilience** | Sudden signal loss, Airplane Mode toggle, Wi-Fi <-> 4G/5G handoff, high latency/packet loss; offline cache/sync recovery, session reinitialization, and **preventing duplicate purchases/transactions** on mid-checkout reconnect. |
| **Interrupts, Permissions & Lifecycle** | Incoming call/SMS/push notifications, alarms, backgrounding/foregrounding, OS process kill under memory pressure, lock screen, split-screen/PiP; **OS runtime permissions** (camera, location, notifications, photos: allow, deny, "don't ask again", revoke in OS settings); **Deep Links / Universal Links** (cold start, warm start, logged out). |
| **Look, Orientation & Ergonomics** | Layout alignment across densities, notches/safe areas, foldables, Dark Mode, Dynamic Type/font scaling; portrait/landscape **Orientation** transitions with state/input retention; gesture ergonomics (`Swipe / Tap / Pinch / Long-press`). |
| **Inputs, Keyboards & Biometrics** | Touch gestures, stylus, native & third-party soft keyboards (keyboard overlap over inputs, autocomplete/autocorrect, emoji), copy/paste, hardware back/volume keys, biometrics (FaceID/TouchID fallback to PIN), and `Data Type Attacks`. |
| **Performance, Memory & Latency** | Cold/warm launch time, frame drops/jank, **Feedback Latency** (visual/haptic tap feedback within SLA), **Low-RAM / Low-Storage** stability without crash or data corruption, and background CPU/memory leak checks. |
| **Battery & Power States** | Entering/exiting **Charging Mode** and **Low Power / Battery Saver** mode (background sync/throttling); active & background battery drain; unexpected power-off / 0% battery mid-write (verify local storage/transaction integrity on restart). |
| **Time, Date & Security** | Time zones, manual clock shifts, 12h/24h formats, DST, boundary rollovers; secure local storage (Keychain/Keystore — no plaintext tokens/PII in logs/prefs/backups), certificate pinning/TLS, screenshot masking on sensitive screens, and URL/input attacks. |

### 3.3 Execution, Automation & Device Strategy

| Execution Target | Role & Mandatory Rules |
|---|---|
| **Emulators** | Run first for bulk functional, negative, and automated regression suites (fast, cost-effective, multi-profile). **Automation**: ensure scriptability, testability hooks, and repeatable execution (`TuTTu`: isolate UI vs. logic). *Limitation: CANNOT catch device rendering/color-depth bugs, hardware quirks, or real carrier behavior.* |
| **Real Devices** | Mandatory final gate for responsiveness, color depth/layout, carrier transcoding, mobile browsers/webviews, and call/SMS/battery/CPU interactions. *Constraint: locked-down devices block metering/debugging agents -> isolate slowdowns by trial-and-error across app, transcoder, and carrier.* |
| **Generic Manual Scripts** | Across multiple device types, write **device-agnostic steps** (e.g., `"Send SMS message"`, `"Return to e-book"`, NEVER `"Press OK"` or `"Press Send"`). Store under change control; audit and eliminate low-value scripts failing to uncover defects. |
