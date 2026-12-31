// SPDX-License-Identifier: MPL-2.0
using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;

sealed class Pads {
    const string Dll="SDL3.dll";
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)][return:MarshalAs(UnmanagedType.I1)]static extern bool SDL_Init(uint flags);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern void SDL_Quit();
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern void SDL_PumpEvents();
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern void SDL_FlushEvents(uint low,uint high);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern IntPtr SDL_GetGamepads(out int count);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern IntPtr SDL_GetGamepadNameForID(int id);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern IntPtr SDL_GetGamepadPathForID(int id);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern IntPtr SDL_OpenGamepad(int id);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern void SDL_CloseGamepad(IntPtr pad);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern void SDL_free(IntPtr ptr);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)][return:MarshalAs(UnmanagedType.I1)]static extern bool SDL_GetGamepadButton(IntPtr pad,int button);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern short SDL_GetGamepadAxis(IntPtr pad,int axis);
    [DllImport(Dll,CallingConvention=CallingConvention.Cdecl)]static extern void SDL_UpdateGamepads();
    static string Str(IntPtr ptr){
        if(ptr==IntPtr.Zero)return "";
        int n=0;while(Marshal.ReadByte(ptr,n)!=0)n++;
        var b=new byte[n];Marshal.Copy(ptr,b,0,n);return Encoding.UTF8.GetString(b);
    }
    public class Device {public int Id;public string Name,Path;public IntPtr Pad;}
    public List<Device> List=new List<Device>();
    public string Error="";
    bool ready;
    public void Init(){
        Environment.SetEnvironmentVariable("SDL_JOYSTICK_HIDAPI_JOY_CONS","1");
        Environment.SetEnvironmentVariable("SDL_JOYSTICK_HIDAPI_COMBINE_JOY_CONS","1");
        try{ready=SDL_Init(0x2000);Error=ready?"":"无法启动 SDL 手柄服务";Scan();}
        catch(Exception e){Error=e.Message;}
    }
    public void Close(){
        if(!ready)return;
        foreach(var d in List)if(d.Pad!=IntPtr.Zero)SDL_CloseGamepad(d.Pad);
        List.Clear(); SDL_Quit();ready=false;
    }
    public bool Scan(){
        if(!ready)return false;
        SDL_PumpEvents();SDL_FlushEvents(0,65535);
        int count;var ids=SDL_GetGamepads(out count);
        if(ids==IntPtr.Zero)return false;
        var found=new List<int>();
        try{for(int i=0;i<count;i++)found.Add(Marshal.ReadInt32(ids,i*4));}finally{SDL_free(ids);}
        if(found.SequenceEqual(List.Select(d=>d.Id)))return false;
        foreach(var d in List)if(d.Pad!=IntPtr.Zero)SDL_CloseGamepad(d.Pad);
        List=found.Select(id=>new Device{Id=id,Name=Str(SDL_GetGamepadNameForID(id)),Path=Str(SDL_GetGamepadPathForID(id)),Pad=SDL_OpenGamepad(id)}).ToList();
        return true;
    }
    static readonly int[] Codes={0,1,2,3,9,10,-1,-1,6,4,5,11,12,13,14,7,8};
    public List<int> Active(string selected,out string axes){
        var result=new List<int>();axes="";
        if(!ready||selected=="keyboard")return result;
        SDL_PumpEvents();SDL_FlushEvents(0,65535);SDL_UpdateGamepads();
        foreach(var d in List.Where(d=>d.Pad!=IntPtr.Zero&&(String.IsNullOrEmpty(selected)||d.Path==selected))){
            for(int i=0;i<Codes.Length;i++)if(Codes[i]>=0&&SDL_GetGamepadButton(d.Pad,Codes[i]))result.Add(i);
            var values=Enumerable.Range(0,6).Select(i=>SDL_GetGamepadAxis(d.Pad,i)/32768.0).ToArray();
            for(int i=0;i<2;i++){
                if(values[i+4]>.5)result.Add(6+i);
                if(Math.Abs(values[2*i])>.6)result.Add(19+4*i+(values[2*i]>0?1:0));
                if(Math.Abs(values[2*i+1])>.6)result.Add(17+4*i+(values[2*i+1]>0?1:0));
            }
            if(axes==""||result.Count>0)axes=String.Format("左摇杆    {0,4:0}%   {1,4:0}%        右摇杆    {2,4:0}%   {3,4:0}%",values[0]*100,values[1]*100,values[2]*100,values[3]*100);
        }
        return result.Distinct().ToList();
    }
}
