// SPDX-License-Identifier: MPL-2.0
using System;
using System.Diagnostics;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

partial class Launcher:Window {
    const string Ink="#193E36",Pine="#16493F",Mint="#DEF0E4",Grey="#60776F",Paper="#FAF8F0",Orange="#D84A29";
    static readonly string[] Titles={"游戏主页","画面与声音","手柄设置","按键映射","存档管理","语言与翻译"};
    readonly Pads pads=new Pads();
    readonly DispatcherTimer timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(40)};
    readonly Button[] nav=new Button[Titles.Length];
    readonly StackPanel page=new StackPanel();
    readonly ScrollViewer scroll=new ScrollViewer{VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled};
    readonly TextBlock status=T("",13,Grey),device=T("",13,Mint),live=T("",16,Pine,true),axes=T("",14,Grey),heading=T("",24,Ink,true);

    Button play,save;
    TextBlock brand;
    readonly TextBlock[] navLabels=new TextBlock[Titles.Length];
    ComboBox languageSelector;
    Preferences opt;
    int current,tick;
    bool playing;
    string[] syncing={"开启   ·   FIFO","低延迟   ·   Mailbox","关闭   ·   Immediate"};
    static Brush ColorOf(string s){return (Brush)new BrushConverter().ConvertFromString(s);}
    static TextBlock T(string s,double size=14,string color=Ink,bool bold=false){
        return new TextBlock{Text=Strings.Text(s),Foreground=ColorOf(color),FontSize=size,FontWeight=bold?FontWeights.Bold:FontWeights.Normal,VerticalAlignment=VerticalAlignment.Center,TextTrimming=TextTrimming.CharacterEllipsis};
    }
    static Button B(string s,Action act,string bg=Mint,string fg=Pine){
        var b=new Button{Content=Strings.Text(s),Background=ColorOf(bg),Foreground=ColorOf(fg),HorizontalContentAlignment=HorizontalAlignment.Center,FontSize=14,MinHeight=36};
        b.Click+=delegate{try{act();}catch(Exception ex){MessageBox.Show(Strings.Text(ex.Message),Strings.Text("耀西的毛线世界"),MessageBoxButton.OK,MessageBoxImage.Warning);}};
        return b;
    }
    static Border Card(UIElement child,int pad=16,string color="#FFFFFF",int radius=14){
        return new Border{Background=ColorOf(color),Child=child,Padding=new Thickness(pad),CornerRadius=new CornerRadius(radius),Margin=new Thickness(0,0,0,12)};
    }
    static TItem Put<TItem>(Panel panel,TItem item, Dock dock=Dock.Top) where TItem:UIElement{
        DockPanel.SetDock(item,dock);panel.Children.Add(item);return item;
    }
    static StackPanel Line(params FrameworkElement[] items){
        var line=new StackPanel{Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center};
        foreach(var item in items){item.Margin=new Thickness(0,0,10,0);line.Children.Add(item);}return line;
    }
    static ComboBox Choices(string[] labels,int idx,Action<int> update,int width=240){
        var c=new ComboBox{ItemsSource=labels.Select(Strings.Text).ToArray(),SelectedIndex=idx,Width=width,VerticalAlignment=VerticalAlignment.Center,MaxDropDownHeight=260};
        c.SelectionChanged+=delegate{if(c.SelectedIndex>=0)update(c.SelectedIndex);};return c;
    }
    static DockPanel Row(string label,FrameworkElement value,double height=47){
        var r=new DockPanel{MinHeight=height};Put(r,value,Dock.Right);Put(r,T(label,15));return r;
    }
    static DockPanel Slide(string name,int initial,int limit,Action<int> set){
        var val=T(initial+"%",14,Pine,true);val.Width=45;val.TextAlignment=TextAlignment.Right;
        var slider=new Slider{Width=205,Maximum=limit,Value=initial,IsSnapToTickEnabled=true,TickFrequency=1,VerticalAlignment=VerticalAlignment.Center};
        slider.ValueChanged+=delegate{set((int)slider.Value);val.Text=(int)slider.Value+"%";};
        return Row(name,Line(slider,val));
    }
    static CheckBox Option(string name,bool initial,Action<bool> set){
        var b=new CheckBox{Content=Strings.Text(name),IsChecked=initial,Foreground=ColorOf(Ink),VerticalContentAlignment=VerticalAlignment.Center,MinHeight=35,Padding=new Thickness(5,0,7,0)};
        b.Click+=delegate{set(b.IsChecked==true);};return b;
    }
    void Tell(string text){status.Text=Strings.Text(text);status.ToolTip=status.Text;}
    void Store(){Player.Store(opt);Tell("设置已保存，下次启动游戏时生效。");}
    void Open(int i){
        current=i;heading.Text=Strings.Text(Titles[i]);page.Children.Clear();scroll.ScrollToTop();
        for(int j=0;j<Titles.Length;j++){
            nav[j].Background=ColorOf(i==j?Mint:Pine);nav[j].Foreground=ColorOf(i==j?Pine:"#F6FCF7");
            navLabels[j].Foreground=nav[j].Foreground;
        }
        switch(i){case 0:Home();break;case 1:Graphics();break;case 2:Devices();break;case 3:Mapping();break;case 4:Saves();break;case 5:Languages();break;}
    }
    static Stream Resource(string name){return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);}
    Launcher(bool test,int language){

        Title=Strings.Text("耀西的毛线世界    ·    游戏启动器");
        FontFamily=new FontFamily(language==Strings.Chinese?"Microsoft YaHei UI":language==Strings.Japanese?"Yu Gothic UI":"Segoe UI");FontSize=14;Foreground=ColorOf(Ink);Background=ColorOf(Paper);
        Width=1020;Height=732;MinWidth=828;MinHeight=555;
        Width=Math.Min(Width,SystemParameters.WorkArea.Width);Height=Math.Min(Height,SystemParameters.WorkArea.Height);
        WindowStartupLocation=WindowStartupLocation.CenterScreen;UseLayoutRounding=true;
        using(var stream=Resource("Style.xaml"))Resources=(ResourceDictionary)XamlReader.Load(stream);
        try{opt=Player.Read();Tell("启动时自动保存设置");}
        catch(Exception){File.Copy(Player.Config,Player.Config+"."+DateTime.Now.Ticks+".bak");opt=new Preferences();Tell("已备份无法读取的设置，当前使用默认值。");}
        opt.Language=language;
        RefreshLanguages();
        if(File.Exists(Path.Combine(Player.Bin,"SDL3.dll")))pads.Init();
        var root=new DockPanel{Background=ColorOf(Paper)};Content=root;
        var side=Put(root,new DockPanel{Width=207,Background=ColorOf(Pine)},Dock.Left);
        var title=Put(side,new StackPanel{Margin=new Thickness(22,31,10,30)});
        brand=Put(title,T("耀西的毛线世界",opt.Language==Strings.Japanese?14:21,"White",true));Put(title,T("JP v32   /   Vulkan",11,"#ACD9C6",true)).Margin=new Thickness(1,7,0,0);
        var foot=Put(side,new StackPanel{Margin=new Thickness(18,0,14,26)},Dock.Bottom);
        Put(foot,T("●   WINDOWS   /   x64",12,"#9DDCBC",true));Put(foot,device).Margin=new Thickness(0,9,0,0);
        var menu=Put(side,new StackPanel{Margin=new Thickness(13,0,13,0)});
        string[] icons={"\uE80F","\uE7F4","\uE7FC","\uE765","\uE74E","\uE8C1"};
        for(int i=0;i<Titles.Length;i++){
            int n=i;var b=Put(menu,B("",()=>Open(n)));nav[i]=b;
            var icon=new TextBlock{Text=icons[i],FontFamily=new FontFamily("Segoe MDL2 Assets"),FontSize=19,VerticalAlignment=VerticalAlignment.Center,Width=25};
            navLabels[i]=T(Titles[i],15,"White");b.Content=Line(icon,navLabels[i]);b.HorizontalContentAlignment=HorizontalAlignment.Left;
            b.Margin=new Thickness(0,4,0,4);b.Height=50;
        }
        var main=Put(root,new DockPanel{Margin=new Thickness(27,19,23,18)});
        var top=Put(main,new DockPanel{Height=42,Margin=new Thickness(0,0,6,13)});
        Put(top,T("JP v32     /     Vulkan",13,Grey,true),Dock.Right);Put(top,heading);
        var bottom=Put(main,new DockPanel{Margin=new Thickness(0,13,6,0),Height=49},Dock.Bottom);
        play=Put(bottom,B("▶    开始游戏",()=>RunGame(),Orange,"White"),Dock.Right);play.Width=168;play.FontSize=17;
        save=Put(bottom,B("保存设置",Store),Dock.Right);save.Margin=new Thickness(0,0,12,0);save.Width=112;
        Put(bottom,status).Margin=new Thickness(0,0,10,0);
        Put(main,scroll);scroll.Content=page;page.Margin=new Thickness(0,0,6,0);
        Open(0);Poll(true);
        timer.Tick+=delegate{Poll(++tick%25==0);};
        Closing+=(s,e)=>{if(playing){e.Cancel=true;WindowState=WindowState.Minimized;}else{timer.Stop();pads.Close();}};
        if(!test)timer.Start();
    }
    void ChangeLanguage(int index){
        opt.Language=index;
        Strings.Load(opt.Language);
        Title=Strings.Text("耀西的毛线世界    ·    游戏启动器");
        FontFamily=new FontFamily(opt.Language==Strings.Chinese?"Microsoft YaHei UI":opt.Language==Strings.Japanese?"Yu Gothic UI":"Segoe UI");
        brand.Text=Strings.Text("耀西的毛线世界");
        brand.FontSize=opt.Language==Strings.Japanese?14:21;
        for(int i=0;i<navLabels.Length;i++)navLabels[i].Text=Strings.Text(Titles[i]);
        play.Content=Strings.Text("▶    开始游戏");
        save.Content=Strings.Text("保存设置");
        Open(current);
        Poll(true);
        Player.Store(opt);
        Tell("语言已保存。");
    }
    void Home(){
        var s=new StackPanel();
        bool installed=Player.Installed(),ready=Player.Ready();
        play.IsEnabled=ready;
        Put(s,T(ready?"已安装":installed?"已导入，需重新编译。":"请导入日版 v32 游戏目录或 ZIP。",17,Pine,true));
        if(!installed){
            Put(s,Line(B("导入目录",()=>Transfer("folder"),Pine,"White"),B("导入游戏 ZIP",()=>Transfer("import-game")))).Margin=new Thickness(0,15,0,10);
            Put(s,T("选择包含 code 和 content 的目录，导入后自动编译。",13,Grey));
        }
        var actions=Line();
        if(installed)actions.Children.Add(B("重新编译",()=>Transfer("build")));
        actions.Children.Add(B("导出诊断",()=>Transfer("export-log")));
        actions.Children.Add(B("查看诊断",()=>Transfer("import-log")));
        foreach(FrameworkElement item in actions.Children)item.Margin=new Thickness(0,0,10,0);
        Put(s,actions).Margin=new Thickness(0,15,0,10);
        LanguageRows(s);
        Put(s,Row("渲染倍数",ScaleBox()));
        Put(s,T("确认  "+opt.Keys[0].Replace("/"," / ")+"      返回  "+opt.Keys[1]+"      开始  "+opt.Keys[8].Replace("Return","Enter")+"      跳过动画  "+opt.Keys[9],13,Grey)).Margin=new Thickness(0,8,0,3);
        var card=Put(page,Card(s,13));card.Margin=new Thickness(0);card.MaxWidth=642;
    }
    ComboBox ScaleBox(){return Choices(new[]{"1×     1280 × 720","1.5×  1920 × 1080","2×     2560 × 1440","3×     3840 × 2160","4×     5120 × 2880"},opt.Scale,i=>opt.Scale=i);}
    void Graphics(){
        var g=new StackPanel();Put(g,T("显示",17,Pine,true));Put(g,Row("渲染倍数",ScaleBox()));
        Put(g,Row("垂直同步",Choices(syncing,opt.Sync,i=>opt.Sync=i)));
        Put(g,Row("画面缩放",Choices(new[]{"平滑","锐利","整数倍"},opt.Filter,i=>opt.Filter=i)));
        Put(g,Line(Option("全屏启动",opt.Fullscreen,v=>opt.Fullscreen=v),Option("FXAA 抗锯齿",opt.Fxaa,v=>opt.Fxaa=v),Option("各向异性过滤",opt.Aniso,v=>opt.Aniso=v)));
        Put(page,Card(g,11));
        var fast=new StackPanel();Put(fast,T("性能",17,Pine,true));
        Put(fast,Line(Option("异步呈现",opt.Async,v=>opt.Async=v),Option("管线预热",opt.Prewarm,v=>opt.Prewarm=v),Option("缓冲缓存",opt.Cache,v=>opt.Cache=v)));
        Put(fast,Row("新特效编译",Choices(new[]{"优先流畅   ·   后台编译","完整绘制   ·   等待编译"},opt.Smooth?0:1,i=>{opt.Smooth=i==0;})));
        Put(fast,T("优先流畅时，新特效可能稍晚出现或短暂缺失。完整绘制会等待编译完成。",13,Grey));
        Put(page,Card(fast,11));Put(page,Card(Slide("游戏音量",opt.Volume,100,v=>opt.Volume=v),7));
        Put(page,Line(B("恢复推荐画面设置",()=>{opt.Scale=opt.Sync=opt.Filter=0;opt.Async=opt.Prewarm=opt.Cache=opt.Smooth=true;opt.Fullscreen=opt.Aniso=opt.Fxaa=false;Open(1);})));
    }
    void Poll(bool scan){
        if(scan){
            bool changed=pads.Scan();
            string d=opt.Device=="keyboard"?"仅键盘":pads.List.Count==0?"等待连接手柄":pads.List.Count+" 个手柄已连接";
            device.Text=Strings.Text(d);device.ToolTip=String.Join("\n",pads.List.Select(p=>p.Name));
            if(changed&&current==2)Open(2);
        }
        if(current!=2)return;
        string coords;
        var active=pads.Active(opt.Device,out coords);
        live.Text=pads.Error!=""?pads.Error:coords==""?"等待连接或选择手柄":active.Count==0?"请按手柄按键或推动摇杆":String.Join("    ",active.Select(i=>Player.PadNames[i]+" → "+String.Join(" / ",Enumerable.Range(0,25).Where(j=>opt.Pads[j]==Player.PadId[i]).Select(j=>Player.Labels[j]))));
        live.Text=Strings.Text(live.Text);axes.Text=Strings.Text(coords);
    }
    static void Detach(FrameworkElement child){if(child.Parent!=null)((Panel)child.Parent).Children.Remove(child);}
    void Devices(){
        var devices=new List<string>{"自动识别   ·   所有手柄控制同一玩家","只用键盘"};
        var paths=new List<string>{"","keyboard"};
        foreach(var pad in pads.List){
            if(pad.Path=="")continue;
            devices.Add(pad.Name+(pad.Pad==IntPtr.Zero?"（无法打开）":""));paths.Add(pad.Path);
        }
        if(!paths.Contains(opt.Device)){devices.Add("指定手柄已断开");paths.Add(opt.Device);}
        var s=new StackPanel();Put(s,T("输入设备",17,Pine,true));
        Put(s,Row("手柄",Choices(devices.ToArray(),paths.IndexOf(opt.Device),i=>{opt.Device=paths[i];Poll(false);},365),57));
        Put(s,T(pads.List.Count==0?"未检测到手柄，连接后会自动刷新。":String.Join("  ·  ",pads.List.Select(p=>p.Name)),13,Grey));
        Put(s,Slide("摇杆死区",opt.Deadzone,60,v=>opt.Deadzone=v));
        Put(s,Line(Option("低延迟输入",opt.LowLatency,v=>opt.LowLatency=v),T("同时对手柄和键盘生效",13,Grey)));
        Put(page,Card(s));
        var m=new StackPanel();Put(m,T("手柄布局",17,Pine,true));
        var preset=Line(B("Switch Pro",()=>{opt.Pads=Player.Nintendo();Open(2);Tell("已应用 Switch Pro 布局，右侧 A 键确认。");}),
            B("Xbox / PlayStation",()=>{opt.Pads=Player.PadId.ToArray();Open(2);Tell("已应用 Xbox / PlayStation 布局，下方 A / × 确认。");}),
            B("自定义按键",()=>Open(3)));
        preset.Margin=new Thickness(0,12,0,12);Put(m,preset);
        Put(m,T("当前确认键    "+PadLabel(0)+"         返回键    "+PadLabel(1),14,Grey));Put(page,Card(m));
        var l=new StackPanel();Put(l,T("实时输入测试",17,Pine,true));
        Detach(live);Detach(axes);Put(l,live).Margin=new Thickness(0,13,0,8);Put(l,axes);Put(page,Card(l,18,Mint));Poll(false);
    }
    string PadLabel(int i){int j=Array.IndexOf(Player.PadId,opt.Pads[i]);return j<0?"未绑定":Player.PadNames[j];}
    void Mapping(){
        Put(page,Line(B("恢复键盘默认",()=>{opt.Keys=Player.DefaultKeys.ToArray();Open(3);}),B("恢复 Switch Pro",()=>{opt.Pads=Player.Nintendo();Open(3);}),T("手柄面键按 Switch / Xbox / PS 排列",13,Grey)));
        var keyboard=new[]{"","K/Space","Space","Return","Tab","LeftShift","RightShift","LeftControl","RightControl","LeftOption","RightOption","Up","Down","Left","Right","Backspace","Comma","Period","Slash","Minus","Equal"}.Concat("ABCDEFGHIJKLMOPQSTUVWXYZ0123457".Select(c=>c.ToString())).ToArray();
        var kl=keyboard.Select(k=>k==""?"未绑定":k.Replace("K/Space","K 或空格").Replace("Return","Enter").Replace("Space","空格").Replace("LeftOption","左 Alt").Replace("RightOption","右 Alt")).ToArray();
        var pl=new[]{"未绑定"}.Concat(Player.PadNames).ToArray();
        var grid=new StackPanel();grid.Margin=new Thickness(0,13,0,0);
        for(int i=-1;i<Player.Id.Length;i++){
            int n=i;var row=new Grid{Height=45};
            foreach(int col in new[]{30,31,39})row.ColumnDefinitions.Add(new ColumnDefinition{Width=new GridLength(col,GridUnitType.Star)});
            Put(row,T(i<0?"游戏按键":Player.Labels[i],14,Pine,true));
            if(i<0){Grid.SetColumn(Put(row,T("键盘",14,Pine,true)),1);Grid.SetColumn(Put(row,T("手柄物理位置",14,Pine,true)),2);}
            else{
                var k=Choices(kl,Array.IndexOf(keyboard,opt.Keys[i]),j=>opt.Keys[n]=keyboard[j],132);
                var p=Choices(pl,Array.IndexOf(Player.PadId,opt.Pads[i])+1,j=>opt.Pads[n]=j==0?"":Player.PadId[j-1],168);
                k.HorizontalAlignment=p.HorizontalAlignment=HorizontalAlignment.Left;
                Grid.SetColumn(Put(row,k),1);Grid.SetColumn(Put(row,p),2);
            }
            var box=Card(row,0,i%2==0?"#FFFFFF":"#F1F3E9",7);box.Padding=new Thickness(15,0,0,0);box.Margin=new Thickness(0,0,0,2);Put(grid,box);
        }
        Put(page,grid);
    }
    void Saves(){
        Put(page,Line(B("导入存档",()=>Transfer("import-save")),B("导出存档",()=>Transfer("export-save")))).Margin=new Thickness(0,0,0,12);
        var files=Player.Info();
        var s=new StackPanel();Put(s,T("当前存档",17,Pine,true));
        Put(s,T(files.Length==0?"暂无存档。创建游戏进度后即可备份。":String.Format("最近写入   {0:yyyy-MM-dd  HH:mm:ss}      {1} 个文件    {2:N1} KB",files[0].LastWriteTime,files.Length,files.Sum(f=>f.Length)/1024.0),14,Grey)).Margin=new Thickness(0,12,0,14);
        Put(s,Line(B("备份存档",()=>{Player.Snapshot();Open(4);Tell("存档已备份。");},Pine,"White"),B("打开存档目录",()=>Process.Start("explorer.exe","\""+Player.Save+"\"")),B("打开备份目录",()=>Process.Start("explorer.exe","\""+Player.Backups+"\""))));
        Put(page,Card(s));
        var m=new StackPanel();Put(m,T("备份记录",17,Pine,true));Put(m,T("还原前自动保留当前存档。请在游戏退出后操作。",13,Grey)).Margin=new Thickness(0,10,0,10);
        var list=Directory.GetDirectories(Player.Backups).Where(f=>!f.EndsWith(".partial")).OrderByDescending(f=>f).ToArray();
        if(list.Length==0)Put(m,T("尚未创建备份",14,Grey));
        foreach(var dir in list){
            string name=Path.GetFileName(dir);
            Put(m,Row(name,B("还原",()=>{
                if(MessageBox.Show(Strings.Text("将当前进度备份并还原到 "+name+"？"),Strings.Text("还原存档"),MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)==MessageBoxResult.Yes){
                    Player.Restore(dir);Open(4);Tell("还原完成，原进度保留在备份记录里。");
                }})));
        }
        Put(page,Card(m));
    }
    static int Execute(ProcessStartInfo si,string file="launcher-game.log"){
        using(var log=new FileStream(Path.Combine(Player.Work,file),FileMode.Create,FileAccess.Write,FileShare.ReadWrite))
        using(var proc=Process.Start(si)){
            var err=proc.StandardError.BaseStream.CopyToAsync(log);
            var output=proc.StandardOutput.BaseStream.CopyToAsync(Stream.Null);
            proc.WaitForExit();Task.WaitAll(err,output);
            var bytes=System.Text.Encoding.UTF8.GetBytes("\n[launcher] exit "+proc.ExitCode+"\n");
            log.Write(bytes,0,bytes.Length);
            return proc.ExitCode;
        }
    }
    async void RunGame(){
        if(playing)return;
        try{
            if(Player.Running()){Tell("游戏正在运行，请先退出游戏。");return;}
            var start=Player.StartInfo(opt);
            Player.Store(opt);
            playing=true;play.IsEnabled=save.IsEnabled=scroll.IsEnabled=false;
            foreach(var n in nav)n.IsEnabled=false;
            timer.Stop();pads.Close();Tell("游戏运行中，退出游戏后可修改设置。");
            WindowState=WindowState.Minimized;
            int code;
            using(var guard=new FileStream(Path.Combine(Player.Data,"desktop.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.ReadWrite)){
                guard.Lock(0,1);
                code=await Task.Run(()=>Execute(start));
            }
            Tell(code==0?"游戏已退出。":"游戏退出码 "+code+"，请检查 player 下的 launcher-game.log。");
        }catch(Exception e){Tell(e.Message);}
        finally{
            if(playing){
                playing=false;play.IsEnabled=save.IsEnabled=scroll.IsEnabled=true;
                foreach(var n in nav)n.IsEnabled=true;
                pads.Init();Open(current);Poll(true);timer.Start();WindowState=WindowState.Normal;Activate();
            }
        }
    }
    void Test(bool game,string chosen){
        if(ProgressText("[import] 100/200")!="正在复制文件 100/200" ||
           ProgressText("[12/34] Building")!="正在编译游戏 12/34" ||
           ProgressText("unrelated")!=null)throw new Exception("transfer progress");
        if(play.IsEnabled!=Player.Ready())throw new Exception("Play state");
        if(new Preferences().Language!=Strings.English)throw new Exception("Default language");
        // Exercise profiles created before the game and UI settings were separated.
        foreach(int index in new[]{0,1,2}){
            File.WriteAllText(Player.Config,"{\"Language\":"+index+"}");
            var legacy=Player.Read();
            if(legacy.Language!=index||legacy.GameLanguage!=new[]{"zh","jp","en"}[index])
                throw new Exception("Legacy language profile");
        }
        int original=languageSelector.SelectedIndex;
        var before=opt.GameLanguage;
        int dutch=Array.FindIndex(texts,x=>x.key=="nl");
        gameSelector.SelectedIndex=dutch;
        if(opt.Language!=original||Player.Read().GameLanguage!="nl")throw new Exception("Game selection");

        string[] titles={"游戏主页","ホーム","Home"};
        foreach(int index in new[]{Strings.Chinese,Strings.Japanese,Strings.English,original}){
            languageSelector.SelectedIndex=index;
            if(heading.Text!=titles[index] || opt.Language!=index || Player.Read().GameLanguage!="nl" ||
               (File.Exists(Player.Config)&&Player.Read().Language!=index))
                throw new Exception("Language change");
        }
        opt.GameLanguage=chosen??(game?new[]{"zh","jp","en"}[original]:before);
        Player.Store(opt);
        var probe=Path.Combine(Player.Save,"example.dat");
        File.WriteAllText(probe,"v1");var snap=Player.Snapshot();File.WriteAllText(probe,"v2");Player.Restore(snap);
        if(File.ReadAllText(probe)!="v1"||!Directory.GetDirectories(Player.Backups).Any(f=>File.ReadAllText(Path.Combine(f,"example.dat"))=="v2"))throw new Exception("restore");
        File.Delete(probe);
        var surface=(FrameworkElement)Content;
        for(int i=0;i<Titles.Length;i++){
            Open(i);Poll(true);surface.Measure(new Size(950,665));surface.Arrange(new Rect(0,0,950,665));surface.UpdateLayout();
            var bitmap=new RenderTargetBitmap(950,665,96,96,PixelFormats.Pbgra32);bitmap.Render(surface);
            var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bitmap));
            using(var stream=File.Create(Path.Combine(Player.Work,"ui-"+i+".png")))png.Save(stream);
        }
        if(!opt.LowLatency)throw new Exception("latency default");
        opt.LowLatency=false;
        if(game&&Player.StartInfo(opt).EnvironmentVariables["YWW_LOW_LATENCY"]!="0")throw new Exception("latency off");
        opt.LowLatency=true;
        opt.Smooth=false;opt.Keys[0]="P";opt.Deadzone=21;opt.Scale=1;opt.Sync=1;opt.Volume=0;
        if(pads.List.Any())opt.Device=pads.List.First().Path;
        Player.Store(opt);var loaded=Player.Read();
        if(loaded.Keys[0]!="P"||loaded.Deadzone!=21||loaded.Pads[0]!="B")throw new Exception("profile");
        pads.Close();
        if(!game){File.WriteAllText(Path.Combine(Player.Work,"passed.txt"),"OK");return;}
        var si=Player.StartInfo(loaded);
        var env=si.EnvironmentVariables;
        var choice=texts.First(x=>x.key==loaded.GameLanguage);
        if(loaded.Language!=original || loaded.GameLanguage!=opt.GameLanguage ||
           env.ContainsKey("YWW_LOCALE_DIR")!=(choice.kind!="native"))
            throw new Exception("Game language");
        if(si.EnvironmentVariables["YWW_LOW_LATENCY"]!="1"||si.EnvironmentVariables["YWW_ASYNC_COMPILE"]!="0"||si.EnvironmentVariables["WWHD_VK_PRESENT_MODE"]!="mailbox"||si.EnvironmentVariables["WWHD_RES_SCALE"]!="1.5")throw new Exception("settings");
        if(game){
            var e=si.EnvironmentVariables;
            e["WWHD_FS_TRACE"]="1";
            e["WWHD_NO_HOST_INPUT"]="1";e["WWHD_HIDDEN_WINDOWS"]="1";e["WWHD_EXIT_AT_FRAME"]="1150";
            e["WWHD_DUMP_FRAMES"]="780,1000";e["WWHD_DUMP_PRESENT"]="1";e["WWHD_KEYS"]="825-840:P";e["WWHD_LOG_BUTTONS"]="1";
            if(Execute(si)!=0||!File.Exists(Path.Combine(Player.Work,"frame_1000.png")))throw new Exception("launch");
            string log=File.ReadAllText(Path.Combine(Player.Work,"launcher-game.log"));
            string table="/message/"+choice.locale+"/merino.msbt";
            if(!log.Contains(table) || (choice.kind!="native" && !log.Contains("[locale] /vol/content"+table)))
                throw new Exception("Missing game language resources");

        }
        File.WriteAllText(Path.Combine(Player.Work,"passed.txt"),"OK");
    }
    [STAThread]static int Main(string[] args){
        bool test=args.Contains("--self-test");
        using(var mutex=new Mutex(true,"Local\\YWWLaunch32"+(test?"Test":""),out first)){
            if(!first)return 2;
            try{
                Player.Init(test);
                int language=Strings.English;
                try{language=Player.Read().Language;}catch(Exception){}
                if(test){
                    if(args.Contains("--zh"))language=Strings.Chinese;
                    if(args.Contains("--ja"))language=Strings.Japanese;
                    if(args.Contains("--en")||args.Contains("--game-en"))language=Strings.English;
                }
                Strings.Load(language);
                var app=new Application();var win=new Launcher(test,language);
                if(test)win.Test(args.Contains("--game"),args.Where(x=>x.StartsWith("--text=")).Select(x=>x.Substring(7)).FirstOrDefault());else app.Run(win);
                return 0;
            }catch(Exception ex){
                if(test&&Player.Work!=null)File.WriteAllText(Path.Combine(Player.Work,"failure.txt"),ex.ToString());else MessageBox.Show(Strings.Text(ex.Message),Strings.Text("启动器"));
                return 1;
            }
        }
    }
    static bool first;
}
