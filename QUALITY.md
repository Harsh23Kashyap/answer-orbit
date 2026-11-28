# Website quality record

28 November 2026. The application is public; local checks, hosted byte verification and official performance measurements are recorded separately. Numerical validation is documented separately in VALIDATION.md.

## Native browser review

The actual application was reviewed in the native in-app browser, including the opening, workbench, primary results, application exercises, source disclosures and editing utility. A complete page screenshot is retained privately (actual JPEG bytes, 1280×6357; filename root-full-page.png). Section and interaction screenshots are separate. The initially long default question was replaced with a readable actual disagreement for presentation only; all original evaluation cases remain unchanged.

Native interactions verified all 24 order buttons, keyboard range Home/End, previous/reset steps, the three split choices and disagreement/empty queues, text search/clear, the two-system correctness-swap exercise, valid pack building, duplicate-choice rejection and rebuilding after text changes. The actual downloaded structural pack contains all 24 orders with correct 96 identity/text mappings. A real case JSON download was verified for Mercury_7082758, with all 24 measurements, four choices and explicit data attribution. Starting at order 23 completes at 24/24 and restores the unpressed Play state; motion-off changes the control to “Step through orders” and advances manually.

The source editor initially opened as a tiny native dialog because its absolutely positioned child could not size the parent. Automated accessibility alone did not catch this usability failure. The original source-state receipt remains, and is superseded by the corrected native full-viewport view. The corrected desktop dialog measures 1280×720; Content/Styles/Back and Cancel work. Back restores the source trigger; Cancel restores edit-btn and contenteditable=false. The corrected 390px/250% source fixture has document width 390/body 40px, no geometric overflow, and 0 axe violations/20 passes/one contrast incomplete concerning the line-number gutter overlap. Its foreground/background token pair was manually calculated.

A shared occurrence was also corrected in Cache Ledger without changing its scientific results. The current site’s app actions are suspended during page editing; saved research JSON is never changed by the editor. Physical-device, actual OS reduced-motion and every formatting-menu operation have not been tested.

## Accessibility and reflow

The private same-origin harness uses native controls to select exact-width iframes and prepare enlarged/disclosure/editor states. Those authored DOM-event fixtures are distinguished from direct native real-page actions. Every axe run covers the whole current document, with no node/rule exclusions. Incomplete checks are retained, not counted as passes.

| Observed state | Geometry | Violations | Passes | Incomplete nodes |
|---|---|---:|---:|---:|
| Desktop default light | 1440px frame|0|46|25 contrast nodes|
| Tablet 200% | 768px frame/document,32px body|0|46|25 contrast nodes|
| Phone 250%, expanded light | 390px frame/document,40px body|0|50|25 contrast nodes|
| Phone 250%, expanded dark | 390px frame/document,40px body|0|50|25 contrast nodes|
| Phone 250%, visible editor | 390px frame|0|49|31 contrast nodes|
| Phone 250%, corrected usable source editor | 390px frame/document,40px body|0|20|1 contrast node|

Twenty-five manual palette/role calculations cover light/dark SVG labels, chart legends, ordinary/secondary/result text, primary actions, instrument labels and source text/gutter. The minimum checked ratio is 5.0416:1. These calculations support token contrast; they do not resolve all overlap/per-pixel cases or substitute for native spoken-reader testing. The accessibility tree exposes named regions, form labels, current order, top choices, method/count tables and source-edit controls. No native spoken screen-reader pass is claimed.

## Error and storage states

An explicitly authored one-shot 503 summary response produces a visible saved-results error and Retry restores the data. A one-shot 503 case response shows “Saved question could not be loaded”; Retry restores the selected case without inventing values. Blocked-storage and corrupt-preference fixtures load successfully with no captured JavaScript errors. Case selection clears old answer/score views and disables playback/download while a replacement case is loading; late responses cannot replace a newer selection.

The raw reports, native screenshots and downloads remain local under website/qa and analysis. They are excluded from the public site. A passed numeric export check or axe run is not evidence of a real model call, field accessibility, production safety or hosted delivery.

## Performance and delivery

The initial state has no automatic hero/model animation. Finite user-triggered mapping traces and probability transitions use bounded motion; reduced motion uses manual stepping. Fonts are self-hosted, preloaded and display optional to avoid late swaps. Figures are local SVG/PNG exports. Whole-case JSON is fetched on demand; the site performs no inference or analytics call.

The measured runtime is 58c1684597a469ba21dc2bf897ec043b3bd917c7. Exact-head CI/Pages 46165104167 passed. All 258 served HTML/module/data/font/figure assets returned 200 and match local bytes; .nojekyll is a deployment marker excluded from HTTP checks. The live opening and actual saved negative result were checked natively. Later documentation-only commits preserve this runtime.

Official PageSpeed report 07vkruzsik86xc3c3qyaef, 28 November 2026 at 21:58:50 IST, Lighthouse 13.6.0: performance/accessibility/best-practices/SEO are 100/100/100/100 on both mobile and desktop. Mobile FCP/LCP 933 ms, Speed Index 2463 ms, TBT 0 ms, CLS 0. Desktop FCP/LCP 273 ms, Speed Index 276 ms, TBT 0 ms, displayed CLS 0.003 (the calculator URL rounds it to 0). This is the first measurement of this runtime; no score retry was used. No field/CrUX data is available, and no real-user latency is claimed.

Report: https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-answer-orbit/07vkruzsik86xc3c3qyaef?form_factor=mobile
