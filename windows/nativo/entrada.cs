// Teclado e mouse deste PC na caixinha. Fala com o app por linhas de texto (entrada e saída padrão).
// Do app:  modo pc|teclado|tudo   borda direita|esquerda|cima|baixo|nada   espera ms   jogos 0|1
//          atalho nome mods tecla (mods: soma de 1 ctrl, 2 shift, 4 alt, 8 win)   volta fracao   p
// Para o app: pronto   borda fracao   atalho nome   solto motivo   m dx dy   k tecla 0|1   b botao 0|1   r vertical horizontal   l caps num
// Se o app fechar ou parar de dar sinal, tudo volta para o PC sozinho.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

static class Entrada {
  delegate IntPtr Gancho(int n, IntPtr w, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] struct PT { public int x, y; }
  [StructLayout(LayoutKind.Sequential)] struct RC { public int l, t, r, b; }
  [StructLayout(LayoutKind.Sequential)] struct MS { public PT p; public uint dado, flags, tempo; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct KB { public uint vk, sc, flags, tempo; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct MSG { public IntPtr h; public uint m; public IntPtr w, l; public uint t; public PT p; }
  [StructLayout(LayoutKind.Sequential)] struct MI { public int tam; public RC tela, livre; public uint flags; }
  [DllImport("user32.dll", SetLastError = true)] static extern IntPtr SetWindowsHookEx(int id, Gancho f, IntPtr m, uint t);
  [DllImport("user32.dll")] static extern bool UnhookWindowsHookEx(IntPtr h);
  [DllImport("user32.dll")] static extern bool PostThreadMessage(uint t, uint m, IntPtr w, IntPtr l);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] static extern IntPtr CallNextHookEx(IntPtr h, int n, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] static extern int GetMessage(out MSG m, IntPtr h, uint a, uint b);
  [DllImport("user32.dll")] static extern bool TranslateMessage(ref MSG m);
  [DllImport("user32.dll")] static extern IntPtr DispatchMessage(ref MSG m);
  [DllImport("user32.dll")] static extern bool GetCursorPos(out PT p);
  [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  [DllImport("user32.dll")] static extern short GetKeyState(int k);
  [DllImport("user32.dll")] static extern uint MapVirtualKey(uint c, uint t);
  [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RC r);
  [DllImport("user32.dll")] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr h, uint f);
  [DllImport("user32.dll")] static extern bool GetMonitorInfo(IntPtr m, ref MI i);
  [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr c);
  [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string n);

  static readonly object trava = new object();
  static readonly Queue<string> fila = new Queue<string>();
  static readonly AutoResetEvent tem = new AutoResetEvent(false);
  static int dx, dy;                       // movimento que ainda não saiu: junta vários em um
  static volatile int modo;                // 0 pc, 1 só teclado, 2 teclado e mouse
  static volatile string borda = "nada"; static volatile int espera; static volatile bool jogos = true;
  static long naBorda; static PT parado; static long vivo = Environment.TickCount;
  static readonly HashSet<uint> noPc = new HashSet<uint>(), engole = new HashSet<uint>(), botoes = new HashSet<uint>();
  sealed class Atalho { public string nome; public int mods; public uint vk; }
  static volatile Atalho[] atalhos = new Atalho[0];
  static readonly bool teste = Environment.GetEnvironmentVariable("CAIXINHA_TESTE_ENTRADA") == "1"; // só obedece aos gestos do teste; os seus passam direto
  static readonly IntPtr MARCA = new IntPtr(0xCA1);
  static Gancho gt = Tecla, gm = Mouse;    // guardados: o coletor não pode levar embora

  static void Manda(string s) { lock (trava) { Despeja(); fila.Enqueue(s); } tem.Set(); }
  static void Despeja() { if (dx != 0 || dy != 0) { fila.Enqueue("m " + dx + " " + dy); dx = dy = 0; } }
  static void Escreve() {
    var o = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false), 4096); o.NewLine = "\n";
    while (true) {
      tem.WaitOne(); string[] l; lock (trava) { Despeja(); l = fila.ToArray(); fila.Clear(); }
      try { foreach (var s in l) o.WriteLine(s); o.Flush(); } catch { Environment.Exit(0); }
      Thread.Sleep(3); // mouse de jogo fala mil vezes por segundo; 300 bastam
    }
  }
  // O Windows desliga um gancho que demorou a responder (PC engasgado) e não avisa: o mouse passava e o teclado não.
  // Religar também põe o nosso na frente dos outros programas que leem teclado. Só na linha principal, a que recebe as mensagens.
  const uint RELIGA = 0x8001; static uint principal; static IntPtr ht, hm;
  static void Religa() { PostThreadMessage(principal, RELIGA, IntPtr.Zero, IntPtr.Zero); }
  static bool Liga() {
    IntPtr mod = GetModuleHandle(null), t = SetWindowsHookEx(13, gt, mod, 0), m = SetWindowsHookEx(14, gm, mod, 0);
    if (t != IntPtr.Zero) { if (ht != IntPtr.Zero) UnhookWindowsHookEx(ht); ht = t; }
    if (m != IntPtr.Zero) { if (hm != IntPtr.Zero) UnhookWindowsHookEx(hm); hm = m; }
    return t != IntPtr.Zero && m != IntPtr.Zero;
  }
  static void Muda(int m) {
    if (m == modo) return; if (m == 2) GetCursorPos(out parado);
    if (modo == 0) Manda("l " + (GetKeyState(0x14) & 1) + " " + (GetKeyState(0x90) & 1));
    modo = m; naBorda = 0; if (m != 0) Religa();
  }
  static void Solta(string motivo) { if (modo != 0) { modo = 0; Manda("solto " + motivo); } }

  static void Le() {
    var e = new StreamReader(Console.OpenStandardInput(), Encoding.UTF8); string s;
    while ((s = e.ReadLine()) != null) {
      vivo = Environment.TickCount; var v = s.Split(' ');
      try {
        switch (v[0]) {
          case "modo": Muda(v[1] == "tudo" ? 2 : v[1] == "teclado" ? 1 : 0); break;
          case "borda": borda = v[1]; break;
          case "espera": espera = int.Parse(v[1]); break;
          case "jogos": jogos = v[1] == "1"; break;
          case "atalhos": atalhos = new Atalho[0]; break;
          case "atalho": var l = new List<Atalho>(atalhos); l.Add(new Atalho { nome = v[1], mods = int.Parse(v[2]), vk = uint.Parse(v[3]) }); atalhos = l.ToArray(); break;
          case "volta": Muda(0); Volta(double.Parse(v[1], CultureInfo.InvariantCulture)); break;
        }
      } catch (Exception x) { Console.Error.WriteLine(s + ": " + x.Message); }
    }
    Environment.Exit(0);
  }
  static RC Telas() { int x = GetSystemMetrics(76), y = GetSystemMetrics(77); return new RC { l = x, t = y, r = x + GetSystemMetrics(78), b = y + GetSystemMetrics(79) }; }
  static void Volta(double f) {
    var t = Telas(); int x = t.l + (int)(f * (t.r - t.l - 1)), y = t.t + (int)(f * (t.b - t.t - 1));
    if (borda == "direita") x = t.r - 3; else if (borda == "esquerda") x = t.l + 2; else if (borda == "cima") y = t.t + 2; else if (borda == "baixo") y = t.b - 3; else return;
    SetCursorPos(x, y);
  }
  static bool TelaCheia() {
    IntPtr h = GetForegroundWindow(); if (h == IntPtr.Zero) return false;
    var c = new StringBuilder(64); GetClassName(h, c, 64); string n = c.ToString(); if (n == "Progman" || n == "WorkerW" || n == "Shell_TrayWnd") return false;
    RC r; var i = new MI(); i.tam = Marshal.SizeOf(typeof(MI)); if (!GetWindowRect(h, out r) || !GetMonitorInfo(MonitorFromWindow(h, 2), ref i)) return false;
    return r.l <= i.tela.l && r.t <= i.tela.t && r.r >= i.tela.r && r.b >= i.tela.b;
  }

  static IntPtr Mouse(int n, IntPtr w, IntPtr l) {
    if (n < 0) return CallNextHookEx(IntPtr.Zero, n, w, l);
    var m = (MS)Marshal.PtrToStructure(l, typeof(MS)); int msg = (int)w;
    if (teste && m.extra != MARCA) return CallNextHookEx(IntPtr.Zero, n, w, l);
    uint bt = msg == 0x201 || msg == 0x202 ? 0x110u : msg == 0x204 || msg == 0x205 ? 0x111u : msg == 0x207 || msg == 0x208 ? 0x112u : msg == 0x20B || msg == 0x20C ? ((m.dado >> 16) == 1 ? 0x113u : 0x114u) : 0u;
    bool desce = msg == 0x201 || msg == 0x204 || msg == 0x207 || msg == 0x20B;
    if (modo == 2) {
      if (msg == 0x200) { lock (trava) { dx += m.p.x - parado.x; dy += m.p.y - parado.y; } tem.Set(); }
      else if (bt != 0) { if (!desce && botoes.Remove(bt)) return CallNextHookEx(IntPtr.Zero, n, w, l); Manda("b " + bt + (desce ? " 1" : " 0")); }
      else if (msg == 0x20A) Manda("r " + -(short)(m.dado >> 16) + " 0"); else if (msg == 0x20E) Manda("r 0 " + (short)(m.dado >> 16));
      return new IntPtr(1);
    }
    if (bt != 0) { if (desce) botoes.Add(bt); else botoes.Remove(bt); }
    if (msg == 0x200 && borda != "nada" && botoes.Count == 0) {
      var t = Telas(); string b = borda; bool passou = b == "direita" ? m.p.x >= t.r : b == "esquerda" ? m.p.x < t.l : b == "cima" ? m.p.y < t.t : m.p.y >= t.b;
      if (!passou) { bool perto = b == "direita" ? m.p.x >= t.r - 2 : b == "esquerda" ? m.p.x <= t.l + 1 : b == "cima" ? m.p.y <= t.t + 1 : m.p.y >= t.b - 2; if (!perto) naBorda = 0; }
      else {
        long agora = Environment.TickCount; if (naBorda == 0) naBorda = agora == 0 ? 1 : agora;
        if (agora - naBorda >= espera && !(jogos && TelaCheia())) {
          double f = b == "direita" || b == "esquerda" ? (m.p.y - t.t) / (double)(t.b - t.t) : (m.p.x - t.l) / (double)(t.r - t.l);
          Muda(2); Manda("borda " + Math.Max(0, Math.Min(1, f)).ToString("0.0000", CultureInfo.InvariantCulture)); return new IntPtr(1);
        }
      }
    }
    return CallNextHookEx(IntPtr.Zero, n, w, l);
  }

  static readonly Dictionary<uint, int> EXT = new Dictionary<uint, int> { {0x1C,96},{0x1D,97},{0x35,98},{0x37,99},{0x38,100},{0x47,102},{0x48,103},{0x49,104},{0x4B,105},{0x4D,106},{0x4F,107},{0x50,108},{0x51,109},{0x52,110},{0x53,111},{0x5B,125},{0x5C,126},{0x5D,127},{0x20,113},{0x2E,114},{0x30,115},{0x10,165},{0x19,163},{0x22,164},{0x24,166} };
  static int Codigo(KB k) {
    if (k.vk == 0x90) return 69; if (k.vk == 0x13) return 119; if (k.vk == 0x2C) return 99;
    uint sc = k.sc != 0 ? k.sc : MapVirtualKey(k.vk, 0); int c;
    if ((k.flags & 1) != 0) return EXT.TryGetValue(sc & 0x7F, out c) ? c : 0;
    if (sc == 0x73) return 89; if (sc == 0x7E) return 121; if (sc == 0x54) return 99; // ABNT2: "/?" e ponto do teclado numérico
    return sc > 0 && sc <= 0x58 ? (int)sc : 0;
  }
  static int mods; // teclas de controle apertadas de verdade, no PC ou na caixinha
  static int Mod(uint vk) { return vk == 0x11 || vk == 0xA2 || vk == 0xA3 ? 1 : vk == 0x10 || vk == 0xA0 || vk == 0xA1 ? 2 : vk == 0x12 || vk == 0xA4 || vk == 0xA5 ? 4 : vk == 0x5B || vk == 0x5C ? 8 : 0; }
  static IntPtr Tecla(int n, IntPtr w, IntPtr l) {
    if (n < 0) return CallNextHookEx(IntPtr.Zero, n, w, l);
    var k = (KB)Marshal.PtrToStructure(l, typeof(KB)); bool desce = (k.flags & 0x80) == 0;
    if (teste && k.extra != MARCA) return CallNextHookEx(IntPtr.Zero, n, w, l);
    if (k.sc == 0x21D) return modo == 0 ? CallNextHookEx(IntPtr.Zero, n, w, l) : new IntPtr(1); // Ctrl de mentira que o Windows põe junto do AltGr
    int md = Mod(k.vk); if (desce) mods |= md; else mods &= ~md;
    if (engole.Contains(k.vk)) { if (!desce) engole.Remove(k.vk); return new IntPtr(1); }
    if (desce && md == 0) foreach (var a in atalhos) if (a.vk == k.vk && a.mods == mods) { engole.Add(k.vk); Manda("atalho " + a.nome); return new IntPtr(1); }
    if (modo == 0) { if (desce) noPc.Add(k.vk); else noPc.Remove(k.vk); return CallNextHookEx(IntPtr.Zero, n, w, l); }
    if (noPc.Contains(k.vk)) { if (!desce) noPc.Remove(k.vk); return CallNextHookEx(IntPtr.Zero, n, w, l); } // já estava apertada no PC: o PC precisa ver soltar
    int c = Codigo(k); if (c != 0) Manda("k " + c + (desce ? " 1" : " 0"));
    return new IntPtr(1);
  }

  // Uma pergunta só: há algo em tela cheia na frente? O Não perturbe do Windows está ligado? (0 não, 1 só prioridade, 2 só alarmes)
  [DllImport("ntdll.dll")] static extern int NtQueryWnfStateData(ref ulong nome, IntPtr tipo, IntPtr escopo, out uint vez, byte[] dado, ref uint tam);
  static int NaoPerturbe() { try { ulong n = 0x0D83063EA3BF1C75; uint v, t = 4; var b = new byte[4]; return NtQueryWnfStateData(ref n, IntPtr.Zero, IntPtr.Zero, out v, b, ref t) == 0 && t >= 4 ? BitConverter.ToInt32(b, 0) : -1; } catch { return -1; } }

  static void Main(string[] a) {
    if (a.Length > 0 && a[0] == "quieto") { try { SetProcessDpiAwarenessContext(new IntPtr(-4)); } catch { } Console.Out.WriteLine("cheia " + (TelaCheia() ? 1 : 0) + " dnd " + NaoPerturbe()); return; }
    try { SetProcessDpiAwarenessContext(new IntPtr(-4)); } catch { }
    try { Process.GetCurrentProcess().PriorityClass = ProcessPriorityClass.High; } catch { }
    principal = GetCurrentThreadId();
    if (!Liga()) { Console.Out.WriteLine("erro O Windows não deixou ler o teclado e o mouse"); return; }
    new Thread(Escreve) { IsBackground = true }.Start(); new Thread(Le) { IsBackground = true }.Start();
    new Thread(() => { while (true) { Thread.Sleep(500); if (modo != 0 && Environment.TickCount - vivo > 3000) Solta("app"); } }) { IsBackground = true }.Start();
    new Thread(() => { while (true) { Thread.Sleep(20000); Religa(); } }) { IsBackground = true }.Start();
    Microsoft.Win32.SystemEvents.SessionSwitch += (s, e) => { Solta("bloqueio"); noPc.Clear(); engole.Clear(); mods = 0; };
    Manda("pronto"); MSG m; while (GetMessage(out m, IntPtr.Zero, 0, 0) > 0) { if (m.m == RELIGA && m.h == IntPtr.Zero) { Liga(); continue; } TranslateMessage(ref m); DispatchMessage(ref m); }
  }
}
