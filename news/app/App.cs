using System;
using System.Collections.Generic;
using System.Drawing;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

// Reads the pages of social media that Phil has signed in to himself, once per click. It never types, posts, likes or follows.
class Reader: Form {
    WebView2 view=new WebView2();
    CheckedListBox list=new CheckedListBox();
    Label info=new Label();
    Button all=new Button(),one=new Button(),open=new Button();
    TextBox where=new TextBox();
    List<Dictionary<string,object>> sites=new List<Dictionary<string,object>>();
    List<Dictionary<string,object>> events=new List<Dictionary<string,object>>();
    string folder,memo;bool busy,stop;
    public Action Done;
    static string Str(Dictionary<string,object> d,string k){object v;return d.TryGetValue(k,out v)&&v!=null?v.ToString():"";}
    public Reader(string root,string day,object[] s,object[] e){
        folder=Path.Combine(root,"10_AI_News","days",day,"social");
        memo=Path.Combine(Data(),"sites.txt");
        foreach(var x in s)sites.Add((Dictionary<string,object>)x);
        foreach(var x in e)events.Add((Dictionary<string,object>)x);
        Text="AI News   ·   社交媒体（用你自己的登录）";Size=new Size(1360,900);StartPosition=FormStartPosition.CenterScreen;Font=new Font("Microsoft YaHei UI",9.5f);
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        var side=new Panel{Dock=DockStyle.Left,Width=270,Padding=new Padding(14),BackColor=Color.FromArgb(245,247,250)};
        var intro=new Label{Dock=DockStyle.Top,Height=112,Text="第一次：双击平台名称，在右边自己登录。登录只保存在这台电脑的这个窗口里。\n\n以后：勾选平台，点一次「读取」。"};
        list.Dock=DockStyle.Top;list.Height=330;list.BorderStyle=BorderStyle.None;list.BackColor=side.BackColor;list.CheckOnClick=false;list.ItemHeight=24;
        var kept=File.Exists(memo)?File.ReadAllLines(memo):new string[0];
        foreach(var x in sites)list.Items.Add(Str(x,"name"),kept.Contains(Str(x,"site")));
        all.Text="读取勾选的平台";open.Text="打开选中的平台";one.Text="只读取右边这一页";
        foreach(var b in new[]{one,open,all}){b.Dock=DockStyle.Top;b.Height=38;b.FlatStyle=FlatStyle.System;}
        info.Dock=DockStyle.Fill;info.Padding=new Padding(0,12,0,0);
        side.Controls.Add(info);side.Controls.Add(one);side.Controls.Add(open);side.Controls.Add(all);side.Controls.Add(list);side.Controls.Add(intro);
        where.Dock=DockStyle.Top;where.ReadOnly=true;where.BorderStyle=BorderStyle.FixedSingle;
        view.Dock=DockStyle.Fill;Controls.Add(view);Controls.Add(where);Controls.Add(side);
        list.DoubleClick+=(o,a)=>Open();open.Click+=(o,a)=>Open();
        all.Click+=async(o,a)=>{if(busy){stop=true;return;}await All();};
        one.Click+=async(o,a)=>{if(!busy)await One();};
        FormClosing+=(o,a)=>{stop=true;Keep();if(Done!=null)Done();};
        Shown+=async(o,a)=>{
            try{
                var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Data(),"Social"),new CoreWebView2EnvironmentOptions("--disable-sync"));
                await view.EnsureCoreWebView2Async(env);
                view.CoreWebView2.Settings.AreHostObjectsAllowed=false;view.CoreWebView2.Settings.IsWebMessageEnabled=false;
                view.CoreWebView2.DownloadStarting+=(s1,e1)=>{e1.Cancel=true;};
                view.CoreWebView2.PermissionRequested+=(s1,e1)=>e1.State=CoreWebView2PermissionState.Deny;
                view.CoreWebView2.IsMuted=true;
                view.CoreWebView2.SourceChanged+=(s1,e1)=>where.Text=view.CoreWebView2.Source;
            }catch(Exception ex){info.Text="窗口没有打开："+ex.Message;}
        };
    }
    // Two public pages, off the screen, into a folder of a day that never was.
    public static Reader Test(string root){
        Func<string,string,string,Dictionary<string,object>> site=(a,b,c)=>new Dictionary<string,object>{{"site",a},{"name",b},{"hot",""},{"search",c}};
        var r=new Reader(root,"2000-01-01",new object[]{site("youtube","YouTube","https://www.youtube.com/results?search_query="),site("hn","Hacker News","https://hn.algolia.com/?q=")},new object[]{new Dictionary<string,object>{{"en","ceasefire"},{"zh","停火"}}});
        r.memo=Path.Combine(Data(),"sites-test.txt");r.ShowInTaskbar=false;r.StartPosition=FormStartPosition.Manual;r.Location=new Point(-5000,-5000);
        for(int i=0;i<r.list.Items.Count;i++)r.list.SetItemChecked(i,true);
        r.Shown+=async(o,a)=>{for(int i=0;i<60&&r.view.CoreWebView2==null;i++)await Task.Delay(250);await r.All();File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"reader-test.txt"),r.info.Text);r.Close();};
        return r;
    }
    public static string Data(){var d=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AI_News");Directory.CreateDirectory(d);return d;}
    void Keep(){try{File.WriteAllLines(memo,list.CheckedIndices.Cast<int>().Select(i=>Str(sites[i],"site")).ToArray());}catch(IOException){}}
    static string Home(Dictionary<string,object> s){var u=new Uri(Str(s,"search"));return u.Scheme+"://"+u.Host+"/";}
    void Open(){if(list.SelectedIndex<0||busy||view.CoreWebView2==null)return;view.CoreWebView2.Navigate(Home(sites[list.SelectedIndex]));}
    async Task<string> Words(){
        for(int i=0;i<3&&!stop;i++){await view.CoreWebView2.ExecuteScriptAsync("window.scrollBy(0,innerHeight*1.5)");await Task.Delay(1500);}
        var raw=await view.CoreWebView2.ExecuteScriptAsync("(document.body?document.body.innerText:'').slice(0,200000)");
        return new JavaScriptSerializer{MaxJsonLength=int.MaxValue}.Deserialize<string>(raw)??"";
    }
    void Save(string site,string what,int n,string text){
        Directory.CreateDirectory(folder);
        var data=new Dictionary<string,object>{{"site",site},{"what",what},{"url",view.CoreWebView2.Source},{"time",DateTimeOffset.Now.ToString("yyyy-MM-ddTHH:mm:sszzz")},{"text",text}};
        File.WriteAllText(Path.Combine(folder,site+"--"+n+".json"),new JavaScriptSerializer{MaxJsonLength=int.MaxValue}.Serialize(data),new UTF8Encoding(false));
    }
    async Task Go(string url){
        var ready=new TaskCompletionSource<bool>();
        EventHandler<CoreWebView2NavigationCompletedEventArgs> h=(s,e)=>ready.TrySetResult(true);
        view.CoreWebView2.NavigationCompleted+=h;
        try{view.CoreWebView2.Navigate(url);await Task.WhenAny(ready.Task,Task.Delay(25000));await Task.Delay(4000);}
        finally{view.CoreWebView2.NavigationCompleted-=h;}
    }
    async Task One(){
        if(view.CoreWebView2==null)return;
        var host=new Uri(view.CoreWebView2.Source=="about:blank"?"https://none/":view.CoreWebView2.Source).Host;
        var s=sites.FirstOrDefault(x=>{var h=new Uri(Str(x,"search")).Host;var b=string.Join(".",h.Split('.').Reverse().Take(2).Reverse());return host==b||host.EndsWith("."+b);});
        if(s==null){info.Text="这一页不属于列表中的平台。";return;}
        busy=true;stop=false;
        try{var t=await Words();Save(Str(s,"site"),"当前页面",90+DateTime.Now.Second%10,t);info.Text="已读取这一页："+t.Length+" 字。";}
        catch(Exception ex){info.Text=ex.Message;}finally{busy=false;}
    }
    async Task All(){
        if(view.CoreWebView2==null)return;
        if(list.CheckedIndices.Count==0){info.Text="先勾选要读取的平台。";return;}
        busy=true;stop=false;all.Text="停止";Keep();
        var report=new List<string>();
        try{
            foreach(int i in list.CheckedIndices.Cast<int>().ToArray()){
                var s=sites[i];string lang=Str(s,"zh")=="True"?"zh":"en";
                var todo=new List<KeyValuePair<string,string>>();
                if(Str(s,"hot")!="")todo.Add(new KeyValuePair<string,string>("热点",Str(s,"hot")));
                foreach(var e in events.Take(3))todo.Add(new KeyValuePair<string,string>(Str(e,lang),Str(s,"search")+Uri.EscapeDataString(Str(e,lang))));
                if(todo.Count==0)todo.Add(new KeyValuePair<string,string>("新闻",Str(s,"search")+Uri.EscapeDataString(lang=="zh"?"国际新闻":"world news")));
                int n=0,size=0;
                foreach(var t in todo){
                    if(stop)break;
                    info.Text="正在读取 "+Str(s,"name")+"："+t.Key+"\n\n"+string.Join("\n",report);
                    try{await Go(t.Value);var w=await Words();size+=w.Length;Save(Str(s,"site"),t.Key,n++,w);}
                    catch(Exception ex){report.Add(Str(s,"name")+"："+ex.Message);}
                }
                report.Add((size<800?"⚠ ":"✓ ")+Str(s,"name")+(size<800?"：几乎没有内容，可能要重新登录":"："+n+" 页"));
                if(stop)break;
            }
            info.Text=(stop?"已停止。":"读取完成，可以关闭窗口。")+"\n\n"+string.Join("\n",report);
        }finally{busy=false;all.Text="读取勾选的平台";}
    }
}

class App: Form {
    WebView2 view=new WebView2();
    static string dir=AppDomain.CurrentDomain.BaseDirectory;
    static string root=Path.GetFullPath(Path.Combine(dir,@"..\..\"));
    static bool test;
    static string page=new Uri(Path.Combine(dir,"index.html")).AbsoluteUri;
    Reader reader;
    static string Worker(string req) {
        if(req.Length>65536)throw new InvalidDataException();
        var si=new ProcessStartInfo(@"C:\ProgramData\miniconda3\python.exe","-I -B -X utf8 10_AI_News\\engine\\news_ui.py");
        si.UseShellExecute=false;si.CreateNoWindow=true;si.WorkingDirectory=root;
        si.RedirectStandardInput=true;si.RedirectStandardOutput=true;si.RedirectStandardError=true;si.StandardOutputEncoding=Encoding.UTF8;
        using(var p=Process.Start(si)){
            byte[] data=Encoding.UTF8.GetBytes(req);
            p.StandardInput.BaseStream.Write(data,0,data.Length);p.StandardInput.Close();
            var answer=p.StandardOutput.ReadToEndAsync();
            var error=p.StandardError.ReadToEndAsync();
            if(!p.WaitForExit(1850000)){p.Kill();throw new TimeoutException();}
            if(p.ExitCode!=0||answer.Result.Length==0)throw new InvalidOperationException();
            return answer.Result;
        }
    }
    string OpenReader(Dictionary<string,object> q){
        var day=q["day"].ToString();
        if(!Regex.IsMatch(day,@"^\d{4}-\d{2}-\d{2}$"))throw new InvalidDataException();
        if(reader==null||reader.IsDisposed){
            reader=new Reader(root,day,((System.Collections.ArrayList)q["sites"]).ToArray(),((System.Collections.ArrayList)q["events"]).ToArray());
            reader.Done=()=>{if(!IsDisposed&&view.CoreWebView2!=null)view.CoreWebView2.PostWebMessageAsJson("{\"req\":0,\"reload\":true}");};
            reader.Show();
        }else reader.Activate();
        return "{\"req\":"+Convert.ToInt32(q["req"])+"}";
    }
    App(){
        Text="AI News   ·   每日世界大事";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        MinimumSize=new Size(1030,730);Size=new Size(1430,934);StartPosition=FormStartPosition.CenterScreen;
        view.Dock=DockStyle.Fill;Controls.Add(view);
        if(test){ShowInTaskbar=false;Opacity=0;StartPosition=FormStartPosition.Manual;Location=new Point(-5000,-5000);}
        Shown+=async (o,a)=>{
          try {
            var options=new CoreWebView2EnvironmentOptions("--disable-background-networking --disable-component-update --disable-sync");
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Reader.Data(),"View"),options);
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
                try{
                    var q=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(req);
                    reply=(q["cmd"] as string)=="reader"?OpenReader(q):await Task.Run(()=>Worker(req));
                }
                catch(Exception){reply="{\"error\":\"后台程序没有回答\"}";}
                if(!IsDisposed)web.PostWebMessageAsJson(reply);
            };
            web.Navigate(page);
            if(test){
                for(int i=0;i<120;i++){
                    await Task.Delay(200);
                    if(await web.ExecuteScriptAsync("document.body.dataset.ready")== "\"yes\"")break;
                }
                foreach(string pg in new[]{"home","day","settings"}){
                    await web.ExecuteScriptAsync("go('"+pg+"')");
                    await Task.Delay(pg=="home"?1500:4000);
                    using(var f=File.Create(Path.Combine(dir,"shot-"+pg+".png")))await web.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                }
                await web.ExecuteScriptAsync("go('day')");await Task.Delay(4000);
                string result=await web.ExecuteScriptAsync("selfTest()");
                File.WriteAllText(Path.Combine(dir,"ui-test.json"),result);
                if(!result.Contains("\"passed\":true"))Environment.ExitCode=1;
                Close();
            }
          }catch(Exception ex){
            if(test)File.WriteAllText(Path.Combine(dir,"ui-error.txt"),ex.ToString());
            else MessageBox.Show(ex.Message,"AI News");
            Environment.ExitCode=2;Close();
          }
        };
    }
    [System.Runtime.InteropServices.DllImport("user32.dll")]static extern bool SetProcessDPIAware();
    [STAThread]static void Main(string[] args){
        SetProcessDPIAware();test=args.Length==1 && args[0]=="--test";
        Application.EnableVisualStyles();
        if(args.Length==1&&args[0]=="--test-reader"){Application.Run(Reader.Test(root));return;}
        Application.Run(new App());
    }
}
