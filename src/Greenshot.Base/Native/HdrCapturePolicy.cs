// Cardona Pipeline Tools. Distributed under the repository GPL license.
using System.Linq;
using Dapplo.Windows.Common.Structs;
using Dapplo.Windows.Common.Extensions;
using Dapplo.Windows.User32;

namespace Greenshot.Base.Native;

internal static class HdrCapturePolicy
{
    internal static bool IntersectsHdrDisplay(NativeRect bounds) => DisplayInfo.AllDisplayInfos
        .Any(display => !display.Bounds.Intersect(bounds).IsEmpty && HdrDisplayInfo.IsHdrActiveForMonitor(display.MonitorHandle));
}
