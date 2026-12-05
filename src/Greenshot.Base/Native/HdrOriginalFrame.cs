// Cardona Pipeline Tools. Distributed under the repository GPL license.
using System;
using System.Drawing;
using System.IO;
using System.Runtime.CompilerServices;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Greenshot.Base.Native;

/// <summary>Unedited, straight-alpha linear scRGB pixels. One unit is 80 nits.</summary>
public sealed class HdrOriginalFrame
{
    private static readonly ConditionalWeakTable<Image, HdrOriginalFrame> Originals = new();
    private readonly float[] _pixels;
    public int Width { get; }
    public int Height { get; }

    internal HdrOriginalFrame(int width, int height, float[] pixels)
    {
        if (width <= 0 || height <= 0 || (long)width * height > 16777216 || pixels == null || pixels.Length != checked(width * height * 4))
            throw new ArgumentException("Invalid HDR original dimensions or pixel count.");
        Width = width; Height = height; _pixels = pixels;
    }

    internal static void Attach(Image image, HdrOriginalFrame frame)
    {
        Originals.Remove(image);
        Originals.Add(image, frame);
    }

    public static HdrOriginalFrame ForImage(Image image) => image != null && Originals.TryGetValue(image, out var frame) ? frame : null;

    internal HdrOriginalFrame Crop(Rectangle area)
    {
        if (!new Rectangle(0, 0, Width, Height).Contains(area) || area.Width <= 0 || area.Height <= 0)
            throw new ArgumentOutOfRangeException(nameof(area));
        var pixels = new float[checked(area.Width * area.Height * 4)];
        for (int y = 0; y < area.Height; y++)
            Array.Copy(_pixels, ((area.Y + y) * Width + area.X) * 4, pixels, y * area.Width * 4, area.Width * 4);
        return new HdrOriginalFrame(area.Width, area.Height, pixels);
    }

    internal static HdrOriginalFrame Empty(int width, int height)
    {
        if (width <= 0 || height <= 0 || (long)width * height > 16777216)
            throw new ArgumentOutOfRangeException(nameof(width), "HDR originals support up to 16 megapixels.");
        return new HdrOriginalFrame(width, height, new float[checked(width * height * 4)]);
    }

    internal void CopyFrom(HdrOriginalFrame source, Rectangle area, Point target)
    {
        if (!new Rectangle(0,0,source.Width,source.Height).Contains(area) ||
            !new Rectangle(0,0,Width,Height).Contains(new Rectangle(target,area.Size)))
            throw new ArgumentOutOfRangeException(nameof(area));
        for (int y = 0; y < area.Height; y++)
            Array.Copy(source._pixels, ((area.Y + y) * source.Width + area.X) * 4,
                _pixels, ((target.Y + y) * Width + target.X) * 4, area.Width * 4);
    }

    internal static HdrOriginalFrame FromSdrBitmap(Bitmap image)
    {
        var frame = Empty(image.Width, image.Height);
        using var bitmap = new Bitmap(image.Width, image.Height, System.Drawing.Imaging.PixelFormat.Format32bppArgb);
        using (var graphics = Graphics.FromImage(bitmap)) graphics.DrawImageUnscaled(image,0,0);
        var data = bitmap.LockBits(new Rectangle(0,0,bitmap.Width,bitmap.Height),System.Drawing.Imaging.ImageLockMode.ReadOnly,bitmap.PixelFormat);
        try
        {
            unsafe
            {
                for (int y=0;y<bitmap.Height;y++) for(int x=0;x<bitmap.Width;x++)
                {
                    byte* pixel = (byte*)data.Scan0 + y*data.Stride+x*4;
                    int i=(y*bitmap.Width+x)*4;
                    frame._pixels[i]=Decode(pixel[2]/255f); frame._pixels[i+1]=Decode(pixel[1]/255f);
                    frame._pixels[i+2]=Decode(pixel[0]/255f); frame._pixels[i+3]=pixel[3]/255f;
                }
            }
        }
        finally {bitmap.UnlockBits(data);}
        return frame;
    }

    private static float Decode(float c) => c <= .04045f ? c/12.92f : (float)Math.Pow((c+.055f)/1.055f,2.4);

    /// <summary>Writes an unedited float scRGB JPEG XR, not the SDR editor rendering.</summary>
    public void SaveJpegXr(Stream destination)
    {
        if (destination == null || !destination.CanWrite) throw new ArgumentException("Writable destination required.");
        var source = BitmapSource.Create(Width, Height, 96, 96, PixelFormats.Rgba128Float, null, _pixels, checked(Width*16));
        source.Freeze();
        var encoder = new WmpBitmapEncoder { Lossless = true };
        // WPF does not supply a standard scRGB ICC ColorContext. WIC defines float
        // RGB pixel formats as scRGB when no color profile is present. Do not tag
        // linear values with the nonlinear sRGB profile.
        encoder.Frames.Add(BitmapFrame.Create(source));
        encoder.Save(destination);
    }
}
