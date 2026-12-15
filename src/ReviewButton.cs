using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Globalization;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

[assembly:System.Reflection.AssemblyVersion("1.0.0.0")]
internal sealed class ReviewButton : Form {
    const string ReaderName = "Codex Lighthouse · Codex 灯塔";
    const string AppName = "Codex Lighthouse · 快捷按钮";
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Dir = Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA") ?? Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"CodexLighthouse");
    const string StopName=@"Local\CodexLighthouse.Overlay.Stop";
    static System.Threading.EventWaitHandle stop;
    static readonly string SaveFile = Path.Combine(Dir,"button-position.txt");
    [StructLayout(LayoutKind.Sequential)]
    struct RECT { public int left,top,right,bottom; }
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h,out RECT r);
    [DllImport("user32.dll")] static extern bool ClientToScreen(IntPtr h,ref Point p);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,StringBuilder s,int n);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern IntPtr FindWindow(string c,string title);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h,int how);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    readonly Timer timer=new Timer();
    readonly ToolTip tips=new ToolTip();
    IntPtr host=IntPtr.Zero;
    int hostPid;
    Rectangle limits;
    Point origin,offset;
    double rx=1,ry=.35;
    bool pressed,drag,hover,menu,busy;
    DateTime waitUntil;
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get { var p=base.CreateParams;p.ExStyle|=0x80080;return p; }
    }
    public ReviewButton(){
        Text=AppName;
        AutoScaleMode=AutoScaleMode.None;
        StartPosition=FormStartPosition.Manual;
        FormBorderStyle=FormBorderStyle.None;
        ShowInTaskbar=false; TopMost=true; DoubleBuffered=true;
        Cursor=Cursors.Hand;
        AccessibleName="打开对话回顾";
        AccessibleRole=AccessibleRole.PushButton;
        tips.SetToolTip(this,"单击打开对话回顾，拖动调整位置，右键查看选项");
        var options=new ContextMenuStrip();
        options.Items.Add("打开对话回顾",null,(s,e)=>Launch());
        AppearanceMenu(options);
        options.Items.Add("恢复默认位置",null,(s,e)=>{rx=1;ry=.35;Save();});
        options.Items.Add(new ToolStripSeparator());
        options.Items.Add("退出悬浮按钮",null,(s,e)=>Application.Exit());
        options.Opening+=(s,e)=>menu=true;
        options.Closed+=(s,e)=>menu=false;
        ContextMenuStrip=options;
        try {
            string[] p=File.ReadAllLines(SaveFile);
            double a,b;
            if(p.Length==2 && double.TryParse(p[0],NumberStyles.Float,CultureInfo.InvariantCulture,out a)
                && double.TryParse(p[1],NumberStyles.Float,CultureInfo.InvariantCulture,out b)
                && a>=0 && a<=1 && b>=0 && b<=1){rx=a;ry=b;}
        } catch(IOException){} catch(UnauthorizedAccessException){}
        var handle=Handle;
        timer.Interval=90;
        timer.Tick+=(s,e)=>{if(stop.WaitOne(0))Application.Exit();else Sync();};
    }
    public void Run(){timer.Start();Sync();}
    protected override void Dispose(bool disposing){
        if(disposing){timer.Dispose();tips.Dispose();}
        base.Dispose(disposing);
    }
    static bool Eligible(IntPtr h,int pid){
        var name=new StringBuilder(80);
        GetClassName(h,name,name.Capacity);
        if(!name.ToString().StartsWith("Chrome_WidgetWin_",StringComparison.Ordinal))return false;
        try {
            using(var process=Process.GetProcessById(pid)){
                string app=process.ProcessName;
                return String.Equals(app,"ChatGPT",StringComparison.OrdinalIgnoreCase)
                    || String.Equals(app,"Codex",StringComparison.OrdinalIgnoreCase);
            }
        } catch(ArgumentException){} catch(System.ComponentModel.Win32Exception){} catch(InvalidOperationException){}
        return false;
    }
    void SleepButton(){
        if(Visible)Hide();
        host=IntPtr.Zero;
        if(timer.Interval!=240)timer.Interval=240;
    }
    void Sync(){
        if(menu||pressed)return;
        IntPtr h=GetForegroundWindow();
        if(h==Handle)h=host;
        if(h==IntPtr.Zero||!IsWindowVisible(h)||IsIconic(h)){SleepButton();return;}
        int pid;
        GetWindowThreadProcessId(h,out pid);
        if((h!=host||pid!=hostPid)&&!Eligible(h,pid)){SleepButton();return;}
        RECT rect;
        var corner=Point.Empty;
        if(!GetClientRect(h,out rect)||!ClientToScreen(h,ref corner)||rect.right<450||rect.bottom<330){SleepButton();return;}
        if(host!=h&&tone=="auto"){systemDark=WindowsDark();rendered=false;}
        host=h;hostPid=pid;
        if(timer.Interval!=16)timer.Interval=16;
        double scale=1;
        try{scale=Math.Max(1,GetDpiForWindow(h)/96.0);}catch(EntryPointNotFoundException){}
        Place(new Rectangle(corner.X,corner.Y,rect.right,rect.bottom),scale);
        if(!Visible){Show();PaintLayer();}
        if(busy && (DateTime.UtcNow>waitUntil||FindWindow(null,ReaderName)!=IntPtr.Zero)){busy=false;PaintLayer();}
    }
    static readonly string StyleFile=Path.Combine(Dir,"button-style.txt");
    internal bool compact;
    internal string tone="auto";
    bool systemDark;
    double dpiScale=1;
    bool rendered;
    const int Halo=8;
    [StructLayout(LayoutKind.Sequential, Pack=1)]
    struct Blend { public byte op, flags, opacity, format; }
    [DllImport("user32.dll",SetLastError=true)] static extern bool UpdateLayeredWindow(
        IntPtr wnd,IntPtr dest,ref Point loc,ref Size size,IntPtr src,ref Point from,uint key,ref Blend blend,uint flags);
    [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr h);
    [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc,IntPtr obj);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
    [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);

    static bool WindowsDark(){
        try{return Convert.ToInt32(Microsoft.Win32.Registry.GetValue(
            @"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize","AppsUseLightTheme",1))==0;}
        catch{return false;}
    }
    void AppearanceMenu(ContextMenuStrip options){
        systemDark=WindowsDark();
        try{
            var lines=File.ReadAllLines(StyleFile);
            if(lines.Length>=2){tone=lines[0];compact=lines[1]=="icon";}
        }catch(IOException){}catch(UnauthorizedAccessException){}
        var themes=new ToolStripMenuItem("外观");
        string[] modes={"auto","light","dark"};
        string[] labels={"跟随 Windows","浅色","深色"};
        for(int i=0;i<modes.Length;i++){
            string mode=modes[i];
            var choice=new ToolStripMenuItem(labels[i]);
            choice.Click+=(s,e)=>{tone=mode;systemDark=WindowsDark();SaveStyle();};
            themes.DropDownOpening+=(s,e)=>choice.Checked=tone==mode;
            themes.DropDownItems.Add(choice);
        }
        options.Items.Add(themes);
        var small=new ToolStripMenuItem("仅显示图标");
        small.Click+=(s,e)=>{compact=!compact;SaveStyle();};
        options.Opening+=(s,e)=>small.Checked=compact;
        options.Items.Add(small);
    }
    void SaveStyle(){
        try{File.WriteAllLines(StyleFile,new[]{tone,compact?"icon":"label"});}
        catch(IOException){}catch(UnauthorizedAccessException){}
        rendered=false;
        Sync();
    }
    internal void Place(Rectangle area,double scale){
        int w=(int)Math.Round((compact?34:76)*scale),h=(int)Math.Round(34*scale);
        int halo=(int)Math.Round(Halo*scale),pad=(int)Math.Round(14*scale);
        limits=new Rectangle(area.Left+pad-halo,area.Top+pad-halo,Math.Max(1,area.Width-w-2*pad),Math.Max(1,area.Height-h-2*pad));
        var target=new Rectangle(limits.Left+(int)Math.Round(rx*limits.Width),limits.Top+(int)Math.Round(ry*limits.Height),w+2*halo,h+2*halo);
        if(dpiScale!=scale||Size!=target.Size){dpiScale=scale;rendered=false;}
        if(Bounds!=target)Bounds=target;
        if(!rendered)PaintLayer();
    }
    static GraphicsPath Round(float x,float y,float w,float h,float r){
        var p=new GraphicsPath();
        float d=r*2;
        p.AddArc(x,y,d,d,180,90);p.AddArc(x+w-d,y,d,d,270,90);
        p.AddArc(x+w-d,y+h-d,d,d,0,90);p.AddArc(x,y+h-d,d,d,90,90);
        p.CloseFigure();return p;
    }
    static Color Rgb(int v){return Color.FromArgb(255,(v>>16)&255,(v>>8)&255,v&255);}
    static void Book(Graphics g,float cx,float cy,bool dark,bool active){
        var state=g.Save();
        g.TranslateTransform(cx,cy);
        Color ink=Rgb(dark?(active?0xC4B8FF:0xA9AAFF):(active?0x563ADD:0x6054D6));
        using(var edge=new Pen(ink,1.55f))
        using(var tint=new SolidBrush(Color.FromArgb(dark?42:24,ink))){
            edge.LineJoin=LineJoin.Round;edge.StartCap=edge.EndCap=LineCap.Round;
            for(int side=-1;side<=1;side+=2){
                using(var page=new GraphicsPath()){
                    page.AddBezier(0,-4.9f,side*2.5f,-6.6f,side*5.1f,-6.9f,side*8,-6.4f);
                    page.AddLine(side*8,-6.4f,side*8,5.0f);
                    page.AddBezier(side*8,5,side*4.6f,4.7f,side*2.8f,4.9f,0,6.7f);
                    page.CloseFigure();
                    g.FillPath(tint,page);g.DrawPath(edge,page);
                }
            }
        }
        using(var b=new SolidBrush(ink)){
            g.FillPolygon(b,new[]{new PointF(3,-6.4f),new PointF(5.8f,-6.5f),new PointF(5.8f,.3f),
                new PointF(4.4f,-.8f),new PointF(3,.4f)});
        }
        g.Restore(state);
    }
    internal static Bitmap Render(double scale,bool small,bool dark,bool hot,bool down,bool loading){
        int width=small?34:76;
        int halo=(int)Math.Round(Halo*scale);
        int w=(int)Math.Round(width*scale),h=(int)Math.Round(34*scale);
        var bmp=new Bitmap(w+2*halo,h+2*halo,System.Drawing.Imaging.PixelFormat.Format32bppPArgb);
        using(Graphics g=Graphics.FromImage(bmp)){
            g.SmoothingMode=SmoothingMode.AntiAlias;
            g.TextRenderingHint=System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
            g.TranslateTransform(halo,halo);
            g.ScaleTransform(w/(float)width,h/34f);
            float r=small?12f:11f;
            int[] weights={1,1,2,2,3,3,4,4,5,6};
            for(int i=0;i<weights.Length;i++){
                float d=(10-i)*.54f;
                using(var path=Round(-d,1.25f-d,width+2*d,34+2*d,r+d))
                using(var sh=new SolidBrush(Color.FromArgb(weights[i]*(dark?2:1),13,17,39)))g.FillPath(sh,path);
            }
            Color face=Rgb(dark?(down?0x423C62:hot?0x353347:0x29292F):(down?0xE2DEFF:hot?0xF1EFFF:0xFFFFFF));
            Color line=Rgb(dark?(hot?0x78709D:0x48484E):(hot?0xB8AFF5:0xE3E3EB));
            using(var shape=Round(.5f,.5f,width-1,33,r-.5f))
            using(var fill=new SolidBrush(face))
            using(var stroke=new Pen(line,1f)){
                g.FillPath(fill,shape);g.DrawPath(stroke,shape);
            }
            if(down)g.TranslateTransform(0,.65f);
            if(small || !loading)Book(g,small?17:20,17,dark,hot);
            if(!small){
                using(var font=new Font("Microsoft YaHei UI",13.5f,FontStyle.Regular,GraphicsUnit.Pixel))
                using(var fmt=new StringFormat(StringFormat.GenericTypographic){Alignment=StringAlignment.Center,LineAlignment=StringAlignment.Center,FormatFlags=StringFormatFlags.NoWrap})
                using(var brush=new SolidBrush(Rgb(dark?0xF4F3FC:hot?0x45349A:0x242432))){
                    g.DrawString(loading?"打开中…":"回顾",font,brush,loading?new RectangleF(0,0,width,34):new RectangleF(32,0,36,34),fmt);
                }
            }
        }
        return bmp;
    }
    void PaintLayer(){
        if(!IsHandleCreated||IsDisposed)return;
        bool dark=tone=="dark"||(tone=="auto"&&systemDark);
        using(var image=Render(dpiScale,compact,dark,hover,pressed&&!drag,busy)){
            IntPtr dc=CreateCompatibleDC(IntPtr.Zero);
            IntPtr bmp=image.GetHbitmap(Color.FromArgb(0));
            IntPtr old=SelectObject(dc,bmp);
            try{
                Point here=Location,zero=Point.Empty;
                Size size=image.Size;
                var blend=new Blend{opacity=255,format=1};
                rendered=UpdateLayeredWindow(Handle,IntPtr.Zero,ref here,ref size,dc,ref zero,0,ref blend,2);
            }finally{
                SelectObject(dc,old);DeleteObject(bmp);DeleteDC(dc);
            }
        }
    }
    internal bool HasLayer { get{return rendered;} }
    protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);hover=true;PaintLayer();}
    protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);hover=false;PaintLayer();}
    protected override void OnMouseDown(MouseEventArgs e){
        base.OnMouseDown(e);
        if(e.Button==MouseButtons.Left){pressed=true;drag=false;origin=Cursor.Position;offset=e.Location;Capture=true;PaintLayer();}
    }
    protected override void OnMouseMove(MouseEventArgs e){
        base.OnMouseMove(e);
        if(!pressed)return;
        Point p=Cursor.Position;
        if(Math.Abs(origin.X-p.X)+Math.Abs(origin.Y-p.Y)>5)drag=true;
        if(drag)Location=new Point(Math.Min(limits.Right,Math.Max(limits.Left,p.X-offset.X)),
                                   Math.Min(limits.Bottom,Math.Max(limits.Top,p.Y-offset.Y)));
    }
    protected override void OnMouseUp(MouseEventArgs e){
        base.OnMouseUp(e);
        if(e.Button!=MouseButtons.Left||!pressed)return;
        pressed=false;Capture=false;PaintLayer();
        if(drag){
            rx=(Left-limits.Left)/(double)limits.Width;ry=(Top-limits.Top)/(double)limits.Height;Save();
        }else if(ClientRectangle.Contains(e.Location))Launch();
    }
    void Save(){
        try{File.WriteAllLines(SaveFile,new[]{rx.ToString(CultureInfo.InvariantCulture),ry.ToString(CultureInfo.InvariantCulture)});}
        catch(IOException){}catch(UnauthorizedAccessException){}
    }
    internal void Launch(){
        IntPtr h=FindWindow(null,ReaderName);
        if(h!=IntPtr.Zero&&IsWindowVisible(h)){
            if(IsIconic(h))ShowWindow(h,9);
            SetForegroundWindow(h);return;
        }
        if(busy&&DateTime.UtcNow<waitUntil)return;
        if(StartReader(false)==0){
            busy=true;waitUntil=DateTime.UtcNow.AddSeconds(8);PaintLayer();
        }
    }
    static int StartReader(bool smoke){
        foreach(string name in new[]{"msvcp140.dll","msvcp140_1.dll","vcruntime140.dll","vcruntime140_1.dll"}){
            if(!File.Exists(Path.Combine(Environment.SystemDirectory,name)))
                throw new InvalidOperationException("请安装 Microsoft Visual C++ v14 x64 运行库后重试。详见 quickstart.txt。");
        }
        string script=Path.Combine(Root,"src","viewer.pyw");
        var info=new ProcessStartInfo(Path.Combine(Root,"runtime","pythonw.exe"),
            "-B \""+script+"\""+(smoke?" --smoke":"")){WorkingDirectory=Root,UseShellExecute=false};
        foreach(var key in new[]{"QT_PLUGIN_PATH","QT_QPA_PLATFORM_PLUGIN_PATH","QT_QPA_PLATFORM","PYTHONPATH","PYTHONHOME"})
            info.EnvironmentVariables.Remove(key);
        using(var p=Process.Start(info)){
            if(smoke){p.WaitForExit();return p.ExitCode;}
            if(p.WaitForExit(600)&&p.ExitCode!=0)
                throw new InvalidOperationException("请完整解压文件，并检查 Windows x64 运行库。");
        }
        return 0;
    }
    [STAThread] static int Main(string[] args){
        try{
            string mode=args.Length==0?"":args[0];
            if(mode==""||mode=="--smoke")return StartReader(mode=="--smoke");
            if(mode=="--startup"||mode=="--no-startup"){
                using(var key=Microsoft.Win32.Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Run")){
                    if(mode=="--startup")key.SetValue("CodexLighthouse","\""+Application.ExecutablePath+"\" --button");
                    else key.DeleteValue("CodexLighthouse",false);
                }
                MessageBox.Show(mode=="--startup"?"下次登录时会启动悬浮按钮。":"已取消登录时启动。",AppName);
                return 0;
            }
            if(mode=="--stop"){
                System.Threading.EventWaitHandle signal;
                if(System.Threading.EventWaitHandle.TryOpenExisting(StopName,out signal))
                    using(signal){signal.Set();}
                return 0;
            }
            if(mode!="--button")return 2;
            try{SetProcessDpiAwarenessContext(new IntPtr(-4));}catch(EntryPointNotFoundException){SetProcessDPIAware();}
            var home=Environment.GetEnvironmentVariable("CODEX_HOME");
            if(!String.IsNullOrWhiteSpace(home) && (Dir+"\\").StartsWith(
                Path.GetFullPath(home).TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase))return 2;
            Directory.CreateDirectory(Dir);
            bool first;
            using(stop=new System.Threading.EventWaitHandle(false,System.Threading.EventResetMode.ManualReset,StopName,out first)){
                if(!first)return 0;
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                using(var app=new ReviewButton()){app.Run();Application.Run();}
            }
            return 0;
        }catch(Exception ex){
            if(args.Length==0||args[0]!="--smoke")MessageBox.Show(ex.Message,AppName);
            return 1;
        }
    }
}

