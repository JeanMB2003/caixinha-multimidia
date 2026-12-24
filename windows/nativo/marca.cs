// Poe o icone e o nome da Caixinha dentro do programa, no lugar dos do Electron. marca.exe <programa.exe> <icone.ico> <nome> <versao>
using System; using System.Collections.Generic; using System.IO; using System.Runtime.InteropServices; using System.Text;
static class Marca {
  delegate bool Nomes(IntPtr m, IntPtr t, IntPtr n, IntPtr p); delegate bool Linguas(IntPtr m, IntPtr t, IntPtr n, ushort l, IntPtr p);
  [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryEx(string f, IntPtr z, uint o);
  [DllImport("kernel32")] static extern bool FreeLibrary(IntPtr m);
  [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern bool EnumResourceNames(IntPtr m, IntPtr t, Nomes f, IntPtr p);
  [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern bool EnumResourceLanguages(IntPtr m, IntPtr t, IntPtr n, Linguas f, IntPtr p);
  [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr BeginUpdateResource(string f, bool apaga);
  [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool UpdateResource(IntPtr h, IntPtr t, IntPtr n, ushort l, byte[] d, uint c);
  [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool EndUpdateResource(IntPtr h, bool desiste);
  class R { public IntPtr T, N; public ushort L; public bool Texto; }
  static List<R> Lista(IntPtr m, int tipo) {
    var o = new List<R>(); Linguas g = (a, t, n, l, p) => { bool s = ((long)n >> 16) != 0; o.Add(new R { T = t, N = s ? Marshal.StringToHGlobalUni(Marshal.PtrToStringUni(n)) : n, L = l, Texto = s }); return true; };
    Nomes f = (a, t, n, p) => EnumResourceLanguages(a, t, n, g, IntPtr.Zero); EnumResourceNames(m, (IntPtr)tipo, f, IntPtr.Zero); return o;
  }
  static void Poe(IntPtr h, IntPtr t, IntPtr n, ushort l, byte[] d) { if (!UpdateResource(h, t, n, l, d, d == null ? 0u : (uint)d.Length)) throw new Exception("recurso " + Marshal.GetLastWin32Error()); }
  static byte[] No(string chave, bool texto, byte[] valor, int tam, params byte[][] filhos) {
    var s = new MemoryStream(); var w = new BinaryWriter(s); w.Write((ushort)0); w.Write((ushort)tam); w.Write((ushort)(texto ? 1 : 0)); w.Write(Encoding.Unicode.GetBytes(chave + "\0")); while (s.Length % 4 != 0) w.Write((byte)0);
    if (valor != null) w.Write(valor); foreach (var f in filhos) { while (s.Length % 4 != 0) w.Write((byte)0); w.Write(f); }
    var b = s.ToArray(); b[0] = (byte)b.Length; b[1] = (byte)(b.Length >> 8); return b;
  }
  static byte[] Txt(string k, string v) { return No(k, true, Encoding.Unicode.GetBytes(v + "\0"), v.Length + 1); }
  static int Main(string[] a) {
    try {
      byte[] ico = File.ReadAllBytes(a[1]); int q = BitConverter.ToUInt16(ico, 4); string nome = a[2]; var v = new Version(a[3] + ".0");
      IntPtr m = LoadLibraryEx(a[0], IntPtr.Zero, 2); if (m == IntPtr.Zero) throw new Exception("abrir " + Marshal.GetLastWin32Error());
      List<R> velhos = Lista(m, 3), grupos = Lista(m, 14), vers = Lista(m, 16); FreeLibrary(m); if (grupos.Count == 0) throw new Exception("sem icone para trocar");
      var g = new MemoryStream(); var w = new BinaryWriter(g); w.Write((ushort)0); w.Write((ushort)1); w.Write((ushort)q);
      IntPtr h = BeginUpdateResource(a[0], false); if (h == IntPtr.Zero) throw new Exception("gravar " + Marshal.GetLastWin32Error());
      ushort lin = grupos[0].L; foreach (var r in velhos) Poe(h, r.T, r.N, r.L, null);
      for (int i = 0; i < q; i++) { int e = 6 + 16 * i, n = BitConverter.ToInt32(ico, e + 8), o = BitConverter.ToInt32(ico, e + 12); var d = new byte[n]; Array.Copy(ico, o, d, 0, n); Poe(h, (IntPtr)3, (IntPtr)(i + 1), lin, d); w.Write(ico, e, 12); w.Write((ushort)(i + 1)); }
      foreach (var r in grupos) Poe(h, r.T, r.N, r.L, g.ToArray());
      var fx = new MemoryStream(); var x = new BinaryWriter(fx); uint alto = (uint)(v.Major << 16 | v.Minor), baixo = (uint)(v.Build << 16);
      foreach (uint u in new uint[] { 0xFEEF04BD, 0x10000, alto, baixo, alto, baixo, 0x3F, 0, 0x40004, 1, 0, 0, 0 }) x.Write(u);
      var ver = No("VS_VERSION_INFO", false, fx.ToArray(), 52, No("StringFileInfo", true, null, 0, No("040904b0", true, null, 0, Txt("FileDescription", nome), Txt("ProductName", nome), Txt("InternalName", nome), Txt("OriginalFilename", nome + ".exe"), Txt("FileVersion", a[3]), Txt("ProductVersion", a[3]))), No("VarFileInfo", true, null, 0, No("Translation", false, new byte[] { 9, 4, 0xb0, 4 }, 4)));
      foreach (var r in vers) Poe(h, r.T, r.N, r.L, null); Poe(h, (IntPtr)16, (IntPtr)1, 1033, ver);
      if (!EndUpdateResource(h, false)) throw new Exception("fechar " + Marshal.GetLastWin32Error()); return 0;
    } catch (Exception e) { Console.Error.WriteLine("marca: " + e.Message); return 1; }
  }
}
