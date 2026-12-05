// Cardona Pipeline Tools. Distributed under the repository GPL license.
using System;
using System.Threading.Tasks;
using Greenshot.Base.Native;
using log4net;
using log4net.Appender;
using log4net.Config;
using log4net.Core;
using Xunit;
using Xunit.Abstractions;

namespace Greenshot.Tests.Core;

/// <summary>Explicit native smoke check. Not included in the deterministic HDR test filter.</summary>
public class HdrNativeCaptureTests
{
    private readonly ITestOutputHelper _output;
    public HdrNativeCaptureTests(ITestOutputHelper output)
    {
        TestEnvironment.EnsureInitialized();
        _output=output;
    }

    [Fact]
    public async Task CaptureMonitorReportsNativeDiagnostics()
    {
        var repository=LogManager.GetRepository(typeof(WindowsGraphicsCaptureInterop).Assembly);
        var memory=new MemoryAppender();memory.ActivateOptions();
        repository.Threshold=Level.Debug;
        BasicConfigurator.Configure(repository,memory);
        try
        {
            var monitor=HdrDisplayInfo.GetMonitorForWindow(IntPtr.Zero);
            var timer=System.Diagnostics.Stopwatch.StartNew();
            using var image=await WindowsGraphicsCaptureInterop.CaptureMonitorToBitmapAsync(monitor);
            _output.WriteLine($"Native capture duration={timer.ElapsedMilliseconds} ms; result={image?.Width}x{image?.Height}");
            foreach(var item in memory.GetEvents())
                _output.WriteLine(item.RenderedMessage + " " + item.GetExceptionString());
            Assert.NotNull(image);
        }
        finally
        {
            ((log4net.Repository.Hierarchy.Hierarchy)repository).Root.RemoveAppender(memory);
            memory.Close();
        }
    }
}
