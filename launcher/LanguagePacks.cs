// SPDX-License-Identifier: MPL-2.0
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;

sealed class GameText {
    public string key { get; set; }
    public string name { get; set; }
    public string kind { get; set; }
    public string locale { get; set; }
    public string version { get; set; }
    public string @base { get; set; }
    public int messages { get; set; }
    public int fonts { get; set; }
    public int graphics { get; set; }
    public string Label {
        get {
            if(kind=="partial")return name+" · "+Strings.Text("部分翻译");
            if(kind=="pack")return name+" · "+version;
            if(kind=="invalid")return name+" · "+Strings.Text("需要修复");
            return name;
        }
    }
    public static T Call<T>(string action, string value="", string replace=""){
        var json=new JavaScriptSerializer();
        string script=Path.Combine(Player.Bin,"languages.py");
        string python=Environment.GetEnvironmentVariable("YWW_PYTHON") ?? "python.exe";
        var start=new ProcessStartInfo(python,"-I -X utf8 \""+script+"\" bridge"){
            WorkingDirectory=Player.Bin,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
            StandardErrorEncoding=Encoding.UTF8,StandardOutputEncoding=Encoding.UTF8
        };
        using(var p=Process.Start(start)){
            var output=p.StandardOutput.ReadToEndAsync();
            var err=p.StandardError.ReadToEndAsync();
            var bytes=Encoding.UTF8.GetBytes(json.Serialize(new {root=Player.Root,data=Player.Data,action,value,replace}));
            p.StandardInput.BaseStream.Write(bytes,0,bytes.Length);
            p.StandardInput.Close();
            p.WaitForExit();
            if(p.ExitCode!=0)throw new IOException(err.Result.Trim());
            return json.Deserialize<T>(output.Result);
        }
    }
}

partial class Launcher {
    GameText[] texts;
    ComboBox gameSelector;
    void RefreshLanguages(){
        texts=GameText.Call<GameText[]>("list");
        if(!texts.Any(x=>x.key==opt.GameLanguage && x.kind!="invalid")){
            opt.GameLanguage="en";
            Tell("语言包不可用，已切换到英语。");
        }
    }
    void LanguageRows(StackPanel s){
        languageSelector=Choices(new[]{"简体中文","日本語","English"},opt.Language,ChangeLanguage);
        Put(s,Row("启动器语言",languageSelector,44));
        var available=texts.Where(x=>x.kind!="invalid").ToArray();
        gameSelector=Choices(available.Select(x=>x.Label).ToArray(),
            Array.FindIndex(available,x=>x.key==opt.GameLanguage),i=>{
                opt.GameLanguage=available[i].key;
                Player.Store(opt);
                Tell("设置已保存，下次启动游戏时生效。");
            });
        Put(s,Row("游戏语言",gameSelector,44));
    }
    void Languages(){
        var s=new StackPanel();
        LanguageRows(s);
        var hint=Put(s,T("葡萄牙语和俄语仅有少量原文，其余显示英语。",13,Grey));
        hint.Margin=new Thickness(0,9,0,0);
        hint.TextWrapping=TextWrapping.Wrap;
        Put(page,Card(s));
        var action=new StackPanel();
        Put(action,T("第三方语言包",17,Pine,true));
        var desc=Put(action,T("选择带有 content 的文件夹或 ZIP。仅导入可信来源的翻译。",13,Grey));
        desc.TextWrapping=TextWrapping.Wrap;
        desc.Margin=new Thickness(0,6,0,14);
        Put(action,Line(B("导入文件夹",()=>ImportPack(true,null)),B("导入 ZIP",()=>ImportPack(false,null)),
            B("刷新列表",()=>{RefreshLanguages();Open(5);})));
        Put(page,Card(action));
        var installed=texts.Where(x=>x.kind=="pack"||x.kind=="legacy"||x.kind=="invalid").ToArray();
        if(installed.Length==0)Put(page,T("尚未安装语言包。",14,Grey));
        foreach(var item in installed){
            var row=new DockPanel();
            if(item.kind=="legacy"){
                Put(row,T("本地目录 · zh-CN",13,Grey),Dock.Right);
            }else{
                Put(row,Line(B("更新",()=>PickUpdate(item)),B("删除",()=>RemovePack(item),"#FCE9DF",Orange)),Dock.Right);
            }
            var details=Put(row,new StackPanel());
            var name=Put(details,T("",15,Pine,true));name.Text=item.Label;name.ToolTip=item.Label;
            var note=Put(details,T("",12,Grey));note.Text=item.key+"   /   "+item.@base;
            Put(page,Card(row,12));
        }
    }
    void PickUpdate(GameText item){
        var result=MessageBox.Show(this,Strings.Text("从 ZIP 更新？选择“否”可从文件夹更新。"),Title,
            MessageBoxButton.YesNoCancel,MessageBoxImage.Question);
        if(result!=MessageBoxResult.Cancel)ImportPack(result==MessageBoxResult.No,item);
    }
    void RemovePack(GameText item){
        if(playing||Player.Running()){Tell("请先退出游戏。");return;}
        if(MessageBox.Show(this,Strings.Text("移除语言包并保留本地备份？")+"\n"+item.name,Title,
            MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
        GameText.Call<string>("remove",item.key);
        if(opt.GameLanguage==item.key)opt.GameLanguage="en";
        RefreshLanguages();Player.Store(opt);Open(5);Tell("语言包已移除。");
    }
    async void ImportPack(bool folder,GameText update){
        if(playing||Player.Running()){Tell("请先退出游戏。");return;}
        string path;
        if(folder){
            using(var dlg=new System.Windows.Forms.FolderBrowserDialog()){
                dlg.Description=Strings.Text("选择语言包文件夹");
                dlg.ShowNewFolderButton=false;
                if(dlg.ShowDialog()!=System.Windows.Forms.DialogResult.OK)return;
                path=dlg.SelectedPath;
            }
        }else{
            var dlg=new Microsoft.Win32.OpenFileDialog{Filter="ZIP|*.zip"};
            if(dlg.ShowDialog(this)!=true)return;
            path=dlg.FileName;
        }
        playing=true;scroll.IsEnabled=play.IsEnabled=save.IsEnabled=false;
        foreach(var button in nav)button.IsEnabled=false;
        Tell("正在检查语言包…");
        try{
            var info=await Task.Run(()=>GameText.Call<GameText>("inspect",path));
            var previous=update??texts.FirstOrDefault(x=>x.key==info.key);
            string prompt=previous==null?"安装并使用这个语言包？":"更新并使用这个语言包？旧版将备份。";
            string note=Strings.Text(prompt)+"\n\n"+(previous==null?"":previous.name+" → ")+info.name+"   ·   "+info.version+
                "\n"+Strings.Text("基础语言")+"    "+texts.First(x=>x.key==info.@base).name+
                "\nMSBT × "+info.messages+"     BFFNT × "+info.fonts+"     GFA × "+info.graphics;
            if(MessageBox.Show(this,note,Title,MessageBoxButton.YesNo,MessageBoxImage.Question)!=MessageBoxResult.Yes){
                Tell("");return;
            }
            string key=await Task.Run(()=>GameText.Call<string>("install",path,previous==null?"":previous.key));
            opt.GameLanguage=key;RefreshLanguages();Player.Store(opt);Open(5);Tell("语言包已启用。");
        }catch(Exception ex){
            Tell("语言包导入失败。");
            MessageBox.Show(this,Strings.Text("语言包导入失败。")+"\n"+ex.Message,Title,MessageBoxButton.OK,MessageBoxImage.Warning);
        }finally{
            playing=false;scroll.IsEnabled=play.IsEnabled=save.IsEnabled=true;
            foreach(var button in nav)button.IsEnabled=true;
        }
    }
}
