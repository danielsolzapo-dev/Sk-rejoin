using System;
using System.IO;
using System.Windows;
using System.Diagnostics;
using System.Reflection;
[assembly: AssemblyVersion("0.15.6.0")]
[assembly: AssemblyFileVersion("0.15.6.0")]
[assembly: AssemblyProduct("SK Rejoin")]
partial class Rejoin {
    const string VersionLabel = "0.15.6";
    void StartupReady(object sender, EventArgs args) {
        ContentRendered -= StartupReady;
        string confirm = Environment.GetEnvironmentVariable("REJOIN_UPDATE_CONFIRM");
        Environment.SetEnvironmentVariable("REJOIN_UPDATE_CONFIRM", null);
        if(String.IsNullOrEmpty(confirm)) return;
        string prefix = Assembly.GetExecutingAssembly().Location + ".confirm-";
        Guid id;
        if(!confirm.StartsWith(prefix,StringComparison.OrdinalIgnoreCase) ||
           !Guid.TryParseExact(confirm.Substring(prefix.Length),"N",out id))return;
        try {
            using(var file = new FileStream(confirm,FileMode.CreateNew,FileAccess.Write))
            using(var writer = new StreamWriter(file)) writer.Write("ready");
        } catch(IOException) { Toast("Falha ao confirmar a atualização"); }
          catch(UnauthorizedAccessException) { Toast("Sem permissão para confirmar a atualização"); }
    }
    void Releases() {
        try {
            Process.Start(new ProcessStartInfo("https://github.com/danielsolzapo-dev/Sk-rejoin/releases/latest"){UseShellExecute=true});
        } catch {Toast("Não foi possível abrir o navegador");}
    }
}
