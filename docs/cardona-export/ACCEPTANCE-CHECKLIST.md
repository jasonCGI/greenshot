# Preview acceptance checklist

## HDR acceptance matrix

Record Windows version, display geometry, Advanced Color state, SDR white level, app version, capture method, compression and brightness. Use a known HDR reference pattern; do not infer accuracy from an arbitrary desktop screenshot.

| HDR check | Required observation | Status |
|---|---|---|
| Region on HDR | Correct crop, readable SDR UI, distinct bright patches | Pending native observation |
| Window on HDR | FP16 path and no GDI substitution on failure | Pending native observation |
| Window spanning HDR and SDR | FP16 requested, geometry intact, white-level tradeoff recorded | Pending native observation |
| Full HDR display | Physical dimensions and repeat frames | Native smoke passed at 5120 by 2160; calibrated highlight pattern pending |
| Mixed all-monitor capture | Per-monitor SDR normalization and correct seams, including negative coordinates | Pending native observation |
| Monitor unavailable or protected | Failure visible; no incomplete HDR result presented as success | Pending native observation |
| Original JPEG XR | Values above 1 survive; color-managed viewer recognizes scRGB | Synthetic round trip automated; HDR viewer pending |
| Original after region crop | Only selected pixels exported; no cursor or annotations | Synthetic crop automated; native workflow pending |
| Brightness and compression | Affect new captures; no Windows setting changes | Synthetic mapper automated; native workflow pending |

Status: deterministic checks and native monitor/repeated-frame smoke checks passed. Native capture requires execution outside the development sandbox. Remaining interactive and calibrated checks below are pending; offscreen rendering does not count as interaction.

Use the isolated launcher, keep installed Greenshot closed, and record Windows scaling, screen resolutions, UI size, format, and expected/observed result for each check.

| Check | Expected result | Status |
| --- | --- | --- |
| PNG Preserve, Web 72, Print 300, Custom | Pixels unchanged; expected density metadata; source unchanged | Automated coverage; native save pending |
| JPEG resolution and quality | Correct density and quality; no silent resize | Automated coverage; native save pending |
| WebP lossy/lossless | Save As offers .webp; correct compression; no PNG/JPEG DPI claim | Encoder/UI coverage; native Save As pending |
| Existing filename | Overwrite or Save As follows configured policy; cancellation keeps existing file | Pending native check |
| Invalid Custom DPI and Cancel | Cannot confirm an invalid active value; cancel keeps source and file unchanged | Automated coverage; native keyboard check pending |
| UI sizes 100, 125, 150, 200 | Controls readable; scrolling reaches every action; image zoom/pixels unchanged | Offscreen coverage; native navigation pending |
| Windows scaling 100%, 150%, 200% | UI size remains independent; dialogs remain reachable | Pending native check |
| Inches/cm resizing | Expected rounded pixels; aspect lock works; enlargement requires acknowledgment | Automated coverage; native check pending |
| Built-in profiles | Explicit Apply changes export preferences only | Automated coverage; native check pending |
| Custom profile restart/delete | Normal exit and restart retains profile; delete keeps current settings | Model/INI coverage; process restart pending |
| Keyboard | Tab order, dropdowns, validation, scrolling, and actions remain usable | Pending native check |
| Monitor capture | All monitors, pointer monitor, and selected monitor match actual bounds | Pending native check |
| Photoshop placement | Open and Place behavior recorded independently against document settings | Pending native check |

For each failure, include reproduction steps, actual image dimensions/metadata where relevant, and a screenshot. Do not promote the preview to a stable release until the required native checks pass.

## October 5 preview update

Save As exposes the current export format, DPI preset, and image pixels. Capture picker profile choices apply to one save and preselect the profile format without changing output defaults. A repeat launch of the same executable opens Preferences using the existing settings command. A different running installation retains the instance chooser or isolated-launcher guard. Native launch, Save As, cancellation, keyboard, and monitor acceptance remain pending.

## October 7 sprints

See [the sprint record](SPRINTS-2026-10-07.md) and [illustrated guide](SETTINGS-GUIDE.md). Added protected profile editing/rename/duplication and transactional XML import/export, final-format Review and Save As, stable shared-preference launcher, and local diagnostics. Fixed export-cache separation for automatic palette settings. Native acceptance remains open.

- [ ] Cancel a profile edit and verify both saved profile and output defaults are unchanged.
- [ ] Rename/duplicate a profile; import a conflicting file and verify the entire import is rejected.
- [ ] Choose Review and Save As with the default prompt off; change JPEG to PNG and inspect final DPI/pixels.
- [ ] Cancel filename/review/overwrite; verify an existing file is unchanged.
- [ ] Normally Exit an older preview, adopt the stable launcher, and verify UI size and custom profiles migrate.
- [ ] Launch again and verify Preferences activates while unsaved editor work remains.
- [ ] Check keyboard order, 100/125/150/200 percent UI size, and mixed-monitor capture.
