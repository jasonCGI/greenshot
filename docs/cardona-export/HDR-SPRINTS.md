# HDR capture program

Cardona Pipeline Tools development fork. December 5, 2026.

## Sprint 1 Capture audit

The existing optional Windows Graphics Capture path can request R16G16B16A16_FLOAT and query a display's SDR white level. It was disabled by default. Legacy GDI uses a 24-bit DIB and cannot preserve HDR values. The old CPU fallback produced values above 1 and then clamped them, collapsing every highlight above SDR white. The GPU WhiteLevelAdjustment path differed from the fallback and did not provide the same highlight shoulder.

Hardware acceptance must cover region, application window, one display, all displays, negative monitor coordinates, HDR/SDR seams, and display reconfiguration. Deterministic synthetic FP16 fixtures are separate from captures of a calibrated HDR display. No HDR display setting is changed by this fork.

## Sprint 2 Capture routing

Automatic correction is enabled by default for intersecting HDR displays, independently of the older optional WGC preference. A spanning application window requests FP16 if any intersected display reports HDR. Monitors are captured and tone-mapped individually before region composition. A failed required HDR capture stops instead of quietly substituting GDI. A failed monitor in a composed WGC capture discards the incomplete image.

Detection uses the existing Advanced Color DisplayConfig implementation. Native mixed-display, hot-plug and protected-window acceptance remains required. An unsupported or unavailable WGC session returns an error; explicitly disabling automatic correction permits legacy behavior. SDR-only capture is otherwise unchanged.

## Sprint 3 SDR preview and normal exports

Capture preferences expose automatic HDR correction, highlight compression, brightness from 25 to 400 percent, and original retention. The CPU reference mapper normalizes scRGB using display SDR white, applies brightness, preserves values up to half normalized SDR white, then compresses the RGB maximum into reserved output headroom while scaling all three channels together. It uses the IEC sRGB transfer function and straight alpha. Highlight compression therefore reduces SDR white to leave room for brighter content. Disabling compression restores normalized SDR white and clips brighter values explicitly.

The bitmap passed to the editor is already SDR. Clipboard and normal PNG, JPEG, WebP and JPEG XR Save As use this same SDR representation. Export DPI and Windows scaling do not alter tone mapping. This is a bounded artistic conversion, not a measured colorimetric match. CPU conversion cost needs measurement on the target display.

## Sprint 4 Original HDR export

Keep unedited HDR original is opt-in and retains straight-alpha linear scRGB values in memory, about 16 bytes per pixel (127 MiB at 3840 by 2160), in addition to normal images. Captures and original composites are bounded to 16 megapixels per surface. Cropping propagates only the selected original region; full clones share immutable originals. SDR monitor portions in a mixed original are decoded from sRGB with an 80-nit reference. The original is not modified by brightness or tone-map controls.

In the editor File menu, Save original HDR capture (.jxr, unedited) writes a lossless floating-point JPEG XR with floating-point scRGB pixel-format metadata (no embedded ICC profile). It is disabled if an original was not retained. It intentionally excludes annotations, resize effects and cursor overlays. Normal JPEG XR Save As is SDR. Export encodes a temporary file before replacing the selected destination, so codec failure does not truncate an existing file. Color-managed HDR viewer behavior remains a separate acceptance check. No AVIF, HDR PNG, HDR clipboard or HDR annotation support is claimed.

## Evidence and release boundary

The expanded selected regression suite passed all 608 tests: the prior 595 export/settings tests plus 13 deterministic HDR checks. A separate 16-check run passed synthetic mapping, settings, floating-point JPEG XR round trips, native HDR monitor capture, physical frame dimensions and repeated capture. The display reported HDR active, 5120 by 2160 physical pixels and an 80-nit SDR reference. Native capture is unavailable inside the development sandbox but succeeded outside it. These checks do not establish calibrated color accuracy or mixed-display acceptance. No installed copy was stopped or replaced. The build script adds 13 deterministic HDR tests to the selected regression suite; native checks remain a separate desktop run.

Primary references:
- https://learn.microsoft.com/en-us/windows/uwp/audio-video-camera/screen-capture
- https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range
- https://learn.microsoft.com/en-us/dotnet/api/system.windows.media.pixelformats.rgba128float
- https://learn.microsoft.com/en-us/dotnet/api/system.windows.media.imaging.wmpbitmapencoder
