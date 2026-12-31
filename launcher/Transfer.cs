// SPDX-License-Identifier: MPL-2.0
using System;
using System.Diagnostics;
using System.IO;
using System.Threading.Tasks;
using System.Windows;
using Microsoft.Win32;

partial class Launcher {
    string ChoosePath(string action) {
        if (action == "build") return "";
        if (action == "folder") {
            using (var picker = new System.Windows.Forms.FolderBrowserDialog()) {
                picker.Description = Strings.Text("选择游戏目录");
                return picker.ShowDialog() == System.Windows.Forms.DialogResult.OK ? picker.SelectedPath : null;
            }
        }
        bool report = action.EndsWith("-log");
        FileDialog dialog = action.StartsWith("import") ? (FileDialog)new OpenFileDialog() : new SaveFileDialog();
        dialog.Filter = report ? "JSON|*.json" : "ZIP|*.zip";
        dialog.FileName = report ? "report.json" : "";
        return dialog.ShowDialog(this) == true ? dialog.FileName : null;
    }

    static string ProgressText(string line) {
        if(line.StartsWith("[download] ") || line.StartsWith("[retry] "))return line;
        switch(line) {
            case "[import] checking": return "正在检查游戏文件";
            case "[build] preparing": return "正在准备运行库";
            case "[build] translating": return "正在转换游戏代码";
            case "[build] configuring": return "正在配置构建";
            case "[build] compiling": return "正在编译游戏";
        }
        if (System.Text.RegularExpressions.Regex.IsMatch(line, @"^\[import\] \d+/\d+$"))
            return "正在复制文件 " + line.Substring(9);
        var step = System.Text.RegularExpressions.Regex.Match(line, @"^\[(\d+/\d+)\] ");
        return step.Success ? "正在编译游戏 " + step.Groups[1].Value : null;
    }

    int RunTransfer(ProcessStartInfo start) {
        start.EnvironmentVariables["PYTHONUTF8"]="1";
        using(var process=Process.Start(start))
        using(var log=new StreamWriter(Path.Combine(Player.Work,"transfer.log"),false)) {
            var err=process.StandardError.ReadToEndAsync();
            string line;
            while((line=process.StandardOutput.ReadLine())!=null) {
                log.WriteLine(line);
                var progress=ProgressText(line);
                if(progress!=null)Dispatcher.BeginInvoke(new Action(()=>Tell(progress)));
            }
            process.WaitForExit();
            log.Write(err.GetAwaiter().GetResult());
            log.WriteLine("[launcher] exit "+process.ExitCode);
            return process.ExitCode;
        }
    }

    async void Transfer(string action) {
        if (playing || Player.Running()) return;
        string prompt = action == "import-save" ? "导入会备份当前进度。继续？" : "";
        if (prompt != "" && MessageBox.Show(Strings.Text(prompt),Title,MessageBoxButton.YesNo,
            MessageBoxImage.Question,MessageBoxResult.No) != MessageBoxResult.Yes) return;
        string path = ChoosePath(action);
        if (path == null) return;
        if (action == "folder") action = "import-game";
        string python = Environment.GetEnvironmentVariable("YWW_PYTHON") ?? "python.exe";
        string args = "\"" + Player.Script + "\" " + action;
        if (path != "") args += " \"" + path.TrimEnd('\\') + "\"";
        var start = new ProcessStartInfo(python,args) {
            UseShellExecute=false, CreateNoWindow=true, RedirectStandardError=true, RedirectStandardOutput=true
        };
        playing = true;
        play.IsEnabled = save.IsEnabled = scroll.IsEnabled = false;
        foreach (var item in nav) item.IsEnabled = false;
        timer.Stop();
        Tell("正在处理，首次编译可能需要几分钟。");
        try {
            int code = await Task.Run(() => RunTransfer(start));
            if (code == 0 && action == "import-log")
                MessageBox.Show(File.ReadAllText(Path.Combine(Player.Work,"transfer.log")),Title);
            if(code==0 && (action=="import-game" || action=="build")) {
                pads.Close(); pads.Init(); Poll(true);
            }
            Open(current);
            if(code==0)Tell("操作完成。");
            else if(action=="build" || action=="import-game"){
                var log=File.ReadAllText(Path.Combine(Player.Work,"transfer.log"));
                if(log.Contains("[disk]"))Tell("磁盘空间不足，请清理后重试。");
                else if(log.Contains("[offline]"))Tell("离线依赖缺失或损坏，请重新准备离线目录。");
                else if(log.Contains("[network]"))Tell("下载失败，请检查网络或使用离线依赖。");
                else if(log.Contains("Unsupported executable"))Tell("游戏版本不匹配，请选择日版 v32。");
                else if(log.Contains("Expected an extracted game directory") || log.Contains("Expected code/pj023.rpx") ||
                        (!log.Contains("[build] preparing") && (log.Contains("No such file or directory") || log.Contains("WinError 2") || log.Contains("WinError 3"))))Tell("请选择包含 code/pj023.rpx 和 content 的目录。");
                else if(log.Contains("Missing or empty game resources:"))Tell("游戏资源缺失，查看 transfer.log。");
                else if(log.Contains("[build] preparing"))Tell("编译失败，查看 transfer.log 后重新编译。");
                else Tell("导入失败，查看 transfer.log。");
            }else Tell("操作失败，查看 transfer.log。");
        } catch (Exception error) {
            Tell(error.Message);
        } finally {
            playing = false;
            play.IsEnabled = Player.Ready();
            save.IsEnabled = scroll.IsEnabled = true;
            foreach (var item in nav) item.IsEnabled = true;
            timer.Start();
        }
    }
}
