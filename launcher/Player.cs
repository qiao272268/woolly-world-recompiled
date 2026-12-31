// SPDX-License-Identifier: MPL-2.0
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

public sealed class Preferences {
    public string GameLanguage;
    public int Language=Strings.English, Scale, Sync, Filter;
    public bool Fullscreen, Aniso, Fxaa, Async=true, Prewarm=true, Cache=true, Smooth=true, LowLatency=true;
    public int Volume=80, Deadzone=18;
    public string Device="";
    public string[] Keys=Player.DefaultKeys.ToArray(), Pads=Player.Nintendo();
}
static class Player {
    internal static readonly string[] Id="A B X Y L R ZL ZR Plus Minus Home DpadUp DpadDown DpadLeft DpadRight LeftStickClick RightStickClick LeftStickUp LeftStickDown LeftStickLeft LeftStickRight RightStickUp RightStickDown RightStickLeft RightStickRight".Split();
    internal static readonly string[] Labels="A B X Y L R ZL ZR ＋开始 －选择 HOME 十字键↑ 十字键↓ 十字键← 十字键→ 左摇杆按下 右摇杆按下 左摇杆↑ 左摇杆↓ 左摇杆← 左摇杆→ 右摇杆↑ 右摇杆↓ 右摇杆← 右摇杆→".Split();
    internal static readonly string[] DefaultKeys="K/Space J L I Q E LeftShift C Return Tab H 1 2 3 4 X V W S A D Up Down Left Right".Split();
    internal static readonly string[] PadId="A B X Y LeftShoulder RightShoulder LeftTrigger RightTrigger Menu Options Home DpadUp DpadDown DpadLeft DpadRight LeftStickButton RightStickButton LeftStickUp LeftStickDown LeftStickLeft LeftStickRight RightStickUp RightStickDown RightStickLeft RightStickRight".Split();
    internal static readonly string[] PadNames={"B 下 / A / ×","A 右 / B / ○","Y 左 / X / □","X 上 / Y / △","L / LB","R / RB","ZL / LT","ZR / RT","+ / Start","− / Select","Home","十字键 ↑","十字键 ↓","十字键 ←","十字键 →","L3","R3","左摇杆 ↑","左摇杆 ↓","左摇杆 ←","左摇杆 →","右摇杆 ↑","右摇杆 ↓","右摇杆 ←","右摇杆 →"};
    internal static string[] Nintendo(){return "B A Y X".Split().Concat(PadId.Skip(4)).ToArray();}
    internal static readonly string[] Scales={"1","1.5","2","3","4"}, Modes={"fifo","mailbox","immediate"}, Filters={"smooth","sharp","integer"};
    internal static readonly string Bin=AppDomain.CurrentDomain.BaseDirectory, Root=Path.GetFullPath(Path.Combine(Bin,".."));
    internal static readonly string Script=Path.GetFullPath(Path.Combine(Root,@"..\..\desktop.py"));
    internal static string Data, Work, Save, Backups, Config, Controls;
    static readonly UTF8Encoding Utf8=new UTF8Encoding(false);
    static readonly JavaScriptSerializer Json=new JavaScriptSerializer();
    internal static void Init(bool test){
        Data=test ? Path.Combine(Root,@"test\launcher-"+DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")) : GameText.Call<string>("profile");
        Work=test ? Data : Path.Combine(Data,"player");
        Save=Path.Combine(Work,"save"); Backups=Path.Combine(Work,"backups");
        Config=Path.Combine(Work,"launcher.json"); Controls=Path.Combine(Work,"controls.json");
        foreach(var p in new[]{Work,Save,Backups,Path.Combine(Work,"config")})Directory.CreateDirectory(p);
    }
    internal static bool Installed(){return File.Exists(Path.Combine(Root,@"assets\code\pj023.rpx"));}
    internal static bool Ready(){
        return Installed() && File.Exists(Path.Combine(Bin,"runtime-revision")) && File.Exists(Path.Combine(Bin,"wwhd.exe"));
    }
    internal static Preferences Read(){
        if(!File.Exists(Config))return new Preferences{GameLanguage="en"};
        var p=Json.Deserialize<Preferences>(File.ReadAllText(Config));
        if(p==null||p.Keys==null||p.Pads==null||p.Keys.Length!=Id.Length||p.Pads.Length!=Id.Length||
            p.Keys.Any(k=>k==null)||p.Pads.Any(k=>k!=""&&!PadId.Contains(k))||
            p.Language<0||p.Language>2||p.Scale<0||p.Scale>=Scales.Length||p.Sync<0||p.Sync>=Modes.Length||p.Filter<0||p.Filter>=Filters.Length)
            throw new InvalidDataException("设置文件格式有误。");
        if(String.IsNullOrEmpty(p.GameLanguage))p.GameLanguage=new[]{"zh","jp","en"}[p.Language];
        return p;
    }
    static void Write(string path,object data){
        string temp=path+".tmp";
        File.WriteAllText(temp,Json.Serialize(data),Utf8);
        if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
    }
    internal static void Store(Preferences p){
        var keys=new Dictionary<string,string[]>(); var pads=new Dictionary<string,string>();
        for(int i=0;i<Id.Length;i++){
            keys[Id[i]]=p.Keys[i].Split(new[]{'/'},StringSplitOptions.RemoveEmptyEntries);
            pads[Id[i]]=String.IsNullOrEmpty(p.Pads[i])?null:p.Pads[i];
        }
        Write(Controls,new{keyboard=keys,controller=pads,options=new{stick_deadzone=p.Deadzone/100.0,invert_camera_y=false}});
        Write(Config,p);
    }
    static string Flag(bool b){return b?"1":"0";}
    internal static ProcessStartInfo StartInfo(Preferences p){
        string assets=Path.Combine(Root,"assets");
        if(!File.Exists(Path.Combine(Bin,"runtime-revision"))||!File.Exists(Path.Combine(assets,@"code\pj023.rpx"))||!Directory.Exists(Path.Combine(assets,"content")))
            throw new IOException("找不到游戏资源，请检查原游戏目录与 assets 链接。");
        var locale=GameText.Call<Dictionary<string,string>>("resolve",p.GameLanguage);
        var si=new ProcessStartInfo(Path.Combine(Bin,"wwhd.exe"),"--game \""+assets+"\" --save \""+Save+"\""){
            WorkingDirectory=Work,UseShellExecute=false,CreateNoWindow=true,RedirectStandardError=true,RedirectStandardOutput=true};
        var e=si.EnvironmentVariables;
        foreach(var k in e.Keys.Cast<string>().ToArray())if(k.StartsWith("WWHD_")||k.StartsWith("YWW_"))e.Remove(k);
        e["APPDATA"]=Path.Combine(Work,"config");
        foreach(var setting in locale)e[setting.Key]=setting.Value;
        e["SDL_JOYSTICK_HIDAPI_JOY_CONS"]="1";
        e["SDL_JOYSTICK_HIDAPI_COMBINE_JOY_CONS"]="1";
        if(p.Device=="keyboard")e["WWHD_NO_CONTROLLERS"]="1";
        else if(!String.IsNullOrEmpty(p.Device))e["YWW_PAD_PATH"]=p.Device;
        e["WWHD_CONTROLS"]=Controls;e["WWHD_RPX"]="pj023.rpx";e["WWHD_INTERP_FPS"]="60";
        foreach(string k in new[]{"INTERP","VIEW_BUTTON"})e["WWHD_"+k]="0";
        foreach(string k in new[]{"GAME_UI_ONLY","PRO_CONTROLLER","NO_GAMEPAD"})e["WWHD_"+k]="1";
        e["YWW_ASYNC_COMPILE"]=Flag(p.Smooth);
        e["YWW_LOW_LATENCY"]=Flag(p.LowLatency);
        e["WWHD_VK_ASYNC_PRESENT"]=Flag(p.Async);e["WWHD_VK_PREWARM"]=Flag(p.Prewarm);e["WWHD_VK_BUFFER_CACHE"]=Flag(p.Cache);
        e["WWHD_RES_SCALE"]=Scales[p.Scale];e["WWHD_VK_PRESENT_MODE"]=Modes[p.Sync];e["WWHD_SCALE_FILTER"]=Filters[p.Filter];
        e["WWHD_FULLSCREEN"]=Flag(p.Fullscreen);e["WWHD_ANISO"]=Flag(p.Aniso);e["WWHD_FXAA"]=Flag(p.Fxaa);
        e["WWHD_AUDIO_VOLUME"]=(p.Volume/100.0).ToString(CultureInfo.InvariantCulture);
        return si;
    }
    internal static bool Running(){
        if(Work==Data)return false; // Isolated self-test.
        try {
            using(var guard=new FileStream(Path.Combine(Data,"desktop.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.ReadWrite))
                guard.Lock(0,1);
        } catch(IOException){return true;}
        return Process.GetProcessesByName("wwhd").Any(proc=>{using(proc){try{return String.Equals(proc.MainModule.FileName,Path.Combine(Bin,"wwhd.exe"),StringComparison.OrdinalIgnoreCase);}catch{return !proc.HasExited;}}});
    }
    static void Normal(string path){
        if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("存档含链接，已取消操作。");
    }
    static IEnumerable<string> Files(string root){
        Normal(root);
        foreach(string f in Directory.GetFiles(root)){Normal(f);yield return f;}
        foreach(string d in Directory.GetDirectories(root))foreach(string f in Files(d))yield return f;
    }
    internal static FileInfo[] Info(){return Files(Save).Select(f=>new FileInfo(f)).OrderByDescending(f=>f.LastWriteTime).ToArray();}
    static void Copy(string from,string to){
        Normal(from);Directory.CreateDirectory(to);
        foreach(string f in Directory.GetFiles(from)){Normal(f);File.Copy(f,Path.Combine(to,Path.GetFileName(f)));}
        foreach(string sub in Directory.GetDirectories(from))Copy(sub,Path.Combine(to,Path.GetFileName(sub)));
    }
    internal static string Snapshot(){
        if(Running())throw new IOException("请先退出游戏。");
        if(!Info().Any())throw new IOException("还没有存档，请先在游戏中保存进度。");
        Normal(Backups);
        string dest=Path.Combine(Backups,DateTime.Now.ToString("yyyy-MM-dd  HH-mm-ss-fff"));
        Copy(Save,dest+".partial");Directory.Move(dest+".partial",dest);return dest;
    }
    internal static void Restore(string path){
        Normal(Backups);Normal(Save);
        if(Running()||Path.GetDirectoryName(path)!=Backups||!Files(path).Any())throw new IOException("请先退出游戏并选择有效备份。");
        string staged=Path.Combine(Work,"restore-"+Guid.NewGuid().ToString("N"));
        Copy(path,staged);
        string prev=Path.Combine(Backups,DateTime.Now.ToString("yyyy-MM-dd  HH-mm-ss-fff")+"  before-restore");
        Directory.Move(Save,prev);
        try{Directory.Move(staged,Save);}catch{Directory.Move(prev,Save);throw;}
    }
}
