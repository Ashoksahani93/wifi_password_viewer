import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess
import re
import os
import json
import sys
from datetime import datetime

class WiFiViewer:
    def __init__(self):
        self.platform = sys.platform
    def get_windows_wifi(self):
        """Get saved Wi-Fi profiles on Windows"""
        try:
            profiles_output = subprocess.run(
                ["netsh", "wlan", "show", "profiles"],
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='ignore'
            )
            profile_names = re.findall(r":\s*(.+?)\s*$", profiles_output.stdout, re.MULTILINE)
            
            wifi_data = []
            
            for profile in profile_names:
                try:
                    profile_output = subprocess.run(
                        ["netsh", "wlan", "show", "profile", f'name="{profile}"', "key=clear"],
                        capture_output=True,
                        text=True,
                        encoding='utf-8',
                        errors='ignore'
                    )
                    password_match = re.search(r"Key Content\s*:\s*(.+?)\s*$", 
                                              profile_output.stdout, re.MULTILINE | re.IGNORECASE)
                    auth_match = re.search(r"Authentication\s*:\s*(.+?)\s*$", 
                                          profile_output.stdout, re.MULTILINE | re.IGNORECASE)
                    
                    password = password_match.group(1).strip() if password_match else "No password saved"
                    auth_type = auth_match.group(1).strip() if auth_match else "Unknown"
                    
                    wifi_data.append({
                        "SSID": profile.strip(),
                        "Password": password,
                        "Authentication": auth_type,
                        "Platform": "Windows"
                    })
                    
                except Exception:
                    continue
            
            return wifi_data
            
        except Exception as e:
            print(f"Windows Error: {e}")
            return []
    
    def get_linux_wifi(self):
        """Get saved Wi-Fi profiles on Linux"""
        wifi_data = []
        nm_path = "/etc/NetworkManager/system-connections/"
        if os.path.exists(nm_path):
            try:
                for filename in os.listdir(nm_path):
                    if filename.endswith(".nmconnection"):
                        filepath = os.path.join(nm_path, filename)
                        try:
                            with open(filepath, 'r', encoding='utf-8') as f:
                                content = f.read()
                            
                            ssid_match = re.search(r'id=(.+)', content)
                            ssid = ssid_match.group(1).strip() if ssid_match else filename.replace('.nmconnection', '')
                            
                            psk_match = re.search(r'psk=(.+)', content)
                            password = psk_match.group(1).strip() if psk_match else "No password saved"
                            
                            wifi_data.append({
                                "SSID": ssid,
                                "Password": password,
                                "Authentication": "WPA/WPA2",
                                "Platform": "Linux"
                            })
                        except:
                            continue
            except:
                pass
        wpa_paths = [
            "/etc/wpa_supplicant/wpa_supplicant.conf",
            "/etc/wpa_supplicant.conf",
            os.path.expanduser("~/.wpa_supplicant.conf")
        ]
        
        for wpa_path in wpa_paths:
            if os.path.exists(wpa_path):
                try:
                    with open(wpa_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    networks = re.findall(r'network=\{([^}]+)\}', content, re.DOTALL)
                    
                    for network in networks:
                        ssid_match = re.search(r'ssid=["\'](.+?)["\']', network)
                        psk_match = re.search(r'psk=["\'](.+?)["\']', network)
                        
                        if ssid_match:
                            ssid = ssid_match.group(1).strip()
                            password = psk_match.group(1).strip() if psk_match else "No password"
                            
                            wifi_data.append({
                                "SSID": ssid,
                                "Password": password,
                                "Authentication": "WPA/WPA2",
                                "Platform": "Linux"
                            })
                except:
                    continue
        
        return wifi_data
    
    def get_macos_wifi(self):
        """Get saved Wi-Fi profiles on macOS"""
        try:
            # Get list of networks
            list_output = subprocess.run(
                ["networksetup", "-listpreferredwirelessnetworks", "en0"],
                capture_output=True,
                text=True,
                encoding='utf-8'
            )
            
            networks = []
            lines = list_output.stdout.split('\n')[1:]
            
            for line in lines:
                if line.strip():
                    networks.append(line.strip())
            
            wifi_data = []
            
            for network in networks:
                try:
                    password_output = subprocess.run(
                        ['security', 'find-generic-password', '-wa', network],
                        capture_output=True,
                        text=True,
                        encoding='utf-8'
                    )
                    
                    password = password_output.stdout.strip()
                    if "could not be found" in password or not password:
                        password = "Password not accessible"
                    
                    wifi_data.append({
                        "SSID": network,
                        "Password": password,
                        "Authentication": "Keychain",
                        "Platform": "macOS"
                    })
                    
                except:
                    wifi_data.append({
                        "SSID": network,
                        "Password": "Access denied (requires sudo)",
                        "Authentication": "Unknown",
                        "Platform": "macOS"
                    })
            
            return wifi_data
            
        except Exception as e:
            print(f"macOS Error: {e}")
            return []
    
    def get_wifi_profiles(self):
        """Get Wi-Fi profiles based on platform"""
        if self.platform.startswith('win'):
            return self.get_windows_wifi()
        elif self.platform.startswith('linux'):
            return self.get_linux_wifi()
        elif self.platform.startswith('darwin'):
            return self.get_macos_wifi()
        else:
            print(f"Unsupported platform: {self.platform}")
            return []
    
    def save_to_json(self, wifi_data, filename="wifi_backup.json"):
        """Save Wi-Fi data to JSON file"""
        try:
            data = {
                "export_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "platform": self.platform,
                "networks": wifi_data
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            
            return os.path.abspath(filename)
        except Exception as e:
            print(f"Error saving to JSON: {e}")
            return None
    
    def save_to_txt(self, wifi_data, filename="wifi_passwords.txt"):
        """Save Wi-Fi data to text file"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write("Wi-Fi Password Backup (Educational Use Only)\n")
                f.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Platform: {self.platform}\n")
                f.write("=" * 60 + "\n\n")
                
                for i, network in enumerate(wifi_data, 1):
                    f.write(f"Network {i}:\n")
                    f.write(f"  SSID: {network['SSID']}\n")
                    f.write(f"  Password: {network['Password']}\n")
                    f.write(f"  Authentication: {network.get('Authentication', 'Unknown')}\n")
                    f.write(f"  Platform: {network.get('Platform', 'Unknown')}\n")
                    f.write("-" * 40 + "\n")
            
            return os.path.abspath(filename)
        except Exception as e:
            print(f"Error saving to TXT: {e}")
            return None


class WiFiViewerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Wi-Fi Password Viewer - College Project")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        self.center_window()
        self.setup_styles()
        
        self.setup_ui()
        self.viewer = WiFiViewer()
    
    def center_window(self):
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{800}x{600}+{x}+{y}')
    
    def setup_styles(self):
        """Configure ttk styles"""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure('Header.TLabel', font=('Arial', 14, 'bold'))
        self.style.configure('Status.TLabel', background='#f0f0f0', relief='sunken')
        self.style.configure('Action.TButton', font=('Arial', 10), padding=6)
    
    def setup_ui(self):
        main_container = ttk.Frame(self.root, padding="10")
        main_container.pack(fill=tk.BOTH, expand=True)
        header_frame = ttk.Frame(main_container)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(
            header_frame, 
            text="📶 Wi-Fi Password Viewer", 
            style='Header.TLabel'
        ).pack(side=tk.LEFT)
        
        ttk.Label(
            header_frame, 
            text="Educational Tool - For Personal Use Only",
            font=('Arial', 9), 
            foreground='gray'
        ).pack(side=tk.LEFT, padx=(20, 0))
        button_frame = ttk.Frame(main_container)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(
            button_frame, 
            text="📡 Scan Networks", 
            command=self.scan_networks,
            style='Action.TButton'
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            button_frame, 
            text="💾 Export to JSON", 
            command=self.export_json,
            style='Action.TButton'
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            button_frame, 
            text="📄 Export to TXT", 
            command=self.export_txt,
            style='Action.TButton'
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            button_frame, 
            text="🗑️ Clear", 
            command=self.clear_output,
            style='Action.TButton'
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            button_frame, 
            text="ℹ️ About", 
            command=self.show_about,
            style='Action.TButton'
        ).pack(side=tk.RIGHT, padx=2)

        results_frame = ttk.LabelFrame(
            main_container, 
            text=" Saved Wi-Fi Networks ",
            padding=10
        )
        results_frame.pack(fill=tk.BOTH, expand=True)
        columns = ('#', 'SSID', 'Password', 'Authentication', 'Platform')
        self.tree = ttk.Treeview(
            results_frame, 
            columns=columns, 
            show='headings',
            height=15,
            selectmode='browse'
        )
        self.tree.heading('#', text='#')
        self.tree.heading('SSID', text='SSID/Network Name')
        self.tree.heading('Password', text='Password')
        self.tree.heading('Authentication', text='Authentication')
        self.tree.heading('Platform', text='Platform')
        self.tree.column('#', width=50, anchor='center')
        self.tree.column('SSID', width=200, anchor='w')
        self.tree.column('Password', width=180, anchor='w')
        self.tree.column('Authentication', width=150, anchor='w')
        self.tree.column('Platform', width=100, anchor='center')
        y_scrollbar = ttk.Scrollbar(
            results_frame, 
            orient=tk.VERTICAL, 
            command=self.tree.yview
        )
        x_scrollbar = ttk.Scrollbar(
            results_frame, 
            orient=tk.HORIZONTAL, 
            command=self.tree.xview
        )
        
        self.tree.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)
        self.tree.grid(row=0, column=0, sticky='nsew')
        y_scrollbar.grid(row=0, column=1, sticky='ns')
        x_scrollbar.grid(row=1, column=0, sticky='ew')
        results_frame.grid_rowconfigure(0, weight=1)
        results_frame.grid_columnconfigure(0, weight=1)
        self.status_var = tk.StringVar()
        self.status_var.set("Ready - Click 'Scan Networks' to begin")
        status_bar = ttk.Label(
            main_container, 
            textvariable=self.status_var,
            style='Status.TLabel',
            padding=5
        )
        status_bar.pack(fill=tk.X, pady=(10, 0))
    
    def scan_networks(self):
        """Scan for Wi-Fi networks"""
        self.clear_output()
        self.status_var.set("Scanning for saved Wi-Fi networks...")
        self.root.update_idletasks()
        progress_window = tk.Toplevel(self.root)
        progress_window.title("Scanning...")
        progress_window.geometry("300x100")
        progress_window.transient(self.root)
        progress_window.grab_set()
        progress_window.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (300 // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (100 // 2)
        progress_window.geometry(f"+{x}+{y}")
        
        ttk.Label(progress_window, text="Scanning networks...", font=('Arial', 11)).pack(pady=20)
        progress_bar = ttk.Progressbar(progress_window, mode='indeterminate', length=200)
        progress_bar.pack()
        progress_bar.start()
        networks = self.viewer.get_wifi_profiles()
        progress_bar.stop()
        progress_window.destroy()
        
        if not networks:
            messagebox.showinfo(
                "No Networks Found", 
                "No saved Wi-Fi networks were found.\n\n"
                "Possible reasons:\n"
                "1. No Wi-Fi networks are saved on this computer\n"
                "2. Administrator/root privileges may be required\n"
                "3. Your platform might not be fully supported"
            )
            self.status_var.set("No networks found")
            return
        for i, network in enumerate(networks, 1):
            self.tree.insert('', 'end', values=(
                i,
                network['SSID'],
                network['Password'],
                network.get('Authentication', 'Unknown'),
                network.get('Platform', 'Unknown')
            ))
        
        self.status_var.set(f"Found {len(networks)} network(s)")
        messagebox.showinfo(
            "Scan Complete", 
            f"Found {len(networks)} saved Wi-Fi network(s).\n\n"
            "Note: Passwords shown are only from YOUR computer."
        )
    
    def export_json(self):
        """Export to JSON file"""
        networks = self.get_current_networks()
        if not networks:
            messagebox.showwarning(
                "No Data", 
                "No networks to export.\nPlease scan for networks first."
            )
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[
                ("JSON files", "*.json"),
                ("All files", "*.*")
            ],
            initialfile="wifi_backup.json",
            title="Save as JSON"
        )
        
        if filename:
            saved_path = self.viewer.save_to_json(networks, filename)
            if saved_path:
                messagebox.showinfo(
                    "Export Successful", 
                    f"Data successfully saved to:\n{saved_path}"
                )
                self.status_var.set(f"Exported to {os.path.basename(saved_path)}")
    
    def export_txt(self):
        """Export to text file"""
        networks = self.get_current_networks()
        if not networks:
            messagebox.showwarning(
                "No Data", 
                "No networks to export.\nPlease scan for networks first."
            )
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ],
            initialfile="wifi_passwords.txt",
            title="Save as Text"
        )
        
        if filename:
            saved_path = self.viewer.save_to_txt(networks, filename)
            if saved_path:
                messagebox.showinfo(
                    "Export Successful", 
                    f"Data successfully saved to:\n{saved_path}"
                )
                self.status_var.set(f"Exported to {os.path.basename(saved_path)}")
    
    def get_current_networks(self):
        """Get networks from treeview"""
        networks = []
        for item in self.tree.get_children():
            values = self.tree.item(item)['values']
            networks.append({
                'SSID': values[1],
                'Password': values[2],
                'Authentication': values[3],
                'Platform': values[4]
            })
        return networks
    
    def clear_output(self):
        """Clear the treeview"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.status_var.set("Ready - Click 'Scan Networks' to begin")
    
    def show_about(self):
        """Show about dialog"""
        about_text = (
            "Wi-Fi Password Viewer\n"
            "Version 1.0\n\n"
            "Educational Tool for College Projects\n\n"
            "Purpose:\n"
            "- View saved Wi-Fi passwords on YOUR OWN computer\n"
            "- Recover forgotten passwords\n"
            "- Educational use only\n\n"
            "Legal Disclaimer:\n"
            "This tool should only be used on computers you own\n"
            "or have explicit permission to access.\n\n"
            "Developed for educational purposes."
        )
       
        messagebox.showinfo("About Wi-Fi Password Viewer", about_text)
def main():
    try:
        root = tk.Tk()
        try:
            root.iconbitmap(default='icon.ico')
        except:
            pass
        
        app = WiFiViewerGUI(root)
        root.mainloop()
        
    except Exception as e:
        error_msg = f"An error occurred:\n{str(e)}\n\nPlease make sure you have proper permissions."
        messagebox.showerror("Error", error_msg)
        print(f"Error: {e}")
if __name__ == "__main__":
    print(f"Starting on platform: {sys.platform}")
    main()