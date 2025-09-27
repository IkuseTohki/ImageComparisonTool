from PIL import Image, ImageTk, ImageChops

def _prepare_images_for_diff(img1, img2):
    """差分比較のために、2つの画像を同じサイズとカラーモードに統一します。"""
    # 画像2を画像1のサイズに合わせる
    if img1.size != img2.size:
        img2_resized = img2.resize(img1.size, Image.Resampling.LANCZOS)
    else:
        img2_resized = img2

    # 両方の画像をRGBモードに変換
    if img1.mode != 'RGB':
        img1 = img1.convert('RGB')
    if img2_resized.mode != 'RGB':
        img2_resized = img2_resized.convert('RGB')

    return img1, img2_resized

def _create_difference_image(img1, img2, diff_display_mode, difference_color):
    """'difference'モードの差分画像を生成します。"""
    # しきい値（20）を超える差分をマスクとして抽出
    diff_mask = ImageChops.difference(img1, img2).convert('L').point(lambda x: 255 if x > 20 else 0)
    
    if diff_display_mode == "overlay":
        # 元画像1に差分を重ねて表示
        diff_img = img1.copy()
        red_overlay = Image.new('RGB', img1.size, color=difference_color)
        diff_img.paste(red_overlay, (0,0), mask=diff_mask)
    elif diff_display_mode == "diff1":
        # 画像1の差分部分のみを抽出して表示
        diff_img = Image.new('RGBA', img1.size, (0, 0, 0, 0))
        img1_diff_part = img1.copy()
        img1_diff_part.putalpha(diff_mask)
        diff_img.paste(img1_diff_part, (0, 0), mask=img1_diff_part)
    elif diff_display_mode == "diff2":
        # 画像2の差分部分のみを抽出して表示
        diff_img = Image.new('RGBA', img1.size, (0, 0, 0, 0))
        img2_diff_part = img2.copy()
        img2_diff_part.putalpha(diff_mask)
        diff_img.paste(img2_diff_part, (0, 0), mask=img2_diff_part)
    else:
        # 不明なモードの場合は空白画像
        diff_img = Image.new('RGB', img1.size, color='white')
    
    return diff_img

def _create_extract_difference_image(img1, img2):
    """'extract_difference'モードの差分画像を生成します。"""
    # 差分を計算し、分かりやすくするために色を反転させる
    diff_img = ImageChops.difference(img1, img2)
    diff_img = ImageChops.invert(diff_img)
    return diff_img

def compare_images(path1, path2, mode, scale=1.0, diff_display_mode="overlay", difference_color="red"):
    """
    2つの画像を比較し、表示用のTkinter画像オブジェクトを生成します。

    指定されたモードに応じて差分画像を生成し、3つの画像（元画像1、元画像2、差分画像）を
    指定されたスケールでリサイズして返します。

    Args:
        path1 (str): 1つ目の画像のファイルパス。
        path2 (str): 2つ目の画像のファイルパス。
        mode (str): 比較モード。'difference', 'extract_difference', 'none'のいずれか。
        scale (float, optional): 表示画像の拡大・縮小率。デフォルトは1.0。
        diff_display_mode (str, optional): 'difference'モード時の差分表示方法。
            'overlay', 'diff1', 'diff2'のいずれか。デフォルトは"overlay"。
        difference_color (str, optional): 'overlay'モードで差分を強調する色。
            デフォルトは"red"。

    Returns:
        tuple[ImageTk.PhotoImage, ImageTk.PhotoImage, ImageTk.PhotoImage]:
            画像1、画像2、差分画像のTkinter表示用オブジェクトのタプル。
    """
    # 画像の読み込み
    img1_orig = Image.open(path1)
    img2_orig = Image.open(path2)

    # 表示用画像のスケール計算とリサイズ
    new_width1 = int(img1_orig.width * scale)
    new_height1 = int(img1_orig.height * scale)
    new_width2 = int(img2_orig.width * scale)
    new_height2 = int(img2_orig.height * scale)

    img1_display = img1_orig.resize((new_width1, new_height1), Image.Resampling.LANCZOS)
    img2_display = img2_orig.resize((new_width2, new_height2), Image.Resampling.LANCZOS)

    # Tkinter表示用オブジェクトへの変換
    img1_tk = ImageTk.PhotoImage(img1_display)
    img2_tk = ImageTk.PhotoImage(img2_display)

    # 比較モードに応じた差分画像の生成
    diff_img_original = None
    if mode in ('difference', 'extract_difference'):
        img1_ready, img2_ready = _prepare_images_for_diff(img1_orig, img2_orig)
        if mode == 'difference':
            diff_img_original = _create_difference_image(img1_ready, img2_ready, diff_display_mode, difference_color)
        elif mode == 'extract_difference':
            diff_img_original = _create_extract_difference_image(img1_ready, img2_ready)

    # 差分画像の表示準備
    if diff_img_original:
        # 最終的な差分画像を表示用にリサイズ
        diff_img_display = diff_img_original.resize((new_width1, new_height1), Image.Resampling.LANCZOS)
    else: # mode == 'none' または不明なモードの場合
        # 差分非表示モードの場合は、空白の画像を生成
        diff_img_display = Image.new('RGB', (new_width1, new_height1), color='lightgrey')

    diff_tk = ImageTk.PhotoImage(diff_img_display)

    return img1_tk, img2_tk, diff_tk
