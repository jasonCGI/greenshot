// Cardona Pipeline Tools. Distributed under the repository GPL license.
using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Dapplo.Windows.Common.Structs;
using Greenshot.Base.Core;
using Greenshot.Base.Native;
using Xunit;
using Color = System.Drawing.Color;

namespace Greenshot.Tests.Core;

public class HdrWorkflowTests
{
    private readonly Xunit.Abstractions.ITestOutputHelper _output;
    public HdrWorkflowTests(Xunit.Abstractions.ITestOutputHelper output)
    {
        TestEnvironment.EnsureInitialized();
        _output = output;
    }

    [Fact]
    public void RecordDisplayCapabilityWithoutCapturingDesktop()
    {
        foreach (var display in Dapplo.Windows.User32.DisplayInfo.AllDisplayInfos)
            _output.WriteLine($"Bounds={display.Bounds}; HDR active={HdrDisplayInfo.IsHdrActiveForMonitor(display.MonitorHandle)}; SDR white={HdrDisplayInfo.GetSdrWhiteLevelInNits(display.MonitorHandle)} nits");
    }

    [Fact]
    public void MixedSurfaceCompositionPreservesSelectionAndHdrValues()
    {
        var composite=HdrOriginalFrame.Empty(2,1);
        var hdr=new HdrOriginalFrame(1,1,new float[]{4,2,1,1});
        using var sdr=new Bitmap(1,1); sdr.SetPixel(0,0,Color.White);
        composite.CopyFrom(HdrOriginalFrame.FromSdrBitmap(sdr),new Rectangle(0,0,1,1),Point.Empty);
        composite.CopyFrom(hdr,new Rectangle(0,0,1,1),new Point(1,0));
        using var stream=new MemoryStream(); composite.SaveJpegXr(stream); stream.Position=0;
        var frame=new WmpBitmapDecoder(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames[0];
        var converted=new FormatConvertedBitmap(frame,PixelFormats.Rgba128Float,null,0);
        var pixels=new float[8];converted.CopyPixels(pixels,32,0);
        Assert.InRange(pixels[0],.99f,1.01f);Assert.InRange(pixels[4],3.99f,4.01f);
    }

    [Fact]
    public void SyntheticEvidenceCanBeReproducedWithoutScreenCapture()
    {
        ushort[] levels={0,0x3400,0x3800,0x3c00,0x4000,0x4400,0x4800,0x4c00};
        var values=new ushort[512*4];
        for(int x=0;x<512;x++){int i=x*4;values[i]=values[i+1]=values[i+2]=levels[x/64];values[i+3]=0x3c00;}
        using var clipped=Map(values,compress:false);
        using var corrected=Map(values,keep:true);
        Assert.True(corrected.GetPixel(7*64,0).R>corrected.GetPixel(6*64,0).R);
        string directory=Environment.GetEnvironmentVariable("GREENSHOT_HDR_QA_DIRECTORY");
        if(string.IsNullOrEmpty(directory))return;
        Directory.CreateDirectory(directory);
        using var sheet=new Bitmap(512,160);
        using(var graphics=Graphics.FromImage(sheet))
        {
            graphics.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.NearestNeighbor;
            graphics.DrawImage(clipped,new Rectangle(0,0,512,80));
            graphics.DrawImage(corrected,new Rectangle(0,80,512,80));
        }
        sheet.Save(Path.Combine(directory,"hdr-synthetic-comparison.png"),System.Drawing.Imaging.ImageFormat.Png);
        using var stream=File.Create(Path.Combine(directory,"hdr-synthetic-original.jxr"));
        HdrOriginalFrame.ForImage(corrected).SaveJpegXr(stream);
    }

    private static Bitmap Map(ushort[] pixels, float white = 80, bool compress = true, int brightness = 100, bool keep = false)
    {
        var pointer = Marshal.AllocHGlobal(pixels.Length * 2);
        try
        {
            var shorts = new short[pixels.Length];
            Buffer.BlockCopy(pixels,0,shorts,0,pixels.Length*2);
            Marshal.Copy(shorts,0,pointer,shorts.Length);
            return HdrCpuToneMapper.ToneMapFp16ToBitmap(pointer,pixels.Length*2,pixels.Length/4,1,white,compress,brightness,keep);
        }
        finally {Marshal.FreeHGlobal(pointer);}
    }

    [Fact]
    public void HighlightsRemainDistinctInsteadOfClipping()
    {
        using var image = Map(new ushort[]{0x3c00,0x3c00,0x3c00,0x3c00, 0x4000,0x4000,0x4000,0x3c00, 0x4400,0x4400,0x4400,0x3c00, 0x4800,0x4800,0x4800,0x3c00});
        for(int x=1;x<4;x++) Assert.True(image.GetPixel(x,0).R>image.GetPixel(x-1,0).R);
        Assert.True(image.GetPixel(3,0).R<255);
    }

    [Fact]
    public void NormalizedSdrModeExplicitlyClipsHighlights()
    {
        using var image=Map(new ushort[]{0x3c00,0x3c00,0x3c00,0x3c00,0x4400,0x4400,0x4400,0x3c00},compress:false);
        Assert.Equal(255,image.GetPixel(0,0).R);
        Assert.Equal(255,image.GetPixel(1,0).R);
    }

    [Fact]
    public void DisplayWhiteIsNormalizedBeforeMapping()
    {
        using var at80=Map(new ushort[]{0x3c00,0x3800,0x3400,0x3c00},white:80);
        using var at160=Map(new ushort[]{0x4000,0x3c00,0x3800,0x3c00},white:160);
        Assert.Equal(at80.GetPixel(0,0),at160.GetPixel(0,0));
    }

    [Fact]
    public void MidtonesUseSrgbTransferAndBrightnessIsBounded()
    {
        using var image=Map(new ushort[]{0x3400,0x3400,0x3400,0x3c00});
        Assert.InRange(image.GetPixel(0,0).R,136,138);
        using var bright=Map(new ushort[]{0x3400,0x3400,0x3400,0x3c00},brightness:400);
        Assert.True(bright.GetPixel(0,0).R>image.GetPixel(0,0).R);
    }

    [Fact]
    public void NonFiniteAndTransparentPixelsAreDeterministic()
    {
        using var image=Map(new ushort[]{0x7c00,0x7e00,0xbc00,0x3c00,0x4400,0x4400,0x4400,0});
        Assert.Equal(Color.FromArgb(255,0,0,0),image.GetPixel(0,0));
        Assert.Equal(Color.FromArgb(0,0,0,0),image.GetPixel(1,0));
    }

    [Fact]
    public void RetentionIsOptInAndCropCannotLeakOutsideSelection()
    {
        var pixels=new ushort[]{0x3c00,0x3c00,0x3c00,0x3c00,0x4400,0x4400,0x4400,0x3c00};
        using var normal=Map(pixels);
        Assert.Null(HdrOriginalFrame.ForImage(normal));
        using var retained=Map(pixels,keep:true);
        using var cropped=ImageHelper.CloneArea(retained,new NativeRect(1,0,1,1),retained.PixelFormat);
        Assert.Equal(1,HdrOriginalFrame.ForImage(cropped).Width);
        Assert.Throws<ArgumentOutOfRangeException>(()=>HdrOriginalFrame.ForImage(retained).Crop(new Rectangle(1,0,2,1)));
    }

    [Fact]
    public void FloatJpegXrRoundTripRetainsHighlightsAndScRgbPixelFormat()
    {
        using var image=Map(new ushort[]{0x4400,0x4000,0x3c00,0x3c00},keep:true);
        using var stream=new MemoryStream();
        HdrOriginalFrame.ForImage(image).SaveJpegXr(stream);
        stream.Position=0;
        var decoder=new WmpBitmapDecoder(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad);
        var frame=decoder.Frames[0];
        var converted=new FormatConvertedBitmap(frame,PixelFormats.Rgba128Float,null,0);
        var values=new float[4]; converted.CopyPixels(values,16,0);
        Assert.InRange(values[0],3.99f,4.01f);
        Assert.InRange(values[1],1.99f,2.01f);
        Assert.InRange(values[2],.99f,1.01f);
        Assert.Equal(PixelFormats.Rgba128Float, frame.Format);
    }

    [Fact]
    public void PointerAndPitchAreValidatedBeforeReading()
    {
        Assert.Throws<ArgumentNullException>(()=>HdrCpuToneMapper.ToneMapFp16ToBitmap(IntPtr.Zero,8,1,1,80));
        Assert.Throws<ArgumentOutOfRangeException>(()=>HdrCpuToneMapper.ToneMapFp16ToBitmap(new IntPtr(1),1,1,1,80));
    }
}
