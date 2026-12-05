from pathlib import Path
from html import escape
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.enums import TA_LEFT
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output' / 'pdf'
OUT.mkdir(parents=True, exist_ok=True)
TITLE = 'Greenshot export, made explicit'
SUBTITLE = 'Explicit exports and HDR-aware capture with reviewable evidence'
sections = [
('01', 'The workflow problem', [
('A small setting with downstream consequences', 'A screenshot can have the right pixels and still carry an unexpected resolution tag. Moving that file into a print-oriented or Photoshop workflow can introduce extra sizing decisions. The goal is to make those decisions explicit at export, not to change a capture silently.'),
('Separate three decisions', 'Pixel dimensions describe the image grid. Resolution metadata describes a nominal physical size. Compression describes how the grid is encoded. Changing one should not quietly change the others. This project adds export controls to an unofficial Greenshot development build, under Cardona Pipeline Tools.'),
('What is implemented', 'PNG and JPEG offer Preserve, Web 72, Print 300, and validated Custom resolution. Quick Preferences shares the same setting. Still-image WebP offers explicit lossy and lossless modes. Output settings adds explicit Apply for Web PNG, Print JPEG, Lossless WebP, and up to 20 saved custom export profiles. Profiles change export preferences without resizing pixels. The resize dialog accepts pixels, percentages, inches, and centimeters with explicit DPI and upscaling acknowledgment. A saved UI size preference enlarges application controls separately from image zoom.'),
('What this paper does not claim', 'This is a development-preview whitepaper, not a production release announcement. The installed application has not been replaced. Interactive acceptance of the latest copied preview is still pending. Source is published in the jasonCGI/greenshot fork. No official Greenshot endorsement or upstream acceptance is implied.')]),
('02', 'Pixels first. Metadata second.', [
('DPI is a familiar label; PPI is the image measurement', 'The interface uses DPI. For raster image resolution, pixels per inch (PPI) is the more precise term; printer dots per inch is different. Display density and Windows interface scaling are separate again. An export resolution tag cannot repair a mixed-monitor capture-coordinate problem. [1, 2]'),
('The same image, three nominal print sizes', 'For a 1200 by 800 pixel image, physical inches equal pixels divided by PPI. At 72 PPI the nominal size is 16.67 by 11.11 inches; at 96 PPI it is 12.50 by 8.33 inches; at 300 PPI it is 4.00 by 2.67 inches. None of those metadata-only assignments creates detail or removes pixels. [1]'),
('Why offer Web 72?', '72 is a preferred handoff convention for this workflow, not a browser requirement. For web work, size the image in pixels and control its displayed size in layout. A 96 PPI file is not inherently unsuitable for the web. The current development default remains Preserve; making Web 72 the default is a future decision. [1]'),
('The Photoshop resampling trap', 'With Resample disabled, changing resolution preserves pixel dimensions. With resampling enabled and physical size retained, changing a 1200 by 800 image from 96 to 72 PPI yields 900 by 600 pixels. This is a calculated example, not a measured application defect. Metadata-only export retains 1200 by 800. [2]'),
('Opening is not placing', 'Placing a file in an existing Photoshop document can involve fitting and transforms. Check the placed layer dimensions before attributing a size difference to its resolution tag. A specific 72-versus-96 placement issue still needs reproduction in the actual document and Photoshop version. [3]')]),
('03', 'An export contract users can see', [
('Preserve, presets, and Custom', 'Preserve keeps the source resolution, including different horizontal and vertical values. Web writes 72 and Print writes 300 without resizing. Custom accepts a whole number from 1 to 2400. Entering 72 as Custom remains a deliberate Custom choice, not a silent switch to the Web preset.'),
('One setting, several entry points', 'Output Preferences and Quick Preferences use a shared export-resolution setting. The quality dialog can select a resolution for a save when enabled. Quick Preferences refreshes its selection when opened and respects fixed settings. Cancelling its Custom prompt leaves the choice unchanged. Quality-dialog Cancel keeps settings unchanged; Main Preferences Cancel does not roll back valid live edits.'),
('Safe ownership of image data', 'The output path can borrow a source image, and color reduction can replace an export bitmap. Applying resolution to the wrong object could alter later operations or lose the intended tag. The implementation keeps source data unchanged and applies metadata to the final PNG/JPEG export image.'),
('Save from the capture picker', 'Built-in and custom profile choices apply to one save without changing defaults. Save As preselects the profile format, which can still change. Fixed policies hide profile choices. Picker and editor Save As labels show format, DPI preset, and image pixels; the final format and quality prompt control the export.'),
('A live export summary', 'The quality dialog shows the rendered pixel dimensions, selected PNG/JPEG resolution, nominal inches and centimeters, and compression. Changes update the summary before confirmation without committing settings. WebP identifies its compression mode and states that the DPI presets do not apply. The summary appears when the quality prompt is enabled.'),
('Keep resizing explicit', 'Pixels and percentages use consistent integer rounding. Locked resize fits both bounds and can leave one unfilled; unlocked resize uses exact dimensions and can change proportions. Inches or centimeters use a whole-number DPI from 1 to 2400. Unlocked 4 by 3 inches at 300 DPI produces 1200 by 900 pixels and sets 300 DPI on the resized image. Enlarging requires Allow upscaling acknowledgment and adds no detail. Later export presets can override that resolution.'),
('Validate before allocating', 'Resize validation limits each axis to 32767 pixels and total area to 100 million pixels. Invalid input disables confirmation with an explanation. Results that round below one pixel are rejected, not silently clamped. Bicubic sampling remains unchanged.')]),
('04', 'WebP: choose the loss, not a label', [
('Both modes are compressed', 'Lossy and lossless are the correct choices. Lossless is not an uncompressed WebP format. WebP supports both forms of compression and transparency; this project adds still-image export only. It does not promise animation or color-profile preservation. [4]'),
('Lossy: a deliberate quality tradeoff', 'The preview exposes a quality value from 0 to 100, independent of JPEG quality. Tests verify the output route and exact alpha behavior, not identical lossy RGB pixels. A quality value is not a universal visual-quality score or a guaranteed file-size reduction.'),
('Lossless: preserve the rendered grid', 'The implemented lossless route preserves rendered RGBA values, including RGB hidden under transparency. It ignores the inactive lossy quality setting and bypasses palette reduction. Exact pixel preservation is tested for the generated cases; arbitrary real-world artwork still needs review.'),
('Resolution scope stays narrow', 'The PNG/JPEG resolution presets are not applied to WebP. Selecting a WebP export does not imply density, profile, or animation metadata preservation. GIF, BMP, TIFF, and Greenshot project files are also outside the new DPI preset contract.'),
('Reject invalid export requests early', 'Invalid WebP quality and oversized final output are checked before creating or truncating the main or temporary output file. Validation uses the image size after effects. Focused regressions check rejection, unchanged source data, and isolated temporary-file behavior.'),
('No invented compression benchmark', 'This paper reports no project-wide percentage saving or performance gain. File size depends on content and settings. A publishable comparison should use a fixed screenshot corpus, record dimensions and encoder settings, and review text, edges, gradients, and transparency.')]),
('05', 'Size the interface, keep the pixels', [
('A preference inside Greenshot', 'Preferences, General, UI size offers 100%, 125%, 150%, and 200%, with a Reset to 100% button. The setting applies live to open application controls and persists through the normal preference save. Fixed policy settings remain authoritative.'),
('Separate UI size from image zoom', 'This is an application magnification preference; it does not change Windows scaling. WinForms menus and toolbars grow while the editor canvas retains its image dimensions, pixels, resolution tags, and zoom. WPF dialogs scale their layout and text together.'),
('Fit the available screen', 'Scaled dialogs use a stable scrolling container and are bounded by the current monitor working area. When the full layout cannot fit, scrolling keeps controls reachable. Repeated size changes use the original layout baseline rather than multiplying a previously scaled size.'),
('Verified behavior and remaining checks', 'The focused suite tests saved sizes, invalid-value fallback, live updates, reset, unchanged image data and zoom, and the real Preferences selection. Offscreen renders cover all four UI sizes. Preferences, export-summary, and physical-resize offscreen renders cover all four sizes. Auto-height dialogs constrain their logical width so scaled text wraps. Native keyboard, popup, toolbar overflow, small-screen interaction, and mixed-monitor behavior still need supervised acceptance.')]),
('06', 'Evidence, limits, and the next gate', [
('Executed: 595 focused tests passed', 'The authoritative fresh build and focused test run completed October 7, 2026 after the four-sprint profile, review, launcher, and workflow changes: 595 passed, zero failures, errors, timeouts, or aborted tests. This is a selected regression suite, not the complete upstream test suite. [5]'),
('Build conditions matter', 'Fresh source assemblies and the test host were built without dependency restore, using cached prerequisites. A code self-review covered profiles, policy, storage, UI bindings, launcher migration, and packaging; identified issues were fixed. The normal restore graph previously failed when the package feed was unreachable and was not retested. Existing upstream analyzer warnings remain; a passing focused run is not a clean-build certification.'),
('Copied-preview evidence remains format-specific', 'The refreshed copied-library verifier passed ten PNG/JPEG exports at 1200 by 800. It checked density metadata, unchanged source, equal PNG pixel buffers, and copied assembly provenance. It does not compare JPEG pixels or exercise WebP and UI interaction. Those features have focused tests and still need native manual acceptance.'),
('Capture and launch choices', 'English labels distinguish application windows from monitors without changing capture geometry. Relaunching the same preview opens Preferences through the existing settings command. A different running installation requires normal Exit. Native repeat-launch acceptance is pending.'),
('Pending: the human workflow', 'The isolated copied package is prepared separately from the installed application. Native app control is unavailable in the current session, so the manual gate remains open. The release includes an acceptance checklist. Next exercise Quick Preferences, Custom cancel, WebP Save As, overwrite behavior, keyboard use, UI sizes from 100% through 200%, layout at different Windows scales, and Photoshop placement. Mixed-monitor capture and non-English labels need separate checks.'),
('Promotion is a decision, not a timer', 'Keep Preserve as the current default. Consider Web 72 later with a deliberate preference decision and migration review. An unsigned lightweight prerelease includes an isolated launcher, checksums, exact source provenance, and dependency notices. Finish native acceptance and an independent clean build before stable promotion. Source, review notes, and documentation are public.'),
('Project provenance', 'Public fork: github.com/jasonCGI/greenshot, branch codex/export-dpi-presets. The release manifest records the exact source commit. Upstream: greenshot/greenshot, base 118d1c1a11ee7b434a8235ee1d80482e0020a8a8. Verification remains local project evidence, not an independently reproduced certification. [5, 6]')])]
sections.append(('07', 'Profiles and reliable upgrades', [
('Edit a saved profile without changing defaults', 'Manage profiles offers a separate custom-profile editor, rename, and duplication of built-ins. The summary exposes format, DPI, and compression. Saving an edit changes the stored profile only; Apply explicitly changes output defaults. Inactive format controls are disabled.'),
('Move profiles as a complete transaction', 'Portable XML includes custom export profiles, without paths or capture settings. Import validates names, numeric bounds, storage size, and the combined 20-profile limit before committing anything. Duplicate or reserved names reject the complete import; existing profiles stay intact. XML external entities are prohibited.'),
('Review the actual save', 'Review and Save As is a per-save option even when automatic quality prompts are off. After filename and format selection, it shows the target, final format, rendered pixels, supported DPI, nominal print size, and compression. Cancellation preserves an existing file. An explicit remember-defaults choice can still update defaults.'),
('Use one launcher across preview versions', 'The installer verifies package hashes before updating a stable pointer and keeps the previous pointer. After normal Exit, the first stable launch backs up and migrates the old saved preferences. Later previews reuse shared settings and logs without overwriting those preferences. A different running preview is blocked; nothing is force-stopped.'),
('Small local diagnostics', 'The report lists source/version, process presence and response, and settings/log folder existence. It excludes log contents, preferences, screenshots, and window titles, and uploads nothing. Twelve simulated launcher checks passed, including migration, preservation, process guard, repeat-launch request, and rejection of corrupt packages. These checks do not prove native tray behavior.'),
('A cache correction found during review', 'Automatic color reduction now participates in the export cache key. Different profile settings cannot accidentally reuse the same rendered/encoded output. A real export-source regression covers both variants and repeated reuse. Native keyboard, overwrite-dialog, repeat-launch, mixed-monitor, and Photoshop acceptance remains pending.')]))
refs = [
('1', 'Adobe: Change the image size', 'https://www.adobe.com/learn/photoshop/web/image-resizing-basics'),
('2', 'Adobe: Cropping, resizing, and resampling', 'https://helpx.adobe.com/photoshop/kb/advanced-cropping-resizing-resampling-photoshop.html'),
('3', 'Adobe: Place files in Photoshop', 'https://helpx.adobe.com/photoshop/using/placing-files.html'),
('4', 'Google: An image format for the Web', 'https://developers.google.com/speed/webp'),
('5', 'Project evidence, recorded October 4, 2026', None),
('6', 'Public development fork and illustrated settings guide', 'https://github.com/jasonCGI/greenshot')]
figures = [
('profile-editor.png', 'Independent profile editing', 'A Print JPEG custom profile at 125% UI size. The name, format, DPI, quality, and review options belong to the saved profile. Inactive Custom DPI and WebP controls are disabled. Save profile changes the stored profile; Cancel preserves it. Output defaults only change through Apply.'),
('review-save.png', 'Review the final save', 'Review and Save As for a 1200 by 800 JPEG at 300 DPI and quality 90. The actual destination and format appear before saving. Cancel preserves an existing file. The remember-defaults checkbox is an explicit preference change.'),
('capture-profile-picker.png', 'One-save profiles and visible DPI', 'Capture destination picker with a 1200 by 800 preview. Save As identifies Preserve source DPI; profile choices show Web 72, Print 300, and WebP density scope. Selecting a profile opens Save As with its format preselected, without changing output defaults. This figure uses the default UI size.'),
('output-export-profiles.png', 'Output format and reusable profiles', 'Preferences > Output with Manage profiles expanded. The selected Web PNG summary shows 72 DPI, without applying that profile. Edit, import, export, rename, and duplicate controls are grouped behind Manage profiles; default format and quality controls continue below the scroll position.'),
('preferences-ui-size.png', 'UI size and capture labels', 'Preferences > General. UI size is set to 125%; Reset to 100% is beside it. Capture hotkeys distinguish monitors from application windows. This application setting is independent of Windows scaling.'),
('export-resolution-summary.png', 'Resolution and export summary', 'Quality dialog for a 1200 by 900 PNG. Print (300 DPI) displays a nominal size of 4 by 3 inches, plus compression. The disabled JPEG quality slider does not apply to PNG. Enable the quality prompt to use this dialog.'),
('resize-physical-size.png', 'Physical-size resizing', 'Editor > Resize. Unlocked 4 by 3 inches at 300 DPI results in 1200 by 900 pixels. Keep aspect ratio to derive the other dimension. Enlarging requires Allow upscaling acknowledgment; later export DPI presets may override the resized image tag.')
]

groups = [('Export DPI and summary source',203),('Resize image',57),('Resize dialog and physical size',77),('WebP backend',63),('WebP UI',21),('Quick DPI',34),('Format registry',11),('User interaction',56),('Settings',8),('Stream save',2),('Dialog smoke',1),('UI size and format discovery',20),('Export summary',5),('Export profiles and Output UI',31),('Export workflow acceptance',6)]


sections.append(('HDR', 'Capture HDR with an explicit SDR handoff', [
('Sprint 1: identify the loss', 'The capture audit found an existing optional FP16 Windows Graphics Capture path and a CPU fallback that still clipped highlights. Its old formula produced values above one and then clamped them to one. Synthetic FP16 fixtures separate this numerical defect from physical display calibration.'),
('Sprint 2: select the capture path', 'Automatic HDR correction selects WGC on intersecting HDR displays. Application windows request FP16 if any intersected display reports HDR. Each monitor is converted before region composition. A required HDR capture failure stops rather than silently substituting GDI; a missing monitor discards an incomplete WGC composition. Windows display settings are not changed.'),
('Sprint 3: one SDR representation', 'Capture preferences expose automatic correction, highlight compression, and 25 to 400 percent brightness. One reference CPU mapper normalizes by the display SDR white level, scales RGB together through a highlight shoulder, and uses the sRGB transfer function. Reserving highlight headroom lowers SDR white. Disabling compression preserves normalized SDR white and explicitly clips brighter values. The editor, clipboard and normal saves use the resulting SDR bitmap.'),
('Sprint 4: retain an original deliberately', 'Keep unedited HDR original is opt-in. It retains linear scRGB pixels in memory and preserves crop boundaries. Editor File offers Save original HDR capture as a lossless floating-point JPEG XR with floating-point scRGB pixel-format metadata (no embedded ICC profile). It excludes edits, resizing and cursor overlays. Normal JPEG XR Save As remains SDR. No HDR clipboard, HDR annotations, HDR PNG or AVIF support is claimed.'),
('Memory, display and viewer boundaries', 'An original adds about 16 bytes per pixel, or 127 MiB for 3840 by 2160, plus normal buffers. HDR surfaces and original composites are limited to 16 megapixels. Mixed originals decode SDR-monitor portions from sRGB using an 80-nit reference. This is a bounded artistic mapping, not a calibrated colorimetric match. Native HDR/SDR seams, protected windows, GPU timing and color-managed HDR viewer behavior remain hardware acceptance checks.'),
('Verification status', 'The expanded selected regression suite passed all 608 tests: the prior 595 export/settings checks plus 13 deterministic HDR checks. Sixteen focused checks now pass, including synthetic mapping, settings, floating-point JPEG XR round trips, and real HDR monitor capture with repeated frames and physical pixel dimensions. The desktop reported HDR active at 5120 by 2160 with an 80-nit SDR reference. Native capture failed inside the development sandbox and succeeded outside it; that restriction was not a display failure. Screenshots below are synthetic comparisons or actual controls rendered offscreen, not calibrated HDR monitor captures. The installed application has not been replaced or stopped.')]))
figures.extend([
('hdr-capture-settings.png', 'HDR capture preferences', 'Actual Capture preferences rendered offscreen at 100% UI size. Automatic correction, highlight compression, brightness and opt-in original retention are visible. This is not proof of native interaction.'),
('hdr-synthetic-comparison.png', 'Synthetic FP16 highlight ladder', 'Top: normalized white with highlights clipped. Bottom: corrected shoulder with reserved headroom. Left to right: linear 0, 0.25, 0.5, 1, 2, 4, 8 and 16 at an 80-nit SDR reference. This is synthetic numerical evidence, not a desktop screenshot.')])

css = '''
:root{--canvas:#F5F5FA;--surface:#fff;--text:#1A1A2E;--body:#3A3A52;--muted:#5A5A80;--accent:#533AFD;--border:#DDDDE8}
*{box-sizing:border-box}body{margin:0;background:var(--canvas);color:var(--body);font:17px/1.7 system-ui,sans-serif}header,main,footer{max-width:860px;margin:auto;padding:24px}header{display:flex;gap:24px;flex-wrap:wrap}a{color:var(--accent);text-underline-offset:4px}a:focus-visible{outline:3px solid var(--accent);outline-offset:4px}h1,h2,h3{color:var(--text);line-height:1.18}h1{font-size:clamp(32px,6vw,56px);letter-spacing:-.035em;max-width:15ch}h2{font-size:30px;margin-top:0}h3{font-size:20px;margin:26px 0 8px}p{margin:0 0 18px}.cover{padding:40px 0 32px;border-bottom:3px solid var(--accent)}.eyebrow{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}.subtitle{font-size:22px;max-width:35ch}.status{border-left:3px solid var(--accent);padding:12px 18px;background:var(--surface)}nav{padding:24px 0}nav a{display:block;padding:4px 0}section{padding:36px 0;border-bottom:1px solid var(--border);scroll-margin-top:24px}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;padding:8px;border-bottom:1px solid var(--border)}footer{font-size:13px}li{margin-bottom:12px;overflow-wrap:anywhere}@media print{header,nav,.download{display:none}body{background:#fff;font-size:11pt}main{max-width:none}section{break-inside:auto}h2,h3{break-after:avoid}a{color:#1A1A2E}}@media(prefers-color-scheme:dark){:root{--canvas:#0C0C18;--surface:#151526;--text:#F7F7FC;--body:#D8D8E8;--muted:#B4B4CC;--accent:#8B7CFF;--border:#3A3A52}}
'''
css += 'figure{margin:28px 0 40px}figure a{display:block}figure img{display:block;max-width:100%;height:auto;border:1px solid var(--border)}figcaption{font-size:15px;margin-top:12px}figure:nth-of-type(3) img{max-width:min(100%,475px)}.figure-note{color:var(--muted);font-size:14px}'
css += 'p,h1,h2,h3,a,td,th{overflow-wrap:anywhere}table{table-layout:fixed}'
parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
f'<title>{TITLE} | CardonaLab</title><meta name="description" content="A development-preview whitepaper on Greenshot DPI metadata, WebP export, resize safeguards, adjustable UI size, and focused test evidence."><link rel="canonical" href="https://cardonalab.dev/static/greenshot-export/index.html"><style>{css}</style></head><body>',
'<header><a href="/">CardonaLab</a><a href="/whitepapers">All whitepapers</a><a href="https://github.com/jasonCGI/greenshot">Source on GitHub</a><a href="https://github.com/jasonCGI/greenshot/releases/tag/cardona-hdr-preview-2026.12.05">Preview release</a><a href="https://github.com/jasonCGI/greenshot/blob/codex/hdr-capture/docs/cardona-export/SETTINGS-GUIDE.md">Settings guide</a></header><main><div class="cover"><p class="eyebrow">Cardona Pipeline Tools / Development whitepaper / December 5, 2026</p>',f'<h1>{TITLE}</h1><p class="subtitle">{SUBTITLE}</p><p>Jason Cardona / CardonaLab</p><p class="status">Unofficial Greenshot development preview. 608 selected regression tests and a separate 16-check HDR run passed, including native HDR capture; calibrated acceptance pending. Not a released or endorsed Greenshot product.</p><p class="download"><a href="greenshot-export-whitepaper.pdf">Download the whitepaper (PDF)</a></p></div><nav aria-label="Whitepaper contents">']
for num, title, _ in sections: parts.append(f'<a href="#section-{num}">{num} / {escape(title)}</a>')
parts.append('<a href="#settings-screenshots">08 / Settings screenshots</a></nav>')
for num,title,items in sections:
    parts.append(f'<section id="section-{num}"><p class="eyebrow">{num}</p><h2>{escape(title)}</h2>')
    for heading,body in items: parts.append(f'<h3>{escape(heading)}</h3><p>{escape(body)}</p>')
    if num=='02': parts.append('<table><caption>Calculated sizes for the same 1200 by 800 pixel image</caption><thead><tr><th scope="col">PPI</th><th scope="col">Nominal inches</th></tr></thead><tbody><tr><td>72</td><td>16.67 by 11.11</td></tr><tr><td>96</td><td>12.50 by 8.33</td></tr><tr><td>300</td><td>4.00 by 2.67</td></tr></tbody></table>')
    if num=='06': parts.append('<table><caption>Focused test distribution, total 595</caption><thead><tr><th scope="col">Group</th><th scope="col">Passed</th></tr></thead><tbody>'+''.join(f'<tr><td>{n}</td><td>{v}</td></tr>' for n,v in groups)+'</tbody></table>')
    parts.append('</section>')
parts.append('<section id="settings-screenshots"><p class="eyebrow">08</p><h2>Settings screenshots</h2><p class="figure-note">These images render the actual WPF application controls offscreen. Preferences, profile editor, and review figures use 125% UI size; the capture picker uses its default size. They are not design mockups or native desktop captures, and they do not establish manual acceptance. Click an image for its full-size PNG.</p>')
for filename,heading,caption in figures:
    parts.append(f'<figure><h3>{escape(heading)}</h3><a href="images/{filename}" aria-label="View full-size: {escape(heading)}"><img src="images/{filename}" alt="{escape(heading)}. {escape(caption)}" loading="lazy"></a><figcaption>{escape(caption)}</figcaption></figure>')
parts.append('</section>')
parts.append('<section><h2>References and evidence</h2><ol>')
for num,label,url in refs: parts.append(f'<li><a href="{url}">{escape(label)}</a></li>' if url else '<li>Local project record: source-audit.json and sprints-1-4-verified-20261007.trx. Build and acceptance notes distinguish executed checks from pending work. These records are not published as downloads.</li>')
parts.append('</ol><p>External references reviewed October 4, 2026. Calculated examples are explanatory, not measured Photoshop results. Greenshot is an upstream open-source project; this paper describes unofficial local changes.</p></section></main><footer>CardonaLab / Cardona Pipeline Tools / Whitepaper v2.0 / December 5, 2026</footer></body></html>')
(ROOT/'index.html').write_text('\n'.join(parts),encoding='utf-8')

pdf=OUT/'greenshot-export-whitepaper.pdf'
c=canvas.Canvas(str(pdf), pagesize=(612,792))
c.setTitle(TITLE);c.setAuthor('Jason Cardona / CardonaLab');c.setSubject(SUBTITLE)
normal=ParagraphStyle('body',fontName='Helvetica',fontSize=10.2,leading=14.0,textColor=HexColor('#3A3A52'))
small=ParagraphStyle('small',parent=normal,fontSize=8.5,leading=12)
head=ParagraphStyle('head',parent=normal,fontName='Helvetica-Bold',fontSize=12.5,leading=16,textColor=HexColor('#1A1A2E'))
def chrome(page):
    c.setFillColor(HexColor('#533AFD'));c.rect(44,745,524,3,fill=1,stroke=0)
    c.setFont('Helvetica-Bold',9);c.drawString(44,762,'CARDONALAB / CARDONA PIPELINE TOOLS')
    c.setFillColor(HexColor('#5A5A80'));c.setFont('Helvetica',8)
    c.drawString(44,29,'Development whitepaper / December 5, 2026');c.drawRightString(568,29,str(page))
def para(text,y,style=normal):
    p=Paragraph(text,style);w,h=p.wrap(524,y-60)
    if y-h<55:
        global page
        c.showPage(); page+=1; chrome(page); y=708
        w,h=p.wrap(524,y-60)
    p.drawOn(c,44,y-h);return y-h-9
page=1
chrome(page);y=708
y=para(TITLE,y,ParagraphStyle('title',parent=head,fontSize=31,leading=35))
y=para(SUBTITLE,y,ParagraphStyle('subtitle',parent=normal,fontSize=17,leading=23))
y=para('Jason Cardona / CardonaLab',y,head)
y=para('<link href="https://github.com/jasonCGI/greenshot" color="#533AFD">Source and settings guide: github.com/jasonCGI/greenshot</link>',y,small)
y-=24
y=para('DEVELOPMENT PREVIEW / NOT A PRODUCTION RELEASE',y,head)
y=para('An unofficial Greenshot improvement project. Make export resolution, compression, resizing, and interface size explicit without quietly changing the captured pixels.',y)
y=para('608 selected regression tests and a separate 16-check HDR run passed, including native HDR monitor capture. Calibrated color and mixed-display acceptance remain open. The installed application is unchanged.',y)
y-=25
for num,title,_ in sections:y=para(f'{num} / {title}',y,head)
y=para('08 / Settings screenshots',y,head)
y-=15
y=para('Core principle: changing a resolution tag must not be confused with resampling an image. Web 72 is a workflow preference, not a browser requirement.',y)
c.showPage()
for num,title,items in sections:
    page+=1;chrome(page);y=708
    y=para(f'{num} / {title}',y,ParagraphStyle('section',parent=head,fontSize=24,leading=29));y-=9
    for heading,body in items:
        y=para(heading,y,head);y=para(escape(body),y)
    c.showPage()
for filename,heading,caption in figures:
    page+=1;chrome(page);y=708
    y=para('08 / Settings screenshots',y,ParagraphStyle('figure-section',parent=head,fontSize=24,leading=29))
    y=para(heading,y,head)
    y=para('Actual application controls rendered offscreen; Older Preferences figures use 125% UI size; HDR preferences and the capture picker use the default size. Not a native desktop capture or proof of manual acceptance.',y,small)
    picture=ImageReader(str(ROOT/'images'/filename));iw,ih=picture.getSize()
    scale=min(524/iw,470/ih)
    width,height=iw*scale,ih*scale
    c.drawImage(picture,44+(524-width)/2,y-height,width=width,height=height,mask='auto')
    y-=height+16
    y=para(escape(caption),y,normal)
    c.showPage()
page+=1;chrome(page);y=708
y=para('Evidence index and references',y,ParagraphStyle('section2',parent=head,fontSize=24,leading=29))
y=para('Focused test distribution / 595 total',y,head)
data=[['Test group','Passed']]+[[n,str(v)] for n,v in groups]
t=Table(data,colWidths=[410,114],rowHeights=17)
t.setStyle(TableStyle([('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9),('TEXTCOLOR',(0,0),(-1,-1),HexColor('#1A1A2E')),('BACKGROUND',(0,0),(-1,0),HexColor('#EEEEFF')),('LINEBELOW',(0,0),(-1,-1),.4,HexColor('#DDDDE8'))]))
_,h=t.wrap(524,600);t.drawOn(c,44,y-h);y-=h+20
for num,label,url in refs:
    y=para(f'[{num}] {escape(label)}',y,small)
    if url:y=para(f'<link href="{url}" color="#533AFD">{url}</link>',y,small)
    else:y=para('Local source-audit.json and sprints-1-4-verified-20261007.trx; not public downloads. Selected test suite only, not full upstream coverage.',y,small)
y=para('References reviewed October 4, 2026. Calculations are explanatory. This paper is not an official Greenshot release or endorsement. Licensing and distribution review remain separate release gates.',y,small)
c.save()
reader=PdfReader(str(pdf))
assert len(reader.pages)>=2+len(sections)+len(figures)
assert all(p.extract_text().strip() for p in reader.pages)
assert sum(v for _,v in groups)==595
assert '\u2014' not in (ROOT/'index.html').read_text(encoding='utf-8')
print(f'Created {len(reader.pages)} pages; 595-count reconciled; HTML and PDF ready for rendering.')
