using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Windows;

partial class Rejoin {
    public class ProfileData {
        public string Name,Place,User,Game,Universe,Country,Instance;
        public bool Fav;
    }
    static bool Id(string s){
        return !String.IsNullOrEmpty(s) && s.Length<=18 && s[0]!='0' && s.All(c=>c>='0' && c<='9');
    }
    static string Url(string id,bool game){
        return !Id(id)?null:game?"https://www.roblox.com/games/"+id:"https://www.roblox.com/users/"+id+"/profile";
    }
    const string LoginUrl="https://www.roblox.com/login";
    static bool ValidInstance(string id){
        Guid parsed;
        return id!=null && id.Length==36 && Guid.TryParseExact(id,"D",out parsed) && parsed!=Guid.Empty;
    }
    static string JoinUrl(string place,string instance){
        if(!Id(place))return null;
        string url="https://www.roblox.com/games/start?placeId="+place;
        if(String.IsNullOrEmpty(instance))return url;
        return ValidInstance(instance)?url+"&gameInstanceId="+instance:null;
    }
    Action<string> openLink=link=>System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(link){UseShellExecute=true});
    void Login(){
        try{
            openLink(LoginUrl);
            Toast("Conclua o login no navegador");
            Log("Página de login solicitada");
        }catch{Toast("Não foi possível abrir o navegador");}
    }
    void Join(Account a){
        if(a==null){Toast("Selecione um perfil");return;}
        string link=JoinUrl(a.Place,a.Instance);
        if(link==null){Toast("Revise o Place ID e o servidor");return;}
        Persist();
        try{
            openLink(link);
            recent.Remove(a.Place);recent.Insert(0,a.Place);if(recent.Count>10)recent.RemoveAt(10);
            Log(a.Name+"   •   Reconexão solicitada");
            Toast("Confirme a abertura no Roblox");
        }catch{Toast("Tente abrir a página do jogo");}
        if(active==0)Refresh();
    }
    void Visit(Account a,bool game){
        string link=Url(game?a.Place:a.User,game);
        if(link==null){Toast(game?"Informe um Place ID válido":"Edite o ID público do usuário");return;}
        try{
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(link){UseShellExecute=true});
            Log(a.Name+(game?"   •   Página do jogo":"   •   Perfil público"));
            Toast("Link enviado ao navegador");
        }catch{Toast("Não foi possível abrir o navegador");}
    }
    static string folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"RejoinDesk","Visual03");
    static string dataFile=Path.Combine(folder,"profiles.json");
    static JavaScriptSerializer json=new JavaScriptSerializer();
    void LoadLocal(){
        accounts.Clear();
        if(!File.Exists(Pref)){
            var legacy=Path.Combine(Path.GetDirectoryName(folder),"sk-ui.json");
            try{
                var p=json.Deserialize<Dictionary<string,object>>(File.ReadAllText(legacy));
                if(p.ContainsKey("compact") && p["compact"] is bool)compact=(bool)p["compact"];
            }catch{}
        }
        if(!File.Exists(dataFile))return;
        foreach(string path in new[]{dataFile,dataFile+".bak"}){
            try{
                var rows=json.Deserialize<List<ProfileData>>(File.ReadAllText(path));
                var loaded=rows.Select(p=>{
                    if(String.IsNullOrWhiteSpace(p.Name))throw new InvalidDataException();
                    return new Account(p.Name,1){Place=p.Place??"",Instance=p.Instance??"",User=Id(p.User)?p.User:"",
                        Game=p.Game??"",Universe=Id(p.Universe)?p.Universe:"",Country=p.Country??"—",Fav=p.Fav};
                }).ToList();
                accounts=loaded;
                if(path!=dataFile)File.Move(dataFile,dataFile+"."+DateTime.UtcNow.Ticks+".invalid");
                return;
            }catch{}
        }
        throw new InvalidDataException("Perfis ilegíveis");
    }
    void Persist(){
        if(preview)return;
        try{
            Directory.CreateDirectory(folder);
            string tmp=dataFile+".tmp";
            File.WriteAllText(tmp,json.Serialize(accounts.Select(a=>new ProfileData{Name=a.Name,
                Place=a.Place,Instance=a.Instance,User=a.User,Game=a.Game,Universe=a.Universe,Country=a.Country,Fav=a.Fav}).ToList()));
            if(File.Exists(dataFile))File.Replace(tmp,dataFile,dataFile+".bak");else File.Move(tmp,dataFile);
        }catch{if(testing)throw;MessageBox.Show(this,"Não foi possível salvar os perfis locais.","SK Rejoin");}
    }
    static bool testing; static void TestLocal(){testing=true;
        folder=Path.Combine(Environment.CurrentDirectory,"SK-"+Guid.NewGuid());
        dataFile=Path.Combine(folder,"profiles.json");
        Pref=Path.Combine(folder,"visual.txt");
        preview=true;
        var w=new Rejoin();
        preview=false;
        w.accounts.Clear();
        w.accounts.Add(new Account("Teste",1){Place="123",Fav=true,User="345"});
        w.Persist();w.Persist();w.Persist();w.LoadLocal();
        if(w.accounts.Count!=1 || !w.accounts[0].Fav || w.accounts[0].State!=0 || w.accounts[0].User!="345")throw new Exception("Perfis");
        if(Url("123",true)!="https://www.roblox.com/games/123"||Url("123",false)!="https://www.roblox.com/users/123/profile"||Id("0")||Id("1/2")||Id("")||Id("１２３"))throw new Exception("ID");
        File.WriteAllText(dataFile,"{");w.LoadLocal();
        if(w.accounts.Single().Place!="123")throw new Exception("Backup");
        w.Custom("#123456");theme=2;w.compact=true;w.Save();theme=0;w.compact=false;w.LoadVisual();
        if(theme!=2||!w.compact)throw new Exception("Tema");
        w.Build(0);w.search.Text="abc";if(w.showing.Count!=0)throw new Exception("Busca");
        w.search.Text="Teste";if(w.showing.Count!=1)throw new Exception("Busca");
        var links=new List<string>();w.openLink=links.Add;
        w.Login();w.Join(w.selected);
        if(links.Count!=2 || links[0]!="https://www.roblox.com/login" || links[1]!="https://www.roblox.com/games/start?placeId=123")throw new Exception("Links");
        string server="12345678-1234-1234-1234-1234567890ab";
        w.selected.Instance=server;w.Join(w.selected);w.LoadLocal();
        if(w.accounts.Single().Instance!=server || links.Last()!=links[1]+"&gameInstanceId="+server)throw new Exception("Servidor");
        if(JoinUrl("123","abc")!=null || JoinUrl("123&x=2","")!=null || JoinUrl("0",server)!=null)throw new Exception("Validação");
        w.LoadHistory();
        if(w.recent.Single()!="123" || !w.events.Any(x=>x.Contains("Reconexão")))throw new Exception("Histórico");
        TestSignature();
        w.Open(0);var target=w.selected;var now=DateTime.UtcNow;
        w.watched=target;w.watchedLink=JoinUrl(target.Place,target.Instance);
        int before=links.Count;
        w.TickGame(0,now);w.TickGame(1,now);w.TickGame(0,now);
        w.TickGame(0,now.AddSeconds(14));
        if(links.Count!=before)throw new Exception("Retorno antecipado");
        w.TickGame(0,now.AddSeconds(15));w.TickGame(0,now.AddSeconds(45));
        if(links.Count!=before+1 || w.watched!=null)throw new Exception("Retorno");
        w.watched=target;w.watchedLink=JoinUrl(target.Place,target.Instance);w.TickGame(2,now);
        if(w.watched!=null)throw new Exception("Vários clientes");
        w.Forget(target);w.Undo();if(w.accounts.Single()!=target)throw new Exception("Desfazer");
        w.accounts.Clear();w.Refresh();if(w.selected!=null)throw new Exception("Vazio");
        
        
    }
}
