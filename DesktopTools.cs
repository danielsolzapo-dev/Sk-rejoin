using System;
using System.IO;
using System.Diagnostics;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using Forms=System.Windows.Forms;
using System.Windows.Threading;

partial class Rejoin {
    bool toTray, silentStart;
    Forms.NotifyIcon tray;
    static string Exe {get{return System.Reflection.Assembly.GetExecutingAssembly().Location;}}
    static string Shortcut {get{return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup),"SK Rejoin 03.lnk");}}
    void Startup(bool enabled){
        if(preview || testing)return;
        if(!enabled){if(File.Exists(Shortcut))File.Delete(Shortcut);return;}
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link=shell.CreateShortcut(Shortcut);
        link.TargetPath=Exe;link.WorkingDirectory=Path.GetDirectoryName(Exe);link.Arguments="--tray";link.Save();
    }
    void RestoreWindow(){
        Show();WindowState=WindowState.Normal;Activate();
    }
    void TraySetup(){
        if(preview||testing||Environment.GetCommandLineArgs().Contains("--smoke"))return;
        try{
            var menu=new Forms.ContextMenuStrip();
            menu.Items.Add("Abrir SK Rejoin",null,(s,e)=>RestoreWindow());
            menu.Items.Add("Atividade",null,(s,e)=>{RestoreWindow();Open(2);});
            menu.Items.Add("Cancelar retorno",null,(s,e)=>StopWatchGame("Retorno cancelado"));
            menu.Items.Add("Sair",null,(s,e)=>Close());
            tray=new Forms.NotifyIcon{Icon=System.Drawing.Icon.ExtractAssociatedIcon(Exe),Text="SK Rejoin "+VersionLabel,ContextMenuStrip=menu,Visible=true};
            tray.DoubleClick+=(s,e)=>RestoreWindow();
            StateChanged+=(s,e)=>{if(WindowState==WindowState.Minimized&&toTray)Hide();};
            Closed+=(s,e)=>{tray.Visible=false;tray.Dispose();menu.Dispose();};
            if(silentStart)Hide();
        }catch{Toast("Bandeja indisponível");}
    }
    void Preferences(StackPanel p){
        var hide=new CheckBox{Content="Minimizar para a bandeja",Foreground=B(White),IsChecked=toTray};
        hide.Click+=(s,e)=>{toTray=hide.IsChecked==true;Save();};
        var boot=new CheckBox{Content="Iniciar na bandeja com o Windows",Foreground=B(White),IsChecked=File.Exists(Shortcut)};
        boot.Click+=(s,e)=>{try{Startup(boot.IsChecked==true);}catch{Toast("Não foi possível configurar o atalho");}boot.IsChecked=File.Exists(Shortcut);};
        p.Children.Add(Space(hide,0,15));p.Children.Add(Space(boot,0,15));
        p.Children.Add(Space(Text("Ctrl + K   Ações      Ctrl + ,   Configurações      F5   Atualizar      Ctrl + Z   Desfazer remoção",13,Muted),0,18));
    }
    Account watched;
    string watchedLink;
    DateTime due;
    bool seen;
    TextBlock watchText;
    string WatchLabel(){
        if(watched==null)return "Retorno automático desligado";
        return watched.Name+"   •   "+(due!=DateTime.MinValue?"Retorno em "+Math.Max(0,(int)Math.Ceiling((due-DateTime.UtcNow).TotalSeconds))+" s":seen?"Roblox aberto":"Aguardando Roblox");
    }
    void StopWatchGame(string reason){
        if(watched==null)return;
        Log(watched.Name+"   •   "+reason);
        watched=null;watchedLink=null;due=DateTime.MinValue;seen=false;
        if(watchText!=null)watchText.Text=WatchLabel();
        if(active==0)Refresh();
    }
    void Arm(Account a){
        if(watched!=null){StopWatchGame("Retorno cancelado");return;}
        if(a==null||a.State!=0){Toast("Escolha um destino válido");return;}
        if(MessageBox.Show(this,"Quando o único cliente Roblox fechar, mesmo de propósito, tentar reabrir o jogo de "+a.Name+" uma vez após 15 segundos? A conta ativa do navegador será usada. Cancele pelo painel ou pela bandeja.","Retorno automático",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
        watched=a;watchedLink=JoinUrl(a.Place,a.Instance);
        Log(a.Name+"   •   Retorno ativado");
        TickGame(PlayerCount(),DateTime.UtcNow);Refresh();
    }
    static int PlayerCount(){
        try{
            var procs=Process.GetProcessesByName("RobloxPlayerBeta");
            foreach(var p in procs)p.Dispose();
            return procs.Length;
        }catch{return -1;}
    }
    void TickGame(int count,DateTime now){
        if(watched==null)return;
        if(!accounts.Contains(watched)||JoinUrl(watched.Place,watched.Instance)!=watchedLink||count<0||count>1){
            StopWatchGame("Retorno desativado por mudança de destino ou cliente ambíguo");return;
        }
        if(count==1){seen=true;due=DateTime.MinValue;}
        else if(seen){
            if(due==DateTime.MinValue){
                due=now.AddSeconds(15);
                if(tray!=null)tray.ShowBalloonTip(8000,"SK Rejoin","Retorno em 15 segundos. Clique com o botão direito para cancelar.",Forms.ToolTipIcon.Info);
            }else if(now>=due){
                var a=watched;bool late=now>due.AddSeconds(5);
                StopWatchGame(late?"Retorno expirado":"Tentativa única de retorno");
                if(!late)Join(a);
            }
        }
        if(watchText!=null)watchText.Text=WatchLabel();
    }
    Account removed;
    int removedAt;
    void Forget(Account a){
        if(watched==a)StopWatchGame("Perfil removido");
        removed=a;removedAt=accounts.IndexOf(a);
        picked.Remove(a);accounts.Remove(a);Persist();Log(a.Name+"   •   Perfil removido");
        Refresh();Toast("Perfil removido • Ctrl + Z para desfazer");
    }
    void Undo(){
        if(removed==null){Toast("Nenhuma remoção para desfazer");return;}
        if(accounts.Any(a=>String.Equals(a.Name,removed.Name,StringComparison.OrdinalIgnoreCase))){Toast("Já existe um perfil com esse nome");return;}
        accounts.Insert(Math.Min(removedAt,accounts.Count),removed);selected=removed;removed=null;Persist();
        Log(selected.Name+"   •   Perfil restaurado");Open(0);
    }
    void Palette(){
        var win=new Window{Owner=this,Title="Buscar ação",Width=420,Height=480,Background=B(Panel),WindowStartupLocation=WindowStartupLocation.CenterOwner};
        var q=Field("");var items=Stack(false);
        var actions=new Dictionary<string,Action>{{"Adicionar perfil",Add},{"Login no Roblox",Login},{"Reconectar",()=>Join(selected)},{"Alternar retorno automático",()=>Arm(selected)},{"Desfazer remoção",Undo},{"Alternar modo compacto",Toggle}};
        for(int i=0;i<tabs.Length;i++){int n=i;actions.Add("Abrir "+tabs[i],()=>Open(n));}
        Action draw=()=>{items.Children.Clear();foreach(var kv in actions.Where(x=>x.Key.IndexOf(q.Text,StringComparison.CurrentCultureIgnoreCase)>=0)){
            var item=kv;items.Children.Add(Space(Btn(item.Key,()=>{win.Close();item.Value();}),0,6));
        }};
        q.TextChanged+=(s,e)=>draw();draw();
        var dock=new DockPanel();DockPanel.SetDock(q,Dock.Top);dock.Children.Add(q);dock.Children.Add(new ScrollViewer{Content=items});
        win.Content=Space(dock,16,16,16,16);win.Loaded+=(s,e)=>q.Focus();win.ShowDialog();
    }
    string Summary(){
        int n=PlayerCount();
        return "SK Rejoin "+VersionLabel+" • "+accounts.Count+" perfis • "+accounts.Count(a=>a.State==0)+" destinos válidos\n"+
            "RobloxPlayerBeta: "+(n<0?"indisponível":n.ToString())+" • "+WatchLabel()+"\n"+
            (File.Exists(dataFile+".bak")?"Backup local disponível":"Backup pendente de nova gravação");
    }
    void Activity(StackPanel p){
        var q=Field("");var lines=Stack(false);
        var names=new ComboBox{ItemsSource=new[]{"Todos os perfis"}.Concat(accounts.Select(a=>a.Name)),SelectedIndex=0};
        var kind=new ComboBox{ItemsSource=new[]{"Tudo","Reconexão","Retorno","Perfil","Login","Jogo"},SelectedIndex=0};
        Func<string[]> filtered=()=>events.Where(x=>new[]{q.Text,names.SelectedIndex>0?(string)names.SelectedItem:"",kind.SelectedIndex>0?(string)kind.SelectedItem:""}.All(t=>x.IndexOf(t,StringComparison.CurrentCultureIgnoreCase)>=0)).ToArray();
        Action draw=()=>{lines.Children.Clear();foreach(var x in filtered())lines.Children.Add(Space(Text(x,14,Muted),0,13));if(lines.Children.Count==0)lines.Children.Add(Space(Text("Nenhum evento encontrado"),0,15));};
        q.TextChanged+=(s,e)=>draw();names.SelectionChanged+=(s,e)=>draw();kind.SelectionChanged+=(s,e)=>draw();
        var copy=Btn("Copiar relatório",()=>{try{Clipboard.SetText(Summary()+"\n"+String.Join("\n",filtered()));Toast("Relatório copiado");}catch{Toast("Área de transferência indisponível");}});
        p.Children.Add(Text("Últimos 200 eventos • filtre por texto, perfil e categoria",14,Muted));
        p.Children.Add(Space(Row("* 165 140 Auto",q,Space(names,8,0,4),Space(kind,4,0,8),copy),0,12));p.Children.Add(lines);draw();
        p.Children.Add(Space(Btn("Limpar histórico e destinos recentes",()=>{
            if(MessageBox.Show(this,"Limpar histórico e destinos recentes, incluindo a cópia de recuperação?","SK Rejoin",MessageBoxButton.YesNo)==MessageBoxResult.Yes){
                events.Clear();recent.Clear();SaveHistory();SaveHistory();draw();
            }
        }),0,20));
    }

    public class LocalHistory {
        public List<string> Events=new List<string>();
        public List<string> Places=new List<string>();
    }
    List<string> recent=new List<string>();
    string HistoryPath {get{return Path.Combine(folder,"history.json");}}
    void LoadHistory(){
        foreach(string file in new[]{HistoryPath,HistoryPath+".bak"}){
            if(!File.Exists(file))continue;
            try{
                var h=json.Deserialize<LocalHistory>(File.ReadAllText(file));
                var list=h.Events.Where(x=>!String.IsNullOrEmpty(x)).Take(199).ToList();
                recent=h.Places.Where(Id).Distinct().Take(10).ToList();
                events=list;break;
            }catch{}
        }
        Log("Painel iniciado");
    }
    void Log(string message){
        events.Insert(0,DateTime.Now.ToString("dd/MM HH:mm")+"   "+message);
        if(events.Count>200)events.RemoveRange(200,events.Count-200);
        SaveHistory();
    }
    void SaveHistory(){
        if(preview)return;
        try{
            Directory.CreateDirectory(folder);
            string file=HistoryPath;
            File.WriteAllText(file+".tmp",json.Serialize(new LocalHistory{Events=events,Places=recent}));
            if(File.Exists(file))File.Replace(file+".tmp",file,file+".bak");else File.Move(file+".tmp",file);
        }catch{Toast("Não foi possível salvar a atividade");}
    }
    void RecentMenu(Account a,TextBox field){
        if(recent.Count==0){Toast("Nenhum destino recente");return;}
        var menu=new ContextMenu{PlacementTarget=field};
        foreach(var value in recent){
            string id=value;
            var opt=new MenuItem{Header="Place ID   "+id};
            opt.Click+=(s,e)=>{if(a.Place!=id){a.Instance="";a.Place=id;Persist();Refresh();}};
            menu.Items.Add(opt);
        }
        menu.IsOpen=true;
    }
}
