/*
 * Greenshot - a free and open source screenshot tool
 * Copyright (C) 2007-2026 Thomas Braun, Jens Klingen, Robin Krom
 * 
 * For more information see: https://getgreenshot.org/
 * The Greenshot project is hosted on GitHub https://github.com/greenshot/greenshot
 * 
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 1 of the License, or
 * (at your option) any later version.
 * 
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 * 
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 */

using System;
using System.Drawing;
using System.Drawing.Imaging;

namespace Greenshot.Base.Native;

/// <summary>
/// CPU-based tone mapper for converting FP16 HDR textures to 8-bit SDR bitmaps.
/// </summary>
/// <remarks>
/// Normalizes scRGB linear values using the display's SDR white level, preserves standard
/// shadows below half SDR white at 1:1 luminance, reserves headroom for highlights, and applies
/// the standard IEC 61966-2-1 sRGB transfer function.
/// </remarks>
internal static class HdrCpuToneMapper
{
    /// <summary>
    /// Tone-maps an FP16 (R16G16B16A16_FLOAT) mapped texture to a 32bpp ARGB bitmap.
    /// </summary>
    /// <param name="mappedData">Pointer to the mapped staging texture data.</param>
    /// <param name="rowPitch">The row pitch (stride) of the mapped data in bytes.</param>
    /// <param name="width">Texture width in pixels.</param>
    /// <param name="height">Texture height in pixels.</param>
    /// <param name="sdrWhiteLevelInNits">The SDR white level in nits for this display.</param>
    /// <returns>A new Bitmap in Format32bppArgb with tone-mapped pixel data.</returns>
    public static unsafe Bitmap ToneMapFp16ToBitmap(
        IntPtr mappedData, int rowPitch,
        int width, int height, float sdrWhiteLevelInNits,
        bool compressHighlights = true, int brightnessPercent = 100, bool keepOriginal = false)
    {
        if (mappedData == IntPtr.Zero) throw new ArgumentNullException(nameof(mappedData));
        if (width <= 0 || height <= 0 || (long)width * height > 16777216)
            throw new ArgumentOutOfRangeException(nameof(width), "HDR capture supports up to 16 megapixels per surface.");
        if (rowPitch < checked(width * 8)) throw new ArgumentOutOfRangeException(nameof(rowPitch));
        if (float.IsNaN(sdrWhiteLevelInNits) || float.IsInfinity(sdrWhiteLevelInNits) || sdrWhiteLevelInNits <= 0)
            sdrWhiteLevelInNits = 80;
        brightnessPercent = Math.Max(25, Math.Min(400, brightnessPercent));
        float[] original = keepOriginal ? new float[checked(width * height * 4)] : null;
        // whiteScale = sdrWhiteLevelInNits / 80.0f (the scRGB value that represents SDR white)
        float whiteScale = sdrWhiteLevelInNits / 80.0f;
        float invScale = whiteScale > 0.0001f ? 1.0f / whiteScale : 1.0f;

        var bitmap = new Bitmap(width, height, PixelFormat.Format32bppArgb);
        var bmpData = bitmap.LockBits(
            new Rectangle(0, 0, width, height),
            ImageLockMode.WriteOnly,
            bitmap.PixelFormat);

        try
        {
            byte* srcRow = (byte*)mappedData;
            byte* dstRow = (byte*)bmpData.Scan0;

            for (int y = 0; y < height; y++)
            {
                ushort* src = (ushort*)srcRow;
                byte* dst = dstRow;

                for (int x = 0; x < width; x++)
                {
                    // Read RGBA as 4 half-floats (R16G16B16A16_FLOAT)
                    float r = HalfHelper.HalfToFloat(src[0]);
                    float g = HalfHelper.HalfToFloat(src[1]);
                    float b = HalfHelper.HalfToFloat(src[2]);
                    float a = HalfHelper.HalfToFloat(src[3]);

                    a = Finite(a, 0);
                    a = Math.Min(1, Math.Max(0, a));
                    r = Finite(r, 0); g = Finite(g, 0); b = Finite(b, 0);

                    // Un-premultiply alpha (WGC provides premultiplied scRGB)
                    if (a > 0.0001f)
                    {
                        r /= a;
                        g /= a;
                        b /= a;
                    }
                    else { r = g = b = 0; }

                    if (original != null)
                    {
                        int index = (y * width + x) * 4;
                        original[index] = r; original[index + 1] = g;
                        original[index + 2] = b; original[index + 3] = a;
                    }

                    // Normalize by SDR white level so standard SDR desktop UI sits at 1.0
                    float exposure = invScale * brightnessPercent / 100f;
                    r *= exposure; g *= exposure; b *= exposure;

                    // Clamp out-of-gamut negative values
                    r = Math.Max(r, 0f);
                    g = Math.Max(g, 0f);
                    b = Math.Max(b, 0f);

                    // Leave shadows and midtones unchanged, reserving output headroom above 0.5.
                    // Scale RGB together so highlight compression does not change channel ratios.
                    float peak = Math.Max(r, Math.Max(g, b));
                    if (compressHighlights && peak > 0.5f)
                    {
                        float mapped = 0.5f + 0.5f * (peak - 0.5f) / peak;
                        float scale = mapped / peak;
                        r *= scale; g *= scale; b *= scale;
                    }

                    // Encode from linear space to standard sRGB display gamma
                    r = LinearToSrgb(Math.Min(r, 1.0f));
                    g = LinearToSrgb(Math.Min(g, 1.0f));
                    b = LinearToSrgb(Math.Min(b, 1.0f));

                    // Clamp alpha to [0, 1]
                    a = Math.Min(Math.Max(a, 0f), 1f);

                    // Write as BGRA (Format32bppArgb stores pixels as BGRA in memory)
                    dst[0] = (byte)(b * 255f + 0.5f); // B
                    dst[1] = (byte)(g * 255f + 0.5f); // G
                    dst[2] = (byte)(r * 255f + 0.5f); // R
                    dst[3] = (byte)(a * 255f + 0.5f); // A

                    src += 4; // Next pixel (4 half-floats = 8 bytes)
                    dst += 4; // Next pixel (4 bytes)
                }

                srcRow += rowPitch;
                dstRow += bmpData.Stride;
            }
        }
        catch
        {
            bitmap.UnlockBits(bmpData);
            bitmap.Dispose();
            throw;
        }

        bitmap.UnlockBits(bmpData);
        if (original != null) HdrOriginalFrame.Attach(bitmap, new HdrOriginalFrame(width, height, original));
        return bitmap;
    }

    private static float Finite(float value, float fallback) => float.IsNaN(value) || float.IsInfinity(value) ? fallback : value;

    /// <summary>
    /// Converts a linear color channel value in [0, 1] to sRGB gamma space
    /// using the standard IEC 61966-2-1 transfer function.
    /// </summary>
    private static float LinearToSrgb(float c)
    {
        return c <= 0.0031308f
            ? c * 12.92f
            : 1.055f * (float)Math.Pow(c, 1.0 / 2.4) - 0.055f;
    }
}
