import tkinter as tk
from tkinter import filedialog, messagebox
import os
from PIL import Image, ImageTk
import tkinter.font as tkFont
import image_processing
import utils

class ImageComparator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("画像比較ツール")
        self.geometry("1200x800")

        self.settings = utils.load_config()

        self.folder1_path = tk.StringVar()
        self.folder2_path = tk.StringVar()
        self.comparison_mode = tk.StringVar(value=self.settings.get('DEFAULT', 'ComparisonMode', fallback='extract_difference'))
        self.font_size = tk.IntVar(value=self.settings.getint('DEFAULT', 'FontSize', fallback=14))
        self.difference_color = self.settings.get('DEFAULT', 'DifferenceColor', fallback='red')

        self.default_font = tkFont.nametofont("TkDefaultFont")
        self.default_font.configure(size=self.font_size.get())

        self.scale = 1.0
        self.current_path1 = None
        self.current_path2 = None

        self.diff_display_mode = tk.StringVar(value="overlay")

        # --- Menu Bar ---
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        mode_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Mode", menu=mode_menu)
        mode_menu.add_radiobutton(label="Overlay Difference", variable=self.comparison_mode, value='difference', command=self.on_mode_change)
        mode_menu.add_radiobutton(label="Show Difference Only", variable=self.comparison_mode, value='extract_difference', command=self.on_mode_change)
        mode_menu.add_radiobutton(label="Hide Difference", variable=self.comparison_mode, value='none', command=self.on_mode_change)

        font_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Font Size", menu=font_menu)
        font_menu.add_radiobutton(label="10", variable=self.font_size, value=10, command=self.update_font_size)
        font_menu.add_radiobutton(label="12", variable=self.font_size, value=12, command=self.update_font_size)
        font_menu.add_radiobutton(label="14", variable=self.font_size, value=14, command=self.update_font_size)

        # --- Top Frame for folder selection ---
        top_frame = tk.Frame(self)
        top_frame.pack(pady=10, padx=10, fill=tk.X)

        # Folder 1
        tk.Label(top_frame, text="フォルダ1:", font=self.default_font).pack(side=tk.LEFT)
        tk.Entry(top_frame, textvariable=self.folder1_path, width=50, font=self.default_font).pack(side=tk.LEFT, expand=True, fill=tk.X)
        tk.Button(top_frame, text="参照...", command=lambda: self.select_folder(self.folder1_path), font=self.default_font).pack(side=tk.LEFT, padx=5)

        # Folder 2
        tk.Label(top_frame, text="フォルダ2:", font=self.default_font).pack(side=tk.LEFT, padx=(20, 0))
        tk.Entry(top_frame, textvariable=self.folder2_path, width=50, font=self.default_font).pack(side=tk.LEFT, expand=True, fill=tk.X)
        tk.Button(top_frame, text="参照...", command=lambda: self.select_folder(self.folder2_path), font=self.default_font).pack(side=tk.LEFT, padx=5)
        tk.Button(top_frame, text="比較開始", command=self.find_common_images, font=self.default_font).pack(side=tk.LEFT)

        # --- Paned Window for resizable frames ---
        paned_window = tk.PanedWindow(self, orient=tk.HORIZONTAL, sashrelief=tk.RAISED)
        paned_window.pack(pady=10, padx=10, expand=True, fill=tk.BOTH)

        # --- File list ---
        list_frame = tk.Frame(paned_window)
        paned_window.add(list_frame, minsize=200)

        tk.Label(list_frame, text="共通の画像ファイル:", font=self.default_font).pack(anchor=tk.W)
        
        self.file_listbox = tk.Listbox(list_frame, width=40, font=self.default_font)
        self.file_listbox.pack(side=tk.LEFT, expand=True, fill=tk.Y)

        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox.config(yscrollcommand=scrollbar.set)
        self.file_listbox.bind('<<ListboxSelect>>', self.on_file_select)

        # --- Image display ---
        image_frame = tk.Frame(paned_window)
        paned_window.add(image_frame)

        # --- Shared Scrollbars ---
        y_scrollbar = tk.Scrollbar(image_frame, orient=tk.VERTICAL, command=self._scroll_y)
        y_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        x_scrollbar = tk.Scrollbar(image_frame, orient=tk.HORIZONTAL, command=self._scroll_x)
        x_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        # --- Image Paned Window ---
        image_paned_window = tk.PanedWindow(image_frame, orient=tk.HORIZONTAL, sashrelief=tk.RAISED)
        image_paned_window.pack(expand=True, fill=tk.BOTH)

        self.img_canvas1, _, img_frame1 = self.create_image_display(image_paned_window, "画像1 (フォルダ1)")
        image_paned_window.add(img_frame1, stretch="always")

        self.img_canvas2, _, img_frame2 = self.create_image_display(image_paned_window, "画像2 (フォルダ2)")
        image_paned_window.add(img_frame2, stretch="always")

        self.diff_canvas, self.diff_text_label, diff_frame = self.create_image_display(image_paned_window, "差分 (Overlay)")
        image_paned_window.add(diff_frame, stretch="always")

        self.img_canvas1.config(xscrollcommand=x_scrollbar.set, yscrollcommand=y_scrollbar.set)
        self.img_canvas2.config(xscrollcommand=x_scrollbar.set, yscrollcommand=y_scrollbar.set)
        self.diff_canvas.config(xscrollcommand=x_scrollbar.set, yscrollcommand=y_scrollbar.set)

        # --- Radiobuttons for diff display ---
        diff_options_frame = tk.Frame(self)
        diff_options_frame.pack(pady=5)

        tk.Radiobutton(diff_options_frame, text="重ねて表示", variable=self.diff_display_mode, value="overlay", command=self.on_file_select, font=self.default_font).pack(side=tk.LEFT)
        tk.Radiobutton(diff_options_frame, text="画像1の差分", variable=self.diff_display_mode, value="diff1", command=self.on_file_select, font=self.default_font).pack(side=tk.LEFT)
        tk.Radiobutton(diff_options_frame, text="画像2の差分", variable=self.diff_display_mode, value="diff2", command=self.on_file_select, font=self.default_font).pack(side=tk.LEFT)

        # --- Zoom controls ---
        zoom_frame = tk.Frame(self)
        zoom_frame.pack(pady=5)

        tk.Button(zoom_frame, text="-", command=self.zoom_out, font=self.default_font).pack(side=tk.LEFT, padx=5)
        self.scale_label = tk.Label(zoom_frame, text=f"{self.scale*100:.0f}%", font=self.default_font)
        self.scale_label.pack(side=tk.LEFT)
        tk.Button(zoom_frame, text="+", command=self.zoom_in, font=self.default_font).pack(side=tk.LEFT, padx=5)

    def on_mode_change(self):
        mode = self.comparison_mode.get()
        if mode == 'difference':
            self.diff_text_label.config(text="差分 (Overlay)")
        elif mode == 'extract_difference':
            self.diff_text_label.config(text="差分 (Difference Only)")
        else:
            self.diff_text_label.config(text="差分 (Hidden)")
        self.on_file_select()

    def update_font_size(self):
        self.default_font.configure(size=self.font_size.get())

    def create_image_display(self, parent, label_text):
        """
        画像表示用のUIコンポーネントを作成します。

        タイトルラベルとキャンバスを含むフレームを生成します。

        Args:
            parent (tk.Widget): このUIコンポーネントを配置する親ウィジェット。
            label_text (str): 表示エリアの上部に表示するタイトルテキスト。

        Returns:
            tuple[tk.Canvas, tk.Label, tk.Frame]: 
                作成されたキャンバス、タイトルラベル、そしてそれらをまとめる外側フレームのタプル。
        """
        # 全体をまとめるための外側フレーム
        outer_frame = tk.Frame(parent)

        # 画像エリアのタイトルを表示するラベル
        label = tk.Label(outer_frame, text=label_text, font=self.default_font)
        label.pack(pady=5)

        # キャンバスを配置するフレーム
        canvas_frame = tk.Frame(outer_frame)
        canvas_frame.pack(expand=True, fill=tk.BOTH)

        # 画像を描画するキャンバス
        canvas = tk.Canvas(canvas_frame, bg="lightgrey")
        canvas.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)

        return canvas, label, outer_frame

    def on_file_select(self, event=None):
        selection = self.file_listbox.curselection()
        if not selection:
            return

        selected_file = self.file_listbox.get(selection[0])
        
        dir1 = self.folder1_path.get()
        dir2 = self.folder2_path.get()

        if not (dir1 and dir2) or not os.path.isdir(dir1) or not os.path.isdir(dir2):
            messagebox.showwarning("警告", "有効なフォルダを2つ選択してください。")
            return

        self.current_path1 = os.path.join(dir1, selected_file)
        self.current_path2 = os.path.join(dir2, selected_file)

        self.compare_and_display_images(self.current_path1, self.current_path2)

    def compare_and_display_images(self, path1, path2):
        try:
            img1_tk, img2_tk, diff_tk = image_processing.compare_images(
                path1, 
                path2, 
                self.comparison_mode.get(), 
                self.scale,
                diff_display_mode=self.diff_display_mode.get(),
                difference_color=self.difference_color
            )
            self.img1_tk = img1_tk
            self.img2_tk = img2_tk
            self.diff_tk = diff_tk

            self.img_canvas1.delete("all")
            self.img_canvas1.create_image(0, 0, anchor=tk.NW, image=self.img1_tk)
            self.img_canvas1.config(scrollregion=self.img_canvas1.bbox("all"))

            self.img_canvas2.delete("all")
            self.img_canvas2.create_image(0, 0, anchor=tk.NW, image=self.img2_tk)
            self.img_canvas2.config(scrollregion=self.img_canvas2.bbox("all"))

            self.diff_canvas.delete("all")
            self.diff_canvas.create_image(0, 0, anchor=tk.NW, image=self.diff_tk)
            self.diff_canvas.config(scrollregion=self.diff_canvas.bbox("all"))
        except FileNotFoundError as e:
            messagebox.showerror("ファイルエラー", f"ファイルが見つかりません:\n{e.filename}")
        except Exception as e:
            messagebox.showerror("画像エラー", f"画像の読み込みまたは比較中にエラーが発生しました:\n{e}")

    def zoom_in(self):
        self.scale *= 1.1
        self.scale_label.config(text=f"{self.scale*100:.0f}%")
        if self.current_path1 and self.current_path2:
            self.compare_and_display_images(self.current_path1, self.current_path2)

    def zoom_out(self):
        self.scale /= 1.1
        self.scale_label.config(text=f"{self.scale*100:.0f}%")
        if self.current_path1 and self.current_path2:
            self.compare_and_display_images(self.current_path1, self.current_path2)

    def _scroll_x(self, *args):
        """3つのキャンバスを水平方向に同時にスクロールする"""
        self.img_canvas1.xview(*args)
        self.img_canvas2.xview(*args)
        self.diff_canvas.xview(*args)

    def _scroll_y(self, *args):
        """3つのキャンバスを垂直方向に同時にスクロールする"""
        self.img_canvas1.yview(*args)
        self.img_canvas2.yview(*args)
        self.diff_canvas.yview(*args)

    def select_folder(self, path_var):
        folder_path = filedialog.askdirectory()
        if folder_path:
            path_var.set(folder_path)

    def find_common_images(self, event=None):
        dir1 = self.folder1_path.get()
        dir2 = self.folder2_path.get()

        if not (dir1 and dir2):
            messagebox.showerror("エラー", "2つのフォルダを選択してください。")
            return

        try:
            common_images = utils.find_common_images(dir1, dir2)
            self.file_listbox.delete(0, tk.END)

            if not common_images:
                self.file_listbox.insert(tk.END, "共通の画像ファイルはありません。")
            else:
                for image_file in common_images:
                    self.file_listbox.insert(tk.END, image_file)

        except FileNotFoundError as e:
            messagebox.showerror("エラー", f"フォルダが見つかりません:\n{e.filename}")
        except Exception as e:
            messagebox.showerror("エラー", f"エラーが発生しました:\n{e}")