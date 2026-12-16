using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Input;
using System.Windows.Media.Imaging;
using System.IO;

// Interface local. Exemplos somente em --preview.
partial class Rejoin : Window {
    const string White="#F3F4FF", Muted="#A1A6BE", Panel="#171A27", Line="#2A2F42", Purple="#AC96FF", Green="#49E1B1", Red="#FF788E";

    static int theme;
    static string[] themes={"Violeta","Azul","Menta","Rosa","Preto","Branco"};
    static string[] accent={"#845AFF","#338BFF","#20C49A","#ED5297","#FFFFFF","#000000"};
    static string[] tint={"#B99DFF","#83BFFF","#5FEEC3","#FF97C7","#FFFFFF","#000000"};
    static Brush Raw(string c){return (Brush)new BrushConverter().ConvertFromString(c);}
    static Brush B(string c){
        if(c=="Transparent")return Brushes.Transparent;bool light=theme==5,mono=theme>=4;
        switch(c){
            case "#INK": return Raw(Ink());
            case "#7751EF":case "#754DEF":case "#9879FF":case "#997CFF":return Raw(accent[theme]);
            case "#916CFF":return Raw(theme==5?"#333333":theme==4?"#DDDDDD":tint[theme]);
            case Purple:case "#6752AA":return Raw(tint[theme]);
            case "#211E38":case "#2A2347":case "#31294E":return Raw(light?"#EAEAEA":mono?"#292929":"#30"+accent[theme].Substring(1));
            case "#0E101A":return Raw(light?"#F4F4F4":mono?"#000000":"#0C0D13");
            case Panel:return Raw(light?"#FFFFFF":mono?"#101010":"#171820");
            case White:return Raw(light?"#000000":"#FFFFFF");
            case Muted:return Raw(light?"#565656":mono?"#BABABA":"#A5A6B8");
            case Line:case "#363C52":return Raw(light?"#DADADA":mono?"#343434":"#2C2D39");
            case "#34394F":return Raw(light?"#DBDBDB":mono?"#404040":c);
            case "#101320":case "#222637":case "#24283A":return Raw(light?"#EEEEEE":mono?"#222222":"#232430");
            default:return Raw(mono?(light?"#111111":"#EFEFEF"):c);
        }
    }
    static TextBlock Text(string s,double size=14,string color=White,bool bold=false){
        return new TextBlock {Text=s,FontSize=size,Foreground=B(color),FontWeight=bold?FontWeights.SemiBold:FontWeights.Normal,VerticalAlignment=VerticalAlignment.Center,TextTrimming=TextTrimming.CharacterEllipsis};
    }
    static TextBlock Glyph(int code,string color=Purple,double size=17){
        var t=Text(((char)code).ToString(),size,color);t.FontFamily=new FontFamily("Segoe MDL2 Assets");return t;
    }
    static StackPanel Stack(bool horizontal,params UIElement[] children){
        var p=new StackPanel{Orientation=horizontal?Orientation.Horizontal:Orientation.Vertical};
        foreach(var c in children)p.Children.Add(c);return p;
    }
    static T Space<T>(T e,double l=0,double t=0,double r=0,double b=0) where T:FrameworkElement{
        e.Margin=new Thickness(l,t,r,b);return e;
    }
    static Border Box(UIElement child,string bg=Panel,double pad=0,double radius=12,string edge=Line){
        return new Border{Child=child,Background=B(bg),CornerRadius=new CornerRadius(radius),BorderBrush=B(edge),BorderThickness=new Thickness(1),Padding=new Thickness(pad)};
    }
    static Grid Row(string widths,params UIElement[] items){
        var g=new Grid();int i=0;
        foreach(string w in widths.Split(' ')){
            g.ColumnDefinitions.Add(new ColumnDefinition{Width=(GridLength)new GridLengthConverter().ConvertFromInvariantString(w)});
            Grid.SetColumn(items[i],i);g.Children.Add(items[i++]);
        }return g;
    }
    static Button Btn(string label,Action click,bool primary=false,int glyph=0){
        var content=Stack(true);
        if(glyph!=0)content.Children.Add(Space(Glyph(glyph,primary?"#INK":Muted,15),0,0,8));
        content.Children.Add(Text(label,13,primary?"#INK":White,true));
        var frame=Box(content,primary?"#7751EF":"#222637",0,8,primary?"#9879FF":"#363C52");
        frame.Padding=new Thickness(13,9,13,9);
        var btn=new Button{Content=frame,Cursor=Cursors.Hand,HorizontalContentAlignment=HorizontalAlignment.Stretch};
        var root=new FrameworkElementFactory(typeof(ContentPresenter));
        btn.Template=new ControlTemplate(typeof(Button)){VisualTree=root};
        btn.MouseEnter+=(s,e)=>frame.Background=B(primary?"#916CFF":"#34394F");
        btn.MouseLeave+=(s,e)=>frame.Background=B(primary?"#7751EF":"#222637");
        btn.Click+=(s,e)=>click();return btn;
    }
    class Account {
        public string Name,Place="",Instance="";public int State{get{return Place==""?1:JoinUrl(Place,Instance)!=null?0:2;}}
        public string User="",Game="Jogo não definido",Universe="",Country="—";
        public BitmapImage Face,Cover;public bool Fav;public int Version;

        public Account(string name,int state){Name=name;if(preview)Place=state==0?"2753915549":state==2?"0":"";}
    }
    List<Account> accounts=new List<Account>{
        new Account("daniel_03",1),new Account("sky_002",0),new Account("orbit_9",2),
        new Account("luna_17",0),new Account("nova_21",1),new Account("pixel_08",2)};
    string[] states={"Pronto","Sem destino","ID inválido"};
    string[] colors={Green,"#FFBF68",Red};
    string[] tabs={"Contas","Diagnóstico","Atividade","Atualizações","Configurações","Sobre"};
    int[] icons={0xE716,0xE9D9,0xE81C,0xE895,0xE713,0xE946};
    List<string> events=new List<string>{"Painel local iniciado"};
    Account selected;
    StackPanel nav=Stack(false),list=Stack(false);
    ContentControl page=new ContentControl{HorizontalContentAlignment=HorizontalAlignment.Stretch,VerticalContentAlignment=VerticalAlignment.Stretch};
    Border details=Box(null,Panel,18);
    Grid metrics;
    TextBox search;
    int filter=-1;
    bool compact=false;
    static TextBox Field(string value){
        return new TextBox{Text=value,Foreground=B(White),Background=B("#101320"),CaretBrush=B(White),BorderBrush=B(Line),Padding=new Thickness(9,7,9,7),FontSize=14,VerticalContentAlignment=VerticalAlignment.Center};
    }
    Rejoin(){
        Title="SK Rejoin 0.15.7";Width=1220;Height=786;MinWidth=1020;MinHeight=650;
        WindowStartupLocation=WindowStartupLocation.CenterScreen;Background=B("#0E101A");FontFamily=new FontFamily("Segoe UI");
        UseLayoutRounding=true;TextOptions.SetTextFormattingMode(this,TextFormattingMode.Display);
        LoadVisual();if(!preview){LoadLocal();LoadHistory();}selected=accounts.FirstOrDefault();if(preview)
        for(int i=0;i<accounts.Count;i++){
            var a=accounts[i];a.Country=new[]{"BR","US","DE","JP","BR","FR"}[i];
            a.Game=new[]{"Sky Park","Neon City","Orbit","Moon Valley","Sky Park","Pixel Run"}[i];
        }
        WindowStyle=WindowStyle.None;
        System.Windows.Shell.WindowChrome.SetWindowChrome(this,new System.Windows.Shell.WindowChrome{CaptionHeight=0,GlassFrameThickness=new Thickness(0),ResizeBorderThickness=new Thickness(5),CornerRadius=new CornerRadius(0),UseAeroCaptionButtons=false});
        StateChanged+=(s,e)=>Adjust();PreviewKeyDown+=Keys;
        if(!preview){ContentRendered+=StartupReady;Closing+=(s,e)=>Persist();Loaded+=(s,e)=>{silentStart=Environment.GetCommandLineArgs().Contains("--tray");TraySetup();Splash();foreach(var a in accounts.Where(x=>Id(x.User)||Id(x.Universe)))LoadImages(a);};Init();}

        Build(0);
    }
    int active;
    TextBlock heading;
    void Build(int index){
        Background=B("#0E101A");
        nav=Stack(false);page=new ContentControl{HorizontalContentAlignment=HorizontalAlignment.Stretch,VerticalContentAlignment=VerticalAlignment.Stretch};
        var rail=new DockPanel();
        var logo=Logo();
        var brand=Stack(true,logo,Space(Text("SK Rejoin",21,White,true),10));
        var top=Stack(false,brand,Space(Text("MENU",11,Muted,true),9,40,0,14));
        DockPanel.SetDock(top,Dock.Top);rail.Children.Add(top);
        var dots=Stack(true);
        for(int n=0;n<themes.Length;n++){
            int id=n;
            var dot=Box(null,Panel,0,14,Line);dot.Width=dot.Height=23;
            dot.Background=Raw(n==4?"#000000":n==5?"#FFFFFF":accent[n]);dot.BorderBrush=Raw("#808080");dot.Cursor=Cursors.Hand;dot.ToolTip=themes[n];
            if(theme==n){var tick=Glyph(0xE73E,"#INK",12);if(n>=4)tick.Foreground=Raw(accent[n]);tick.HorizontalAlignment=HorizontalAlignment.Center;dot.Child=tick;}
            dot.MouseLeftButtonUp+=(sender,e)=>{int f=filter;string q=search.Text;theme=id;Build(active);if(active==0){filter=f;search.Text=q;Refresh();}};
            dots.Children.Add(Space(dot,0,0,5));
        }
        var bottom=Stack(false,Text("TEMA  /  "+themes[theme].ToUpper(),11,Muted,true),Space(dots,0,12,0,23),Text("SK Rejoin • 0.15.7",12,Muted));
        DockPanel.SetDock(bottom,Dock.Bottom);rail.Children.Add(bottom);rail.Children.Add(nav);
        var layout=new DockPanel();heading=Text("",28,White,true);
        var head=Row("* Auto Auto",Stack(false,heading,Space(Text("SK Rejoin   /   Espaço local",12,Muted),0,3)),Space(Btn("Login no Roblox",Login,false,0xE77B),0,0,10),Btn("Adicionar perfil",Add,true,0xE710));
        DockPanel.SetDock(head,Dock.Top);layout.Children.Add(Space(head,0,0,0,24));layout.Children.Add(page);
        Frame(Row("207 *",Box(Space(rail,17,26,15,24),Panel,0,0,Panel),Space(layout,24,23,24,23)));Open(index);Save();
    }
    void Open(int index){
        measuring=false;Fade(page,.35,1,180);active=index;heading.Text=index==0?"Meus perfis":tabs[index];
        nav.Children.Clear();
        for(int i=0;i<tabs.Length;i++){
            int id=i;var fg=index==i?Purple:Muted;
            var item=Box(Stack(true,Space(Glyph(icons[i],fg,18),0,0,13),Text(tabs[i],14,fg,true)),index==i?"#211E38":Panel,12,10,Panel);
            item.Cursor=Cursors.Hand;item.MouseLeftButtonUp+=(sender,e)=>Open(id);
            item.MouseEnter+=(sender,e)=>item.Background=B("#24283A");
            item.MouseLeave+=(sender,e)=>item.Background=B(index==id?"#211E38":Panel);
            nav.Children.Add(Space(item,0,0,0,5));
        }
        page.Content=null;
        if(index!=0){
            var body=Stack(false);
            Action<string> line=s=>body.Children.Add(Space(Text(s,15,Muted),0,18));
            if(index==1){foreach(string part in Summary().Split('\n'))line(part);Charts(body);}if(index==1)foreach(var a in accounts)line(a.Name+"     /     "+states[a.State]+"     •     "+Reason(a));
            if(index==2)Activity(body);
            if(index==3){line("Versão instalada   •   "+VersionLabel);UpdatePanel(body);body.Children.Add(Space(Btn("Ver versão mais recente no GitHub",Releases,true),0,14));line("0.15.7   •   Retorno automático opcional, bandeja e atualizações assinadas");line("Perfis salvos neste computador • links abertos no navegador");}
            if(index==4){
                var check=new CheckBox{Content="Usar linhas compactas na lista de contas",IsChecked=compact,Foreground=B(White),FontSize=15};
                check.Click+=(s,e)=>{compact=check.IsChecked==true;Save();};body.Children.Add(Space(check,0,22));Settings(body);
            }
            if(index==5){line("SK Rejoin   •   Interface nativa para Windows em C# e WPF.");line("Perfis locais. O Roblox usa a conta ativa no navegador.");}
            page.Content=Box(new ScrollViewer{Content=body,VerticalScrollBarVisibility=ScrollBarVisibility.Auto},Panel,25);return;
        }
        list=Stack(false);details=Box(null,Panel,17);filter=-1;
        var home=new DockPanel();metrics=new Grid();DockPanel.SetDock(metrics,Dock.Top);home.Children.Add(Space(metrics,0,0,0,16));
        var table=new DockPanel();
        search=Field("");search.ToolTip="Pesquisar pelo nome";search.TextChanged+=(s,e)=>Refresh();
        countLabel=Text("Perfis",16,White,true);var bar=Row("* Auto Auto 115",countLabel,Btn(compact?"Grade":"Compacto",Toggle),Space(Text("Buscar",13,Muted),9,0,8),search);
        DockPanel.SetDock(bar,Dock.Top);table.Children.Add(Space(bar,16,14,16,13));
        table.Children.Add(new ScrollViewer{Content=list,VerticalScrollBarVisibility=ScrollBarVisibility.Auto});
        home.Children.Add(Row("* 264",Space(Box(table,Panel,0,16),0,0,16),details));page.Content=home;Refresh();
    }
    string Reason(Account a){return a.State==0?"Destino configurado":a.State==1?"Informe o Place ID":"Revise o Place ID e o servidor";}
    Border Metric(int id,string title,int glyph,string color){
        int count=accounts.Count(a=>id<0||a.State==id);

        var tile=Box(Row("Auto * Auto",Space(Glyph(glyph,color,18),0,0,9),Text(title,13,Muted,true),Text(count.ToString("00"),23,White,true)),id==filter?"#211E38":Panel,12,13,id==filter?Purple:Line);
        tile.Cursor=Cursors.Hand;tile.MouseLeftButtonUp+=(s,e)=>{filter=id;Refresh();};return tile;
    }
    void Refresh(){
        metrics.Children.Clear();
        metrics.Children.Add(Row("* * * *",Space(Metric(-1,"Todos",0xE716,Purple),0,0,10),Space(Metric(0,"Prontos",0xE73E,Green),0,0,10),Space(Metric(1,"Sem destino",0xE823,colors[1]),0,0,10),Metric(2,"ID inválido",0xE783,Red)));
        list.Children.Clear();
        var visible=accounts.OrderByDescending(a=>a.Fav).Where(a=>(filter<0||a.State==filter)&&a.Name.IndexOf(search.Text.Trim(),StringComparison.OrdinalIgnoreCase)>=0).ToList();
        if(!visible.Contains(selected))selected=visible.FirstOrDefault();

        showing=visible;countLabel.Text=picked.Count==0?"Perfis":picked.Count+" marcados";
        var cards=new System.Windows.Controls.Primitives.UniformGrid{Columns=compact?1:2,Margin=new Thickness(10,2,10,10)};
        cards.SizeChanged+=(s,e)=>cards.Columns=compact||cards.ActualWidth<488?1:cards.ActualWidth>=850?3:2;
        list.Children.Add(cards);
        foreach(var a in visible)cards.Children.Add(Space(Card(a),5,5,5,5));
        if(selected==null){details.Child=watched!=null?(UIElement)Btn("Cancelar retorno",()=>StopWatchGame("Retorno cancelado")):Text("Nenhum perfil selecionado",14,Muted);list.Children.Add(Space(Text("Nenhum perfil encontrado.",14,Muted),16,18));return;}
        var current=selected;
        var place=Field(current.Place);place.MaxLength=18;
        place.TextChanged+=(s,e)=>{if(current.Place!=place.Text.Trim())current.Instance="";current.Place=place.Text.Trim();};
        place.LostFocus+=(s,e)=>Persist();
        place.KeyDown+=(s,e)=>{if(e.Key==Key.Enter){Persist();Refresh();}};
        watchText=Text(WatchLabel(),12,Muted);
        var info=Stack(false,Profile(current),
            Space(Text("●  "+states[current.State],13,colors[current.State]),0,4,0,4),Row("* Auto",Text("Place ID",13,Muted),Btn("Recentes",()=>RecentMenu(current,place))),Space(place,0,6,0,12),
            Btn("Reconectar agora",()=>Join(current),true,0xE895),
            Space(Btn(watched==null?"Ativar retorno automático":"Cancelar retorno",()=>Arm(current)),0,7),
            Space(watchText,0,5,0,5),

            Row("* *",Space(Btn("Jogo",()=>Visit(current,true),false,0xE768),0,0,3),Space(Btn("Perfil",()=>Visit(current,false),false,0xE77B),3)),

            Space(Btn("Editar perfil e servidor",()=>Edit(current)),0,7),Space(Text("Usa a conta ativa no navegador",12,Muted),0,10),Space(Btn("Remover da lista",()=>Remove(current),false,0xE74D),0,7));
        details.Child=new ScrollViewer{Content=info,VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
    }

    Border Profile(Account a){
        var art=new Grid{Height=69,ClipToBounds=true};
        for(int i=0;i<15;i++){
            var ring=new System.Windows.Shapes.Ellipse{Width=115+i*9,Height=115+i*9,Stroke=B(Purple),StrokeThickness=1.4,Opacity=.38,HorizontalAlignment=HorizontalAlignment.Right,VerticalAlignment=VerticalAlignment.Top,Margin=new Thickness(0,-83+i*3,-72-i*2,0)};
            art.Children.Add(ring);
        }
        var title=Stack(false,Text("PERFIL SELECIONADO",10,Purple,true),Space(Text(a.Name,21,White,true),0,4));
        title.VerticalAlignment=VerticalAlignment.Bottom;art.Children.Add(Space(title,13,0,8,12));
        return Box(art,"#211E38",0,13,Line);
    }
    void Remove(Account a){
        if(MessageBox.Show(this,"Remover "+a.Name+" da lista local?","SK Rejoin",MessageBoxButton.YesNo)==MessageBoxResult.Yes){
            Forget(a);}
    }
    void Add(){
        var win=new Window{Owner=this,Title="Adicionar perfil local",Background=B(Panel),Width=360,Height=225,WindowStartupLocation=WindowStartupLocation.CenterOwner,ResizeMode=ResizeMode.NoResize};
        var name=Field("");name.MaxLength=24;
        win.Content=Space(Stack(false,Text("Apelido local",16,White,true),Space(name,0,10,0,15),Btn("Adicionar perfil",()=>{
            string n=name.Text.Trim();
            if(n.Length==0||accounts.Any(a=>String.Equals(a.Name,n,StringComparison.OrdinalIgnoreCase))){MessageBox.Show(win,"Escolha um apelido único.");return;}
            selected=new Account(n,1);accounts.Insert(0,selected);Persist();Log(n+"   •   Perfil adicionado");win.Close();Open(0);Toast("Perfil adicionado");
        },true)),20,20,20,20);win.ShowDialog();
    }
    [STAThread] static void Main(string[] args){
        AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>new System.Reflection.AssemblyName(e.Name).Name=="BouncyCastle.Cryptography"?System.Reflection.Assembly.Load(Resource("crypto")):null;
        preview=args.Length==1&&args[0]=="--preview";var app=new Application();if(args.Length==1&&args[0]=="--test"){try{TestLocal();}catch(Exception ex){File.WriteAllText("test-error.txt",ex.ToString());Environment.ExitCode=1;}return;}
        if(args.Length==1 && args[0]=="--smoke"){folder=Path.Combine(Environment.CurrentDirectory,"SK-"+Guid.NewGuid());dataFile=Path.Combine(folder,"profiles.json");Pref=Path.Combine(folder,"visual.txt");}bool first=true;using(var gate=new System.Threading.Mutex(true,(preview || (args.Length==1 && args[0]=="--smoke"))?null:@"Local\SKRejoinVisual03",out first)){if(!first){MessageBox.Show("O SK Rejoin já está aberto.");return;} Rejoin window;
        try{window=new Rejoin();}catch(InvalidDataException){MessageBox.Show("Não foi possível ler os perfis. Arquivos preservados em "+folder);Environment.ExitCode=1;return;}
        if(args.Length==1&&args[0]=="--preview"){
            for(theme=0;theme<themes.Length;theme++){window.Build(0);
            var view=(FrameworkElement)window.Content;
            var size=new Size(1200,748);view.Measure(size);view.Arrange(new Rect(size));view.UpdateLayout();
            var bmp=new RenderTargetBitmap(1200,748,96,96,PixelFormats.Pbgra32);
            var bg=new DrawingVisual();using(var dc=bg.RenderOpen())dc.DrawRectangle(window.Background,null,new Rect(size));bmp.Render(bg);bmp.Render(view);
            var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bmp));using(var file=File.Create("SK-"+themes[theme]+".png"))png.Save(file);
            for(int i=1;i<window.tabs.Length;i++)window.Open(i);window.Open(0);}theme=0;window.compact=true;window.Build(0);window.surface.Measure(new Size(1020,650));window.surface.Arrange(new Rect(0,0,1020,650));window.surface.UpdateLayout();window.Custom("#12DEAB");window.Build(4);return;
        }
        if(args.Length==1 && args[0]=="--smoke"){window.Opacity=0;window.ShowInTaskbar=false;window.ContentRendered+=(s,e)=>window.Close();}app.Run(window);}
    }
}
