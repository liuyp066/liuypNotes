using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Interop;
using System.Windows.Threading;
using Forms = System.Windows.Forms;

namespace KinetikNotes
{
    /// <summary>The tray icon. Left click shows or hides the notes; left double click opens the library; right click opens a Kinetik-styled menu.</summary>
    sealed class Tray : IDisposable
    {
        readonly Forms.NotifyIcon icon;
        readonly Window host;
        readonly Func<ContextMenu> buildMenu;

        public Tray(string text, Action click, Action doubleClick, Func<ContextMenu> buildMenu)
        {
            this.buildMenu = buildMenu;
            System.Drawing.Icon? ico = null;
            try { if (Environment.ProcessPath != null) ico = System.Drawing.Icon.ExtractAssociatedIcon(Environment.ProcessPath); } catch (ArgumentException) { }
            icon = new Forms.NotifyIcon { Icon = ico ?? System.Drawing.SystemIcons.Application, Text = text, Visible = true };
            DispatcherTimer? pendingClick = null;
            icon.MouseUp += (s, e) =>
            {
                if (e.Button == Forms.MouseButtons.Left)
                {
                    // Defer the single click: a double click must be able to cancel it, otherwise
                    // two toggles cancel each other out and nothing ever appears on the desktop.
                    pendingClick?.Stop();
                    var t = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(Forms.SystemInformation.DoubleClickTime + 60) };
                    t.Tick += (s2, e2) => { t.Stop(); pendingClick = null; click(); };
                    pendingClick = t;
                    t.Start();
                }
                else if (e.Button == Forms.MouseButtons.Right) ShowMenu();
            };
            icon.MouseDoubleClick += (s, e) =>
            {
                if (e.Button != Forms.MouseButtons.Left) return;
                if (pendingClick != null) { pendingClick.Stop(); pendingClick = null; }
                doubleClick();
            };
            // An invisible window owns the menu so it closes when you click elsewhere.
            host = new Window
            {
                Width = 0, Height = 0, WindowStyle = WindowStyle.None, AllowsTransparency = true, Opacity = 0,
                ShowInTaskbar = false, ShowActivated = true, Topmost = true, Left = -10000, Top = -10000, ResizeMode = ResizeMode.NoResize
            };
        }

        public string Text { set => icon.Text = value.Length > 63 ? value.Substring(0, 63) : value; }

        void ShowMenu()
        {
            var menu = buildMenu();
            host.Show();
            host.Activate();
            Native.SetForegroundWindow(new WindowInteropHelper(host).Handle);
            menu.PlacementTarget = host;
            menu.Placement = PlacementMode.MousePoint;
            menu.Closed += (s, e) => host.Hide();
            menu.IsOpen = true;
        }

        public void Dispose()
        {
            icon.Visible = false;
            icon.Dispose();
            host.Close();
        }
    }

    /// <summary>System-wide hotkeys through a message-only window.</summary>
    sealed class Hotkeys : IDisposable
    {
        readonly HwndSource source;
        readonly HashSet<int> registered = new HashSet<int>();
        public event Action<int>? Pressed;

        public Hotkeys()
        {
            var p = new HwndSourceParameters("KinetikNotesHotkeys") { ParentWindow = new IntPtr(-3), Width = 0, Height = 0, WindowStyle = 0 };
            source = new HwndSource(p);
            source.AddHook(Hook);
        }

        IntPtr Hook(IntPtr hwnd, int msg, IntPtr wParam, IntPtr lParam, ref bool handled)
        {
            if (msg == Native.WM_HOTKEY) { Pressed?.Invoke(wParam.ToInt32()); handled = true; }
            return IntPtr.Zero;
        }

        /// <summary>Returns false when another program already uses the combination.</summary>
        public bool Register(int id, uint modifiers, uint key)
        {
            Unregister(id);
            if (!Native.RegisterHotKey(source.Handle, id, modifiers | Native.MOD_NOREPEAT, key)) return false;
            registered.Add(id);
            return true;
        }

        public void Unregister(int id)
        {
            if (registered.Remove(id)) Native.UnregisterHotKey(source.Handle, id);
        }

        public void Dispose()
        {
            foreach (var id in new List<int>(registered)) Unregister(id);
            source.Dispose();
        }
    }
}
