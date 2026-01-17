import os
import sys
import torch
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from threading import Thread
import datetime
import moviepy as mp # 注意: 新版moviepy引用方式可能略有不同，保持兼容
import re

# 导入原有的 Roformer 加载器
from bsroformer import Roformer_Loader

# ================= 配置区 =================
THEME_COLOR = {
    "bg": "#2b2b2b",          # 深灰背景
    "fg": "#ffffff",          # 白色文字
    "accent": "#4CAF50",      # 绿色主色调
    "accent_hover": "#45a049",# 悬停绿色
    "secondary": "#555555",   # 次要按钮灰色
    "sec_hover": "#666666",   # 次要按钮悬停
    "bar_bg": "#404040",      # 进度条槽颜色
    "text_gray": "#aaaaaa"    # 灰色说明文字
}

# ================= 自定义控件 =================

class RoundedButton(tk.Canvas):
    """自定义圆角按钮，支持悬停效果"""
    def __init__(self, parent, width=120, height=40, corner_radius=20, 
                 text="", bg_color=THEME_COLOR["accent"], hover_color=THEME_COLOR["accent_hover"], 
                 text_color="white", command=None):
        super().__init__(parent, width=width, height=height, bg=parent["bg"], highlightthickness=0)
        
        self.command = command
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text = text
        self.width = width
        self.height = height
        self.radius = corner_radius
        
        # 绘制圆角矩形和文字
        self.rect = self.create_rounded_rect(0, 0, width, height, self.radius, self.bg_color)
        self.text_item = self.create_text(width/2, height/2, text=self.text, fill=text_color, font=("Arial", 10, "bold"))
        
        # 绑定事件
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
        
        # 状态控制
        self.state = "normal"

    def create_rounded_rect(self, x1, y1, x2, y2, r, color):
        points = [
            x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y1+r, 
            x2, y2-r, x2, y2-r, x2, y2, x2-r, y2, x2-r, y2, x1+r, y2, x1+r, y2, 
            x1, y2, x1, y2-r, x1, y2-r, x1, y1+r, x1, y1+r, x1, y1
        ]
        return self.create_polygon(points, smooth=True, fill=color)

    def on_enter(self, event):
        if self.state == "normal":
            self.itemconfig(self.rect, fill=self.hover_color)

    def on_leave(self, event):
        if self.state == "normal":
            self.itemconfig(self.rect, fill=self.bg_color)

    def on_click(self, event):
        if self.state == "normal" and self.command:
            self.command()

    def config(self, **kwargs):
        # 简单的状态模拟，用于禁用按钮
        if "state" in kwargs:
            self.state = kwargs["state"]
            if self.state == "disabled":
                self.itemconfig(self.rect, fill="#444444") # 禁用色
            else:
                self.itemconfig(self.rect, fill=self.bg_color)
        if "text" in kwargs: # 支持动态修改文字
             self.itemconfig(self.text_item, text=kwargs["text"])


class ConsoleRedirector:
    """控制台重定向类 (保持不变)"""
    def __init__(self, text_widget_updater, original_stream):
        self.text_widget_updater = text_widget_updater
        self.original_stream = original_stream

    def write(self, text):
        self.original_stream.write(text)
        self.original_stream.flush()
        match = re.search(r'(\d+)%', text)
        if match:
            try:
                percent = int(match.group(1))
                self.text_widget_updater(percent)
            except ValueError:
                pass

    def flush(self):
        self.original_stream.flush()


class SimpleUVRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("UVR5 分离器 (Roformer)")
        self.root.geometry("520x450")
        self.root.configure(bg=THEME_COLOR["bg"]) # 设置主窗口背景
        
        self.weight_root = "uvr5\\uvr5_weights"
        self.model_name = "model_bs_roformer_ep_317_sdr_12.9755"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.is_half = True if self.device == "cuda" else False
        
        self.init_style()
        self.init_gui()

    def init_style(self):
        """配置 ttk 样式以适应深色主题"""
        style = ttk.Style()
        style.theme_use('clam') # clam 主题更容易自定义颜色
        
        # 配置进度条样式
        style.configure("Horizontal.TProgressbar",
                        troughcolor=THEME_COLOR["bar_bg"], # 槽背景
                        background=THEME_COLOR["accent"],  # 进度条颜色
                        lightcolor=THEME_COLOR["accent"], 
                        darkcolor=THEME_COLOR["accent"],
                        bordercolor=THEME_COLOR["bg"])

    def init_gui(self):
        # 1. 标题区
        header_frame = tk.Frame(self.root, bg=THEME_COLOR["bg"])
        header_frame.pack(pady=(20, 10))
        
        tk.Label(header_frame, text="UVR5 自动人声分离", font=("Microsoft YaHei", 16, "bold"), 
                 bg=THEME_COLOR["bg"], fg=THEME_COLOR["fg"]).pack()
        
        device_color = "#00ff00" if self.device == "cuda" else "#ffaa00"
        tk.Label(header_frame, text=f"设备: {self.device.upper()}   |   模型: Roformer_317", 
                 bg=THEME_COLOR["bg"], fg=THEME_COLOR["text_gray"], font=("Arial", 9)).pack(pady=5)

        # 2. 文件展示区 (增加一个边框容器)
        file_frame = tk.LabelFrame(self.root, text="  文件列表  ", bg=THEME_COLOR["bg"], fg=THEME_COLOR["text_gray"], bd=1, relief="solid")
        file_frame.pack(pady=10, padx=30, fill=tk.X)
        
        self.file_label = tk.Label(file_frame, text="暂无文件，请先选择...", wraplength=420, 
                                   bg=THEME_COLOR["bg"], fg=THEME_COLOR["accent"], font=("Microsoft YaHei", 10))
        self.file_label.pack(pady=15, padx=10)

        # 3. 进度条区
        progress_frame = tk.Frame(self.root, bg=THEME_COLOR["bg"])
        progress_frame.pack(fill=tk.X, padx=30, pady=10)

        # 当前文件
        tk.Label(progress_frame, text="当前任务:", bg=THEME_COLOR["bg"], fg=THEME_COLOR["fg"], font=("Microsoft YaHei", 9)).pack(anchor=tk.W)
        self.current_progress_val = tk.DoubleVar()
        self.current_pb = ttk.Progressbar(progress_frame, orient="horizontal", length=100, mode="determinate", variable=self.current_progress_val)
        self.current_pb.pack(fill=tk.X, pady=(2, 10))

        # 总进度
        tk.Label(progress_frame, text="总体进度:", bg=THEME_COLOR["bg"], fg=THEME_COLOR["fg"], font=("Microsoft YaHei", 9)).pack(anchor=tk.W)
        self.total_progress_val = tk.DoubleVar()
        self.total_pb = ttk.Progressbar(progress_frame, orient="horizontal", length=100, mode="determinate", variable=self.total_progress_val)
        self.total_pb.pack(fill=tk.X, pady=(2, 5))

        # 4. 按钮区 (使用 Grid 布局来放置自定义圆角按钮)
        btn_frame = tk.Frame(self.root, bg=THEME_COLOR["bg"])
        btn_frame.pack(pady=20)

        # 自定义圆角按钮 1: 选择文件 (灰色风格)
        self.btn_select = RoundedButton(btn_frame, width=140, height=40, text="选择文件", 
                                        bg_color=THEME_COLOR["secondary"], hover_color=THEME_COLOR["sec_hover"],
                                        command=self.select_files)
        self.btn_select.pack(side=tk.LEFT, padx=15)

        # 自定义圆角按钮 2: 开始处理 (绿色风格)
        self.btn_convert = RoundedButton(btn_frame, width=140, height=40, text="开始处理", 
                                         bg_color=THEME_COLOR["accent"], hover_color=THEME_COLOR["accent_hover"],
                                         command=self.start_thread)
        self.btn_convert.config(state="disabled") # 初始禁用
        self.btn_convert.pack(side=tk.LEFT, padx=15)

        # 5. 底部状态栏 (融入背景)
        self.status_var = tk.StringVar(value="等待指令...")
        status_bar = tk.Label(self.root, textvariable=self.status_var, 
                              bg="#222222", fg="#888888", font=("Arial", 8),
                              bd=0, anchor=tk.W, padx=10, pady=5)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.selected_paths = []

    def select_files(self):
        files = filedialog.askopenfilenames(title="选择音频/视频文件", filetypes=[("媒体文件", "*.wav *.mp3 *.flac *.m4a *.mp4 *.avi *.mov *.mkv")])
        if files:
            self.selected_paths = list(files)
            count = len(files)
            # 更新文字显示，只显示前两个文件名防止太长
            display_text = f"已选中 {count} 个文件:\n"
            if count > 0: display_text += os.path.basename(files[0])
            if count > 1: display_text += f"\n{os.path.basename(files[1])}"
            if count > 2: display_text += f"\n... 等共 {count} 个"
            
            self.file_label.config(text=display_text, fg=THEME_COLOR["fg"])
            self.btn_convert.config(state="normal") # 激活圆角按钮
            self.status_var.set(f"准备就绪: {count} 个文件")
            self.current_progress_val.set(0)
            self.total_progress_val.set(0)

    def start_thread(self):
        Thread(target=self.process_conversion, daemon=True).start()

    def update_current_bar(self, percent):
        self.current_progress_val.set(percent)
        self.root.update_idletasks()

    def process_conversion(self):
        self.btn_convert.config(state="disabled")
        self.btn_select.config(state="disabled")
        
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        sys.stdout = ConsoleRedirector(self.update_current_bar, original_stdout)
        sys.stderr = ConsoleRedirector(self.update_current_bar, original_stderr)

        try:
            self.status_var.set("正在加载模型 (这可能需要几秒)...")
            model_path = os.path.join(self.weight_root, self.model_name + ".ckpt")
            config_path = os.path.join(self.weight_root, self.model_name + ".yaml")
            
            pre_fun = Roformer_Loader(
                model_path=model_path,
                config_path=config_path,
                device=self.device,
                is_half=self.is_half
            )

            total_files = len(self.selected_paths)

            for i, path in enumerate(self.selected_paths):
                current_total_percent = (i / total_files) * 100
                self.total_progress_val.set(current_total_percent)
                self.current_progress_val.set(0)
                
                original_full_name = os.path.basename(path)
                name_without_ext = os.path.splitext(original_full_name)[0]
                ext = os.path.splitext(original_full_name)[1].lower()
                
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                unique_identity = f"{name_without_ext}_{timestamp}"
                
                self.status_var.set(f"正在处理 ({i+1}/{total_files}): {original_full_name}")
                output_dir = os.path.join(os.path.dirname(path), "separated")
                os.makedirs(output_dir, exist_ok=True)
                processing_mp3 = os.path.join(output_dir, f"{unique_identity}.mp3")

                try:
                    self.current_progress_val.set(5) 
                    if ext in [".mp4", ".avi", ".mov", ".mkv"]:
                        clip = mp.VideoFileClip(path)
                        clip.audio.write_audiofile(processing_mp3, logger=None)
                        clip.close()
                    else:
                        os.system(f'ffmpeg -i "{path}" -vn -ar 44100 -ac 2 -ab 192k -y "{processing_mp3}"')

                    pre_fun._path_audio_(processing_mp3, output_dir, output_dir, "mp3")

                    if os.path.exists(processing_mp3):
                        os.remove(processing_mp3)
                        
                    self.status_var.set(f"完成: {name_without_ext}")
                    self.current_progress_val.set(100)

                except Exception as e:
                    print(f"Error: {e}")
                    self.status_var.set(f"出错: {original_full_name}")
                    continue

            self.total_progress_val.set(100)
            self.status_var.set("全部任务完成！")
            messagebox.showinfo("完成", f"已处理 {total_files} 个文件")

        except Exception as e:
            self.status_var.set("发生致命错误")
            messagebox.showerror("错误", f"程序崩溃: {str(e)}")
        finally:
            sys.stdout = original_stdout
            sys.stderr = original_stderr
            self.btn_convert.config(state="normal")
            self.btn_select.config(state="normal")
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleUVRApp(root)
    root.mainloop()