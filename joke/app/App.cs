using System;
using System.Drawing;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

// The window of AI Joke: shows index.html and hands every request to engine\joke_ui.py.
class App: Form {
    WebView2 view=new WebView2();
    static string dir=AppDomain.CurrentDomain.BaseDirectory;
    static string home=Path.GetFullPath(Path.Combine(dir,@"..\"));
    static bool test;
    static string page=new Uri(Path.Combine(dir,"index.html")).AbsoluteUri;
    static string Data(){var d=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AI_Joke");Directory.CreateDirectory(d);return d;}
    static string Worker(string req) {
        if(req.Length>65536)throw new InvalidDataException();
        var si=new ProcessStartInfo(@"C:\ProgramData\miniconda3\python.exe","-I -B -X utf8 engine\\joke_ui.py");
        si.UseShellExecute=false;si.CreateNoWindow=true;si.WorkingDirectory=home;
        si.RedirectStandardInput=true;si.RedirectStandardOutput=true;si.RedirectStandardError=true;si.StandardOutputEncoding=Encoding.UTF8;
        using(var p=Process.Start(si)){
            byte[] data=Encoding.UTF8.GetBytes(req);
            p.StandardInput.BaseStream.Write(data,0,data.Length);p.StandardInput.Close();
            var answer=p.StandardOutput.ReadToEndAsync();
            var error=p.StandardError.ReadToEndAsync();
            if(!p.WaitForExit(600000)){p.Kill();throw new TimeoutException();}
            if(p.ExitCode!=0||answer.Result.Length==0)throw new InvalidOperationException(error.Result);
            return answer.Result;
        }
    }
    App(){
        Text="AI Joke   ·   一家四口的澳洲生活";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        MinimumSize=new Size(1030,730);Size=new Size(1430,934);StartPosition=FormStartPosition.CenterScreen;
        view.Dock=DockStyle.Fill;Controls.Add(view);
        if(test){ShowInTaskbar=false;Opacity=0;StartPosition=FormStartPosition.Manual;Location=new Point(-5000,-5000);}
        Shown+=async (o,a)=>{
          try {
            var options=new CoreWebView2EnvironmentOptions("--disable-background-networking --disable-component-update --disable-sync");
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Data(),test?"Test":"View"),options);
            await view.EnsureCoreWebView2Async(env);
            var web=view.CoreWebView2;
            web.Settings.AreDefaultContextMenusEnabled=false;web.Settings.AreDevToolsEnabled=false;
            web.Settings.AreHostObjectsAllowed=false;web.Settings.IsStatusBarEnabled=false;
            web.NewWindowRequested+=(s,e)=>e.Handled=true;
            web.NavigationStarting+=(s,e)=>e.Cancel=e.Uri!=page;
            web.PermissionRequested+=(s,e)=>e.State=CoreWebView2PermissionState.Deny;
            web.WebMessageReceived+=async(s,e)=>{
                if(e.Source!=page)return;
                var req=e.WebMessageAsJson;
                string reply;
                try{reply=await Task.Run(()=>Worker(req));}
                catch(Exception){reply="{\"error\":\"后台程序没有回答\"}";}
                if(!IsDisposed)web.PostWebMessageAsJson(reply);
            };
            web.Navigate(page);
            if(test){
                string all="[";
                for(int i=0;i<120;i++){await Task.Delay(200);if(await web.ExecuteScriptAsync("document.body.dataset.ready")=="\"yes\"")break;}
                foreach(string pg in new[]{"today","past","day","library","flow","roles","people","settings"}){
                    await web.ExecuteScriptAsync("go('"+pg+"'"+(pg=="day"?",D.days[D.days.length-1]&&D.days[D.days.length-1].day":"")+")");
                    for(int i=0;i<60;i++){await Task.Delay(150);if(await web.ExecuteScriptAsync("!!D&&!document.querySelector('#content > p.muted:only-child')")=="true")break;}await Task.Delay(700);
                    using(var f=File.Create(Path.Combine(dir,"shot-"+pg+".png")))await web.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                    all+=(all=="["?"":",")+await web.ExecuteScriptAsync("selfTest()");
                }
                File.WriteAllText(Path.Combine(dir,"ui-test.json"),all+"]");
                if(all.Contains("\"passed\":false")||!all.Contains("\"passed\":true"))Environment.ExitCode=1;
                Close();
            }
          }catch(Exception ex){
            if(test)File.WriteAllText(Path.Combine(dir,"ui-error.txt"),ex.ToString());
            else MessageBox.Show(ex.Message,"AI Joke");
            Environment.ExitCode=2;Close();
          }
        };
    }
    [System.Runtime.InteropServices.DllImport("user32.dll")]static extern bool SetProcessDPIAware();
    [STAThread]static void Main(string[] args){
        SetProcessDPIAware();test=args.Length==1 && args[0]=="--test";
        Application.EnableVisualStyles();
        Application.Run(new App());
    }
}
