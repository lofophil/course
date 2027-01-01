using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

// Reads news pages of social media with the sign-ins that Phil already has in OmniDeck. The pages open in OmniDeck's own browser
// folder, side by side with OmniDeck, so no password, cookie or key is read or copied. It only opens the pages it is told, scrolls
// and takes their words: it never types, posts, likes, follows, downloads or signs in, and changes nothing in OmniDeck.
//   OmniDeckReader.exe job.json     {folder, language, out, report, sites:[{site,name,profile,pages:[{file,what,url}]}]}
class OmniDeckReader: Form {
    static JavaScriptSerializer json=new JavaScriptSerializer{MaxJsonLength=int.MaxValue};
    static string Str(Dictionary<string,object> d,string k){object v;return d.TryGetValue(k,out v)&&v!=null?v.ToString():"";}
    static IEnumerable<Dictionary<string,object>> Rows(Dictionary<string,object> d,string k){return ((System.Collections.IEnumerable)d[k]).Cast<Dictionary<string,object>>();}
    Dictionary<string,object> job;
    List<object> report=new List<object>();
    string problem="";
    static readonly System.Text.RegularExpressions.Regex Shut=new System.Text.RegularExpressions.Regex(@"rate limit exceeded|unusual (?:login )?activity|confirm (?:you.re|you are) (?:a )?human|something went wrong\. try reloading|出错了。请尝试重新加载|account/access|captcha",System.Text.RegularExpressions.RegexOptions.IgnoreCase);
    public OmniDeckReader(Dictionary<string,object> j){
        job=j;Text="AI News";ShowInTaskbar=false;FormBorderStyle=FormBorderStyle.None;StartPosition=FormStartPosition.Manual;Location=new Point(-6000,-6000);Size=new Size(1280,1000);
        Shown+=async(o,a)=>{
            try{
                var env=await CoreWebView2Environment.CreateAsync(null,Str(job,"folder"),new CoreWebView2EnvironmentOptions(null,Str(job,"language")){IsCustomCrashReportingEnabled=true});  // exactly what OmniDeck asks for, or the two could not share it
                var seats=new SemaphoreSlim(3);
                await Task.WhenAll(Rows(job,"sites").Select(s=>One(env,s,seats)).ToArray());
            }catch(Exception e){problem=e.GetType().Name+": "+e.Message;}
            File.WriteAllText(Str(job,"report"),json.Serialize(new Dictionary<string,object>{{"problem",problem},{"sites",report}}),new UTF8Encoding(false));
            Close();
        };
    }
    protected override bool ShowWithoutActivation{get{return true;}}
    static async Task<string> Words(CoreWebView2 core){return json.Deserialize<string>(await core.ExecuteScriptAsync("(document.body?document.body.innerText:'').slice(0,200000)"))??"";}
    async Task One(CoreWebView2Environment env,Dictionary<string,object> s,SemaphoreSlim seats){
        await seats.WaitAsync();
        var view=new WebView2{Size=ClientSize};int pages=0,words=0,shut=0;string why="";
        try{
            Controls.Add(view);
            var o=env.CreateCoreWebView2ControllerOptions();o.ProfileName=Str(s,"profile");
            await view.EnsureCoreWebView2Async(env,o);
            var core=view.CoreWebView2;
            core.IsMuted=true;core.Settings.AreHostObjectsAllowed=false;core.Settings.IsWebMessageEnabled=false;core.Settings.AreDefaultScriptDialogsEnabled=false;
            core.Settings.IsPasswordAutosaveEnabled=false;core.Settings.IsGeneralAutofillEnabled=false;  // both as OmniDeck has them
            core.DownloadStarting+=(a,e)=>e.Cancel=true;
            core.NewWindowRequested+=(a,e)=>e.Handled=true;
            core.PermissionRequested+=(a,e)=>{e.State=CoreWebView2PermissionState.Deny;e.SavesInProfile=false;};
            foreach(var p in Rows(s,"pages")){
                var ready=new TaskCompletionSource<bool>();
                EventHandler<CoreWebView2NavigationCompletedEventArgs> h=(a,e)=>ready.TrySetResult(true);
                core.NavigationCompleted+=h;
                try{core.Navigate(Str(p,"url"));await Task.WhenAny(ready.Task,Task.Delay(20000));await Task.Delay(4000);}finally{core.NavigationCompleted-=h;}
                int turns;if(!int.TryParse(Str(p,"scrolls"),out turns))turns=0;
                string text="";var all=new List<string>();
                for(int i=0;i<(turns>0?turns:3);i++){
                    if(turns>0){  // a long list keeps only the posts near the screen: its words are taken on the way down
                        var part=await Words(core);
                        if(all.Count>0&&all[all.Count-1]==part||Shut.IsMatch(part))break;  // the end of the list
                        all.Add(part);
                    }
                    await core.ExecuteScriptAsync("window.scrollBy(0,innerHeight*1.5)");await Task.Delay(1400);
                }
                text=await Words(core);if(turns>0){all.Add(text);text=string.Join("\n=== AI NEWS ===\n",all.ToArray());}
                var data=new Dictionary<string,object>{{"site",Str(s,"site")},{"what",Str(p,"what")},{"url",core.Source},{"time",DateTimeOffset.Now.ToString("yyyy-MM-ddTHH:mm:sszzz")},{"from","OmniDeck"},{"text",text}};
                File.WriteAllText(Path.Combine(Str(job,"out"),Str(p,"file")),json.Serialize(data),new UTF8Encoding(false));
                pages++;words+=text.Length;
                shut=Shut.IsMatch(text)||Shut.IsMatch(core.Source)?shut+1:0;
                if(shut>=3){why="平台限制访问，今天不再读";break;}  // the platform wants a rest: nothing is forced
            }
        }catch(Exception e){why=e.GetType().Name+": "+e.Message;}
        finally{Controls.Remove(view);view.Dispose();seats.Release();}
        report.Add(new Dictionary<string,object>{{"site",Str(s,"site")},{"name",Str(s,"name")},{"pages",pages},{"words",words},{"why",why}});
    }
    [System.Runtime.InteropServices.DllImport("user32.dll")]static extern bool SetProcessDpiAwarenessContext(IntPtr value);
    [STAThread]static int Main(string[] args){
        if(args.Length!=1)return 2;
        SetProcessDpiAwarenessContext(new IntPtr(-4));  // per monitor, as OmniDeck
        Application.Run(new OmniDeckReader(json.Deserialize<Dictionary<string,object>>(File.ReadAllText(args[0],Encoding.UTF8))));
        return 0;
    }
}
