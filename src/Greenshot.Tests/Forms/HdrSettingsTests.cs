// Cardona Pipeline Tools. Distributed under the repository GPL license.
using System;
using System.IO;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Greenshot.Base.Core;
using Greenshot.Forms.Wpf;
using Xunit;

namespace Greenshot.Tests.Forms;

[Collection(TestCollections.WpfThemeState)]
public class HdrSettingsTests
{
    public HdrSettingsTests() => TestEnvironment.EnsureInitialized();

    [Fact]
    public void DefaultsEnableCorrectionWithoutRetainingOriginals()
    {
        var config=new CoreConfigurationImpl();config.ResetToDefaults();
        Assert.True(config.HdrCaptureEnabled);
        Assert.True(config.HdrCompressHighlights);
        Assert.False(config.HdrKeepOriginal);
        Assert.Equal(100,config.HdrBrightnessPercent);
    }

    [Fact]
    public void CapturePreferencesExposeHdrControlsAndRenderOffscreen()
    {
        Exception error=null;
        var thread=new Thread(()=>
        {
            try
            {
                var window=new SettingsWindow();
                try
                {
                    window.SettingsTabControl.SelectedIndex=1;
                    var root=(FrameworkElement)window.Content;
                    var size=new Size(850,850);
                    root.Measure(size);root.Arrange(new Rect(size));root.UpdateLayout();
                    Dispatcher.CurrentDispatcher.Invoke(new Action(()=>{}),DispatcherPriority.ContextIdle);
                    Assert.NotNull(window.HdrCaptureInput.GetBindingExpression(CheckBox.IsCheckedProperty));
                    Assert.NotNull(window.HdrBrightnessInput.GetBindingExpression(TextBox.TextProperty));
                    Assert.True(window.HdrCaptureInput.ActualWidth>0);
                    string directory=Environment.GetEnvironmentVariable("GREENSHOT_HDR_QA_DIRECTORY");
                    if(!string.IsNullOrEmpty(directory))
                    {
                        Directory.CreateDirectory(directory);
                        var render=new RenderTargetBitmap(850,850,96,96,PixelFormats.Pbgra32);
                        var background=new DrawingVisual();
                        using(var drawing=background.RenderOpen())drawing.DrawRectangle(Brushes.White,null,new Rect(size));
                        render.Render(background);render.Render(root);
                        var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(render));
                        using var stream=File.Create(Path.Combine(directory,"hdr-capture-settings.png"));encoder.Save(stream);
                    }
                }
                finally {window.Close();}
            }
            catch(Exception ex){error=ex;}
            finally{Dispatcher.CurrentDispatcher.InvokeShutdown();}
        }){IsBackground=true};
        thread.SetApartmentState(ApartmentState.STA);thread.Start();
        Assert.True(thread.Join(TimeSpan.FromSeconds(30)),"HDR settings render exceeded timeout.");
        if(error!=null)throw new Exception("HDR settings render failed",error);
    }
}
