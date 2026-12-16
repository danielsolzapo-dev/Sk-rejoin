using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Input;
using System.Windows.Threading;
using System.IO;
using System.Net;
using System.Diagnostics;
using System.Web.Script.Serialization;

partial class Rejoin {
    static bool preview;
    static string custom="";
    static string Ink(){
        Color c=((SolidColorBrush)Raw(accent[theme])).Color;
        return .299*c.R+.587*c.G+.114*c.B>151?"#000000":"#FFFFFF";
    }
    static string Pref=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"RejoinDesk","Visual03","visual.txt");
    void Save(){
        if(preview)return;
        try{Directory.CreateDirectory(Path.GetDirectoryName(Pref));File.WriteAllLines(Pref,new[]{theme.ToString(),compact.ToString(),custom,toTray.ToString()});}
        catch{Toast("Não foi possível salvar o tema.");}
    }
    static bool Valid(string h){return System.Text.RegularExpressions.Regex.IsMatch(h,"^#[0-9a-fA-F]{6}$");}
    void LoadVisual(){
        if(preview)return;
        try{var p=File.ReadAllLines(Pref);int n=int.Parse(p[0]);if(n>=0&&n<6)theme=n;compact=p[1]=="True";toTray=p.Length>3 && p[3]=="True";if(Valid(p[2])){Custom(p[2]);theme=n;}}catch{}
    }
    void Custom(string h){
        theme=0;custom=h;accent[0]=h;tint[0]=Ink()=="#FFFFFF"?"#DACFFF":h;themes[0]="Personalizado";
    }
    void Settings(StackPanel panel){Preferences(panel);
        panel.Children.Add(Space(Text("Ctrl + L   Login no navegador      Ctrl + R   Reconectar perfil em foco",14,Muted),0,18));
        var hex=Field(accent[theme]);hex.MaxLength=7;
        var sample=Box(null,Panel,0,9);sample.Width=40;sample.Background=Raw(hex.Text);
        hex.TextChanged+=(s,e)=>{if(Valid(hex.Text))sample.Background=Raw(hex.Text);};
        panel.Children.Add(Space(Text("Cor de destaque   •   #RRGGBB",14,Muted),0,26,0,10));
        panel.Children.Add(Stack(true,sample,Space(hex,10,0,10),Btn("Aplicar",()=>{
            if(!Valid(hex.Text)){Toast("Exemplo de cor válida: #845AFF");return;}
            Custom(hex.Text);Build(4);Toast("Cor salva");},true),Space(Btn("Restaurar violeta",()=>{
            theme=0;custom="";accent[0]="#845AFF";tint[0]="#B99DFF";themes[0]="Violeta";Build(4);}),9)));
        panel.Children.Add(Space(Text("Ctrl + N   Adicionar      Ctrl + F   Buscar      Ctrl + G   Alternar modo",14,Muted),0,26));
        panel.Children.Add(Space(Text("Ctrl + clique   Multisseleção      Ctrl + A   Selecionar visíveis      Esc   Limpar",14,Muted),0,10));
    }
    static void Fade(UIElement e,double from,double to,int ms){
        if(!preview)e.BeginAnimation(UIElement.OpacityProperty,new DoubleAnimation(from,to,TimeSpan.FromMilliseconds(ms)));
    }
    Grid surface;
    void Toast(string message){
        if(preview||surface==null)return;
        var host=surface;var note=Box(Text(message,14,White,true),"#24283A",15,12,Purple);
        note.HorizontalAlignment=HorizontalAlignment.Right;note.VerticalAlignment=VerticalAlignment.Bottom;
        host.Children.Add(Space(note,0,0,24,24));Fade(note,0,1,170);
        var timer=new DispatcherTimer{Interval=TimeSpan.FromSeconds(2.3)};
        timer.Tick+=(s,e)=>{timer.Stop();host.Children.Remove(note);};timer.Start();
    }
    static Border Logo(){
        var shape=new System.Windows.Shapes.Path{Data=Geometry.Parse("M12,1 L24,1 14,11 2,11 Z M12,23 L0,23 10,13 22,13 Z"),Fill=B("#INK"),Width=24,Height=24};
        return Box(shape,"#7751EF",8,13,"#7751EF");
    }
    void Maximize(){WindowState=WindowState==WindowState.Maximized?WindowState.Normal:WindowState.Maximized;}
    Border Tool(int code,string tip,Action action){
        var b=Box(Glyph(code,Muted,14),"Transparent",7,7,"Transparent");b.ToolTip=tip;b.Cursor=Cursors.Hand;
        b.MouseEnter+=(s,e)=>b.Background=B("#34394F");b.MouseLeave+=(s,e)=>b.Background=Brushes.Transparent;
        b.MouseLeftButtonDown+=(s,e)=>e.Handled=true;
        b.MouseLeftButtonUp+=(s,e)=>{e.Handled=true;action();};return b;
    }
    void Frame(Grid content){
        var title=Row("* Auto Auto Auto",Space(Text("SK   /   REJOIN                                      VERSÃO 0.15.7",10,Muted,true),18),
            Tool(0xE921,"Minimizar",()=>WindowState=WindowState.Minimized),Tool(0xE922,"Maximizar ou restaurar",Maximize),Tool(0xE8BB,"Fechar",Close));
        title.Background=B(Panel);title.MouseLeftButtonDown+=(s,e)=>{if(e.ClickCount==2)Maximize();else DragMove();};
        var dock=new DockPanel();DockPanel.SetDock(title,Dock.Top);dock.Children.Add(title);dock.Children.Add(content);
        surface=new Grid();surface.Children.Add(dock);Content=surface;Fade(content,.55,1,220);
        Adjust();
    }
    void Adjust(){if(surface!=null)surface.Margin=new Thickness(WindowState==WindowState.Maximized?8:0);}
    void Splash(){
        var host=surface;var l=Logo();l.HorizontalAlignment=HorizontalAlignment.Center;
        var body=Stack(false,l,Space(Text("SK Rejoin",30,White,true),0,12));body.HorizontalAlignment=HorizontalAlignment.Center;body.VerticalAlignment=VerticalAlignment.Center;
        var cover=Box(body,"#0E101A",0,0,"#0E101A");host.Children.Add(cover);Fade(body,0,1,380);
        var t=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(620)};
        t.Tick+=(s,e)=>{if(t.Interval.TotalMilliseconds>500){Fade(cover,1,0,270);t.Interval=TimeSpan.FromMilliseconds(300);}else{t.Stop();host.Children.Remove(cover);}};t.Start();
    }
    HashSet<Account> picked=new HashSet<Account>();
    List<Account> showing=new List<Account>();
    TextBlock countLabel;
    void Toggle(){compact=!compact;Save();Open(0);Toast(compact?"Modo compacto":"Modo grade");}
    void Keys(object sender,KeyEventArgs e){
        if(e.Key==Key.Escape){picked.Clear();if(active==0)Refresh();return;}
        if(e.Key==Key.F5){if(active==0)Refresh();else Open(active);e.Handled=true;return;}
        if(e.Key==Key.Delete && active==0 && selected!=null && !(Keyboard.FocusedElement is TextBox)){if(!e.IsRepeat)Remove(selected);e.Handled=true;return;}
        if(Keyboard.Modifiers!=ModifierKeys.Control)return;
        switch(e.Key){
            case Key.N:Add();break;
            case Key.K:Palette();break;
            case Key.OemComma:Open(4);break;
            case Key.Enter:if(!e.IsRepeat && active==0 && selected!=null)Visit(selected,true);break;
            case Key.Z:if(Keyboard.FocusedElement is TextBox)return;Undo();break;
            case Key.R:if(!e.IsRepeat && active==0)Join(selected);break;
            case Key.L:if(!e.IsRepeat)Login();break;
            case Key.G:Toggle();break;
            case Key.F:if(active!=0)Open(0);search.Focus();search.SelectAll();break;
            case Key.A:if(active!=0||Keyboard.FocusedElement is TextBox)return;picked=new HashSet<Account>(showing);Refresh();break;
            default:return;
        }e.Handled=true;
    }
    void MenuFor(Account a,Border owner){
        var menu=new ContextMenu{PlacementTarget=owner};
        Action<string,Action> option=(label,fn)=>{var i=new MenuItem{Header=label};i.Click+=(s,e)=>fn();menu.Items.Add(i);};
        option(picked.Contains(a)?"Desmarcar":"Selecionar",()=>{if(!picked.Add(a))picked.Remove(a);Refresh();});
        option(a.Fav?"Desfavoritar":"Favoritar",()=>{a.Fav=!a.Fav;Persist();Refresh();Toast("Favoritos atualizados");});
        if(picked.Count>0)option("Favoritar seleção ("+picked.Count+")",()=>{foreach(var x in picked)x.Fav=true;Persist();picked.Clear();Refresh();});
        option("Mover para cima",()=>MoveCard(a,-1));option("Mover para baixo",()=>MoveCard(a,1));
        option("Editar perfil e servidor",()=>Edit(a));option("Remover",()=>Remove(a));menu.IsOpen=true;
    }
    void MoveCard(Account a,int delta){
        int n=showing.IndexOf(a)+delta;if(n<0||n>=showing.Count||a.Fav!=showing[n].Fav){Toast("Limite deste grupo");return;}
        int x=accounts.IndexOf(a),y=accounts.IndexOf(showing[n]);accounts[x]=accounts[y];accounts[y]=a;Persist();Refresh();
    }
    void Edit(Account a){
        var w=new Window{Owner=this,Title="Dados do cartão",Background=B(Panel),Width=430,Height=565,WindowStartupLocation=WindowStartupLocation.CenterOwner,ResizeMode=ResizeMode.NoResize};
        TextBox id=Field(a.User),game=Field(a.Game),universe=Field(a.Universe),server=Field(a.Instance);
        var country=new ComboBox{ItemsSource=new[]{"BR","US","DE","FR","JP","—"},SelectedItem=a.Country};
        w.Content=Space(Stack(false,Text("ID público do usuário Roblox"),Space(id,0,6,0,12),Text("Nome do jogo"),Space(game,0,6,0,12),
            Text("Universe ID do jogo (opcional)"),Space(universe,0,6,0,12),Text("País do servidor (manual)"),Space(country,0,6,0,15),
            Text("Job ID do servidor público (opcional)"),Space(server,0,6,0,8),
            Text("Deixe vazio para entrar em um servidor disponível.",12,Muted),
            Text("As imagens usam IDs públicos no Roblox.",12,Muted),Space(Btn("Salvar e carregar imagens",()=>{
                foreach(var f in new[]{id,universe})if(f.Text!=""&&!System.Text.RegularExpressions.Regex.IsMatch(f.Text,"^[1-9][0-9]{0,17}$")){MessageBox.Show(w,"Use apenas IDs numéricos.");return;}
                string instance=server.Text.Trim();
                if(instance!=""&&!ValidInstance(instance)){MessageBox.Show(w,"Use um Job ID válido ou deixe em branco.");return;}
                a.Instance=instance;
                a.User=id.Text;a.Game=game.Text;a.Universe=universe.Text;a.Country=(string)country.SelectedItem;a.Face=a.Cover=null;Persist();w.Close();Refresh();LoadImages(a);
            },true),0,14)),20,20,20,20);w.ShowDialog();
    }
    static BitmapImage Fetch(string id,bool user){
        if(id=="")return null;
        using(var web=new WebClient()){
            string path=user?"users/avatar-headshot?userIds=":"games/icons?universeIds=";
            string json=web.DownloadString("https://thumbnails.roblox.com/v1/"+path+id+"&size=150x150&format=Png&isCircular=false");
            var obj=new JavaScriptSerializer().DeserializeObject(json) as Dictionary<string,object>;
            var item=(Dictionary<string,object>)((object[])obj["data"])[0];
            var uri=new Uri((string)item["imageUrl"]);if(uri.Scheme!="https"||!uri.Host.EndsWith(".rbxcdn.com"))return null;
            using(var data=new MemoryStream(web.DownloadData(uri))){
                var img=new BitmapImage();img.BeginInit();img.CacheOption=BitmapCacheOption.OnLoad;img.StreamSource=data;img.EndInit();img.Freeze();return img;}
        }
    }
    async void LoadImages(Account a){
        int version=++a.Version;
        foreach(bool user in new[]{true,false}){
            string id=user?a.User:a.Universe;if(id=="")continue;
            try{var img=await System.Threading.Tasks.Task.Run(()=>Fetch(id,user));if(version!=a.Version)return;
                if(user)a.Face=img;else a.Cover=img;if(active==0)Refresh();}
            catch{Toast(user?"Avatar indisponível":"Imagem do jogo indisponível");}
        }
    }
    static FrameworkElement Flag(string code){
        string svg="M0 0H22V14H0Z";
        var c=new Canvas{Width=22,Height=14,Background=Brushes.White,ToolTip=code};
        Action<string,string> draw=(d,col)=>c.Children.Add(new System.Windows.Shapes.Path{Data=Geometry.Parse(d),Fill=Raw(col)});
        if(code=="BR"){draw(svg,"#169552");draw("M2 7L11 1 20 7 11 13Z","#FFDA42");draw("M8 7A3 3 0 1 1 14 7A3 3 0 1 1 8 7","#234688");}
        if(code=="US"){for(int i=0;i<14;i+=2)draw("M0 "+i+"h22v1h-22Z","#D44754");draw("M0 0H10V8H0Z","#284587");}
        if(code=="FR"){draw("M0 0H7V14H0Z","#234688");draw("M15 0H22V14H15Z","#DC304D");}
        if(code=="JP")draw("M7 7A4 4 0 1 1 15 7A4 4 0 1 1 7 7","#D32E4A");
        if(code=="DE"){draw(svg,"#FFCE00");draw("M0 0H22V10H0Z","#DA3030");draw("M0 0H22V5H0Z","#101010");}
        if(code=="—")return Text("—",12,Muted);return c;
    }
    Border Card(Account a){
        bool focus=selected==a||picked.Contains(a);
        var initials=Text(a.Name.Substring(0,Math.Min(2,a.Name.Length)).ToUpper(),14,Purple,true);
        initials.HorizontalAlignment=HorizontalAlignment.Center;
        var avatar=Box(initials,"#24283A",0,23,colors[a.State]);avatar.BorderThickness=new Thickness(2);avatar.Width=avatar.Height=42;
        if(a.Face!=null){avatar.Child=null;avatar.Background=new ImageBrush(a.Face);}
        Border more=null;more=Tool(0xE712,"Ações",()=>MenuFor(a,more));
        var name=Stack(false,Text((a.Fav?"★  ":"")+(picked.Contains(a)?"✓  ":"")+a.Name,14,White,true),Text(states[a.State],12,colors[a.State]));
        var cover=Box(Glyph(0xE7FC,Purple,14),"#31294E",4,6,"#31294E");cover.Width=cover.Height=24;
        if(a.Cover!=null){cover.Child=null;cover.Background=new ImageBrush(a.Cover);}
        var time=Text(a.Country,11,Muted);
        var game=Row("30 * Auto Auto",cover,Text(a.Game,12,Muted),Space(Flag(a.Country),4,0,8),time);
        var row=compact?(FrameworkElement)Row("Auto * 1.15* Auto",avatar,Space(name,10),game,more):Stack(false,Row("Auto * Auto",avatar,Space(name,10),more),Space(game,0,13));
        var item=Box(row,focus?"#2A2347":"#101320",compact?7:12,14,focus?"#6752AA":Line);
        item.Cursor=Cursors.Hand;item.ToolTip="Ctrl + clique para selecionar vários • País manual";
        item.MouseEnter+=(s,e)=>{item.BorderBrush=B(Purple);item.Effect=new System.Windows.Media.Effects.DropShadowEffect{BlurRadius=10,ShadowDepth=2,Opacity=.22};Fade(item,.82,1,140);};
        item.MouseLeave+=(s,e)=>{item.BorderBrush=B(focus?"#6752AA":Line);item.Effect=null;};
        item.MouseLeftButtonUp+=(s,e)=>{if(Keyboard.Modifiers==ModifierKeys.Control){if(!picked.Add(a))picked.Remove(a);}else{picked.Clear();selected=a;}Refresh();};
        item.MouseLeftButtonDown+=(s,e)=>{if(e.ClickCount==2){e.Handled=true;Edit(a);}};item.MouseRightButtonUp+=(s,e)=>MenuFor(a,more);return item;
    }
    List<double> cpu=new List<double>(),ram=new List<double>();
    Canvas graph,mem;TextBlock status,webTime;
    Process proc=Process.GetCurrentProcess();
    TimeSpan last;DateTime lastAt;
    bool measuring,busy;int interval;
    void Init(){
        ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
        last=proc.TotalProcessorTime;lastAt=DateTime.UtcNow;
        var timer=new DispatcherTimer{Interval=TimeSpan.FromSeconds(1)};
        timer.Tick+=(s,e)=>{

            if(watched!=null)TickGame(PlayerCount(),DateTime.UtcNow);proc.Refresh();var now=DateTime.UtcNow;var cur=proc.TotalProcessorTime;
            cpu.Add(Math.Min(100,(cur-last).TotalMilliseconds*100/Math.Max(1,(now-lastAt).TotalMilliseconds)/Environment.ProcessorCount));
            ram.Add(proc.WorkingSet64/1048576.0);lastAt=now;last=cur;
            if(cpu.Count>60){cpu.RemoveAt(0);ram.RemoveAt(0);}
            if(active==1){Draw();if(measuring&&++interval%10==0)MeasureWeb();}
        };timer.Start();
    }
    async void MeasureWeb(){
        if(busy)return;busy=true;
        try{var req=(HttpWebRequest)WebRequest.Create("https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds=1&size=150x150&format=Png");
            req.Timeout=6000;var watch=Stopwatch.StartNew();
            await System.Threading.Tasks.Task.Run(()=>{using(var r=req.GetResponse()){}});
            if(measuring)webTime.Text=watch.ElapsedMilliseconds+" ms  •  HTTPS";}
        catch{if(measuring)webTime.Text="Serviço indisponível";}finally{busy=false;}
    }
    void Plot(Canvas c,List<double> values,string color){
        c.Children.Clear();double w=c.ActualWidth;if(w<=0||values.Count==0)return;
        var curve=new System.Windows.Shapes.Polyline{Stroke=B(color),StrokeThickness=2};
        double peak=Math.Max(1,values.Max()*1.1);
        for(int i=0;i<values.Count;i++)curve.Points.Add(new Point(i*w/59,93-88*values[i]/peak));
        c.Children.Add(curve);
    }
    void Draw(){
        if(cpu.Count==0||graph==null)return;
        status.Text=String.Format("CPU   {0:F1}%            Memória   {1:F1} MB",cpu.Last(),ram.Last());
        Plot(graph,cpu,Purple);Plot(mem,ram,Green);
    }
    void Charts(StackPanel p){
        status=Text("Coletando dados…",16,White,true);p.Children.Add(Space(status,0,18));
        graph=new Canvas{Height=100};mem=new Canvas{Height=100};
        foreach(var c in new[]{graph,mem}){
            p.Children.Add(Space(Text((c==graph?"CPU":"Memória")+" do SK Rejoin  /  últimos 60 s · escala automática",12,Muted),0,12,0,4));
            p.Children.Add(Box(c,"#101320",5));c.SizeChanged+=(s,e)=>Draw();
        }
        webTime=Text("Desligada",13,Muted);
        p.Children.Add(Space(Stack(true,Btn("Ligar / pausar medição",()=>{measuring=!measuring;interval=0;webTime.Text=measuring?"Medindo…":"Desligada";if(measuring)MeasureWeb();}),Space(webTime,15)),0,14));
        p.Children.Add(Space(Text("Latência HTTPS do serviço de imagens Roblox a cada 10 s. O ping da partida não está disponível.",12,Muted),0,8));
    }
}
