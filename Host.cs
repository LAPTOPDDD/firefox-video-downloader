using System;
using System.IO;
using System.Diagnostics;

class Host {
    static void Main() {
        bool ok = false;
        try {
            var input = new BinaryReader(Console.OpenStandardInput());
            int size = input.ReadInt32();
            if (size <= 0 || size > 1048576) return;
            byte[] data = input.ReadBytes(size);
            if (data.Length != size) return;
            string root = AppDomain.CurrentDomain.BaseDirectory;
            var start = new ProcessStartInfo(File.ReadAllText(Path.Combine(root,"python.path")), "-I app.py") {
                WorkingDirectory=root, RedirectStandardInput=true, UseShellExecute=false, CreateNoWindow=true
            };
            using (var p = Process.Start(start)) {
                p.StandardInput.BaseStream.Write(data,0,size);
                p.StandardInput.Close();
                p.WaitForExit();
                ok = p.ExitCode == 0;
            }
        } catch (Exception) { }
        var output = new BinaryWriter(Console.OpenStandardOutput());
        var bytes = System.Text.Encoding.UTF8.GetBytes(ok ? "{\"ok\":true}" : "{\"ok\":false}");
        output.Write(bytes.Length);
        output.Write(bytes);
        output.Flush();
    }
}
