using System;
using System.IO;
using System.Net;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using Org.BouncyCastle.Crypto.Parameters;
using Org.BouncyCastle.Crypto.Signers;

partial class Rejoin {
    const string ReleaseBase="https://github.com/danielsolzapo-dev/Sk-rejoin/releases/";
    const string VerifyKey="t3Jz1SAOvG6Emy//BuUH4YRC/t1j2jNlQsJnqxgm0+o=";
    static byte[] Resource(string name){
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
        using(var buffer=new MemoryStream()){stream.CopyTo(buffer);return buffer.ToArray();}
    }
    public class Manifest {
        public string app{get;set;}
        public string version{get;set;}
        public int size{get;set;}
        public string sha256{get;set;}
    }
    static byte[] FetchBytes(string path,int limit){
        var req=(HttpWebRequest)WebRequest.Create(ReleaseBase+path);
        req.Timeout=20000;req.ReadWriteTimeout=20000;req.UserAgent="SK-Rejoin/"+VersionLabel;
        using(var response=req.GetResponse())
        using(var input=response.GetResponseStream())
        using(var buffer=new MemoryStream()){
            byte[] chunk=new byte[32768];int n;
            while((n=input.Read(chunk,0,chunk.Length))>0){
                if(buffer.Length+n>limit)throw new InvalidDataException();
                buffer.Write(chunk,0,n);
            }
            return buffer.ToArray();
        }
    }
    static Manifest CheckSignature(byte[] raw,byte[] sig){
        var signer=new Ed25519Signer();
        signer.Init(false,new Ed25519PublicKeyParameters(Convert.FromBase64String(VerifyKey),0));
        signer.BlockUpdate(raw,0,raw.Length);
        if(!signer.VerifySignature(sig))throw new InvalidDataException("Assinatura inválida");
        var m=new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<Manifest>(Encoding.UTF8.GetString(raw));
        if(m.app!="RejoinDesk"||m.size<1||m.size>104857600||!System.Text.RegularExpressions.Regex.IsMatch(m.version,@"^\d{1,5}\.\d{1,5}\.\d{1,5}$"))throw new InvalidDataException();
        return m;
    }
    static Manifest CheckVersion(){
        return CheckSignature(FetchBytes("latest/download/rejoin-manifest.json",8192),
            Convert.FromBase64String(Encoding.ASCII.GetString(FetchBytes("latest/download/rejoin-manifest.sig",4096))));
    }
    static byte[] FetchApp(Manifest m){
        byte[] bytes=FetchBytes("download/v"+m.version+"/RejoinDesk.exe",m.size);
        using(var hash=SHA256.Create()){
            if(bytes.Length!=m.size||BitConverter.ToString(hash.ComputeHash(bytes)).Replace("-","").ToLowerInvariant()!=m.sha256)throw new InvalidDataException();
        }
        return bytes;
    }
    bool updating;
    TextBlock updateStatus;
    void UpdatePanel(StackPanel p){
        updateStatus=Text(updating?"Verificação em andamento":"Consulte a versão publicada no GitHub",14,Muted);
        p.Children.Add(Space(updateStatus,0,15,0,14));
        p.Children.Add(Stack(true,Btn("Verificar",()=>UpdateApp(0)),Space(Btn("Atualizar",()=>UpdateApp(1),true),10,0,10),Btn("Reparar instalação",()=>UpdateApp(2))));
    }
    async void UpdateApp(int mode){
        if(updating||preview||testing)return;
        updating=true;updateStatus.Text="Conferindo assinatura…";
        try{
            var m=await Task.Run(()=>CheckVersion());
            int order=new Version(m.version).CompareTo(new Version(VersionLabel));
            updateStatus.Text="Publicada • "+m.version+(order>0?"   Atualização disponível":order==0?"   Versão atual":"   Versão anterior");
            if(mode==0||order<0||(order==0&&mode==1))return;
            if(MessageBox.Show(this,"Instalar a versão "+m.version+" e reiniciar o SK Rejoin? O retorno automático será desativado.","SK Rejoin",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes)return;
            updateStatus.Text="Baixando e verificando o executável…";
            byte[] data=await Task.Run(()=>FetchApp(m));
            if(!IsLoaded)return;
            string id=Guid.NewGuid().ToString("N"),stage=Exe+".pending-"+id;
            var info=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe"),
                "-NoProfile -NonInteractive -EncodedCommand "+Convert.ToBase64String(Resource("installer"))){UseShellExecute=false,CreateNoWindow=true};
            var env=info.EnvironmentVariables;
            env["REJOIN_UPDATE_TARGET"]=Exe;env["REJOIN_UPDATE_STAGED"]=stage;
            env["REJOIN_UPDATE_BACKUP"]=Exe+".previous-"+id;env["REJOIN_UPDATE_CONFIRM"]=Exe+".confirm-"+id;
            env["REJOIN_UPDATE_LOG"]=Exe+".update.log";
            using(var file=new FileStream(stage,FileMode.CreateNew,FileAccess.Write))file.Write(data,0,data.Length);
            Process.Start(info);Close();
        }catch(Exception ex){updateStatus.Text="Não foi possível verificar ou instalar • "+ex.GetType().Name;Toast("Verifique a conexão e as permissões da pasta");}
        finally{updating=false;}
    }
    static void TestSignature(){
        var m=CheckSignature(Resource("sample"),Convert.FromBase64String(Encoding.ASCII.GetString(Resource("signature"))));
        if(m.version!="0.15.6")throw new Exception("Versão de teste");
        var raw=Resource("sample");raw[0]^=1;
        try{CheckSignature(raw,Convert.FromBase64String(Encoding.ASCII.GetString(Resource("signature"))));}
        catch(InvalidDataException){return;}
        throw new Exception("Alteração não detectada");
    }
}
