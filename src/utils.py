import os
import configparser

def find_common_images(dir1, dir2):
    files1 = set(os.listdir(dir1))
    files2 = set(os.listdir(dir2))
    common_files = sorted(list(files1 & files2))

    image_extensions = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')
    common_images = [f for f in common_files if f.lower().endswith(image_extensions)]
    
    return common_images

def load_config():
    config = configparser.ConfigParser()
    config.read('settings.ini', encoding='utf-8')
    return config