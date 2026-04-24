#!/usr/bin/env python3
"""
SVG 动画转 MP4 - 双层合成方案
1. 截图 SVG 动画（video 区域用占位符）
2. 用 FFmpeg overlay 叠加 video.mp4
"""

import os
import time
import subprocess
import shutil
from pathlib import Path
from PIL import Image

CONFIG = {
    'fps': 30,
    'duration': 22,
    'width': 1200,
    'height': 916,
}

TOTAL_FRAMES = CONFIG['fps'] * CONFIG['duration']
FRAME_INTERVAL = 1.0 / CONFIG['fps']

def find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except:
        pass
    
    for cmd in ['ffmpeg', '/usr/local/bin/ffmpeg', '/opt/homebrew/bin/ffmpeg']:
        try:
            subprocess.run([cmd, '-version'], capture_output=True, check=True)
            return cmd
        except:
            continue
    return None

def main():
    ffmpeg_path = find_ffmpeg()
    if not ffmpeg_path:
        print('✗ 未找到 FFmpeg')
        return
    
    print(f'使用 FFmpeg: {ffmpeg_path}')
    
    svg_file = Path('./合成动画-1200.svg')
    if not svg_file.exists():
        print('✗ 找不到 合成动画-1200.svg')
        return
    
    tmp_dir = Path(f'.tmp-frames-{int(time.time() * 1000)}')
    tmp_dir.mkdir(exist_ok=True)
    
    print(f'========================================')
    print(f'SVG 动画转 MP4')
    print(f'========================================')
    print(f'时长: {CONFIG["duration"]}s')
    print(f'帧率: {CONFIG["fps"]}fps')
    print(f'总帧数: {TOTAL_FRAMES}')
    print(f'========================================\n')
    
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--window-size=1440,1250')
    chrome_options.add_argument('--hide-scrollbars')
    chrome_options.binary_location = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.set_window_size(1440, 1250)
    
    # 读取并处理 SVG（替换 video foreignObject）
    svg_content = svg_file.read_text()
    # 将 video foreignObject 替换为占位矩形
    svg_content = svg_content.replace(
        'opacity="0"\n\t\t<animate attributeName="opacity" from="0" to="1" dur="0.3s" fill="freeze" begin="loop.begin+10.8s" onbegin="var v=document.getElementById(\'s2_main-video\');if(v)v.play();"/>',
        'opacity="0"\n\t\t<animate attributeName="opacity" from="0" to="1" dur="0.3s" fill="freeze" begin="loop.begin+10.8s"/>'
    )
    # 替换 video 标签为黑色矩形
    svg_content = svg_content.replace(
        '<video id="s2_main-video" src="./video.mp4" muted="muted" playsinline="playsinline" preload="auto" style="width:100%;height:100%;object-fit:cover;display:block;" loop="loop"/>',
        '<rect width="100%" height="100%" fill="#000"/>'
    )
    
    # 保存临时 SVG
    tmp_svg = tmp_dir / 'temp.svg'
    tmp_svg.write_text(svg_content)
    
    # 加载 SVG
    svg_path = tmp_svg.resolve()
    print(f'加载 SVG: {svg_path}')
    driver.get(f'file://{svg_path}')
    
    # 初始化
    print('初始化...')
    time.sleep(1)
    
    driver.execute_script("""
        var svg = document.querySelector('svg');
        if (svg) {
            svg.pauseAnimations();
            svg.setCurrentTime(0);
        }
    """)
    time.sleep(0.5)
    
    # 录制
    print('开始录制...')
    start_time = time.time()
    
    for i in range(TOTAL_FRAMES):
        t = i / CONFIG['fps']
        
        driver.execute_script(f"""
            var svg = document.querySelector('svg');
            if (svg) svg.setCurrentTime({t});
        """)
        
        screenshot_path = tmp_dir / f'frame_{i:04d}.png'
        driver.save_screenshot(str(screenshot_path))
        
        img = Image.open(screenshot_path)
        if img.size[1] > 1100:
            img = img.crop((0, 0, 1440, 1100))
            img.save(screenshot_path)
        
        elapsed = time.time() - start_time
        target_time = (i + 1) * FRAME_INTERVAL
        wait_time = max(0, target_time - elapsed)
        if wait_time > 0:
            time.sleep(wait_time)
        
        if (i + 1) % 30 == 0:
            print(f'  {(i+1)/CONFIG["fps"]:.1f}s / {CONFIG["duration"]}s')
    
    driver.quit()
    
    # 步骤 1: 合成基础动画
    print('\n步骤 1: 合成基础动画...')
    base_mp4 = tmp_dir / 'base.mp4'
    subprocess.run([
        ffmpeg_path, '-y',
        '-framerate', str(CONFIG['fps']),
        '-i', str(tmp_dir / 'frame_%04d.png'),
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-crf', '18',
        str(base_mp4)
    ], check=True)
    
    # 步骤 2: 叠加 video.mp4 (从 10.8s 开始)
    print('\n步骤 2: 叠加视频...')
    output_file = './合成动画-1200.mp4'
    overlay_cmd = (
        f'"{ffmpeg_path}" -y '
        f'-i "{base_mp4}" '
        f'-i "./video.mp4" '
        f'-filter_complex "[0:v][1:v] overlay=480:148:enable=between(t,10.8,22) [v]" '
        f'-map "[v]" '
        f'-c:v libx264 '
        f'-pix_fmt yuv420p '
        f'-crf 18 '
        f'-movflags +faststart '
        f'"{output_file}"'
    )
    subprocess.run(overlay_cmd, shell=True, check=True)
    
    # 清理
    shutil.rmtree(tmp_dir)
    
    size_mb = os.path.getsize(output_file) / 1024 / 1024
    print(f'\n✓ 转换完成!')
    print(f'  文件: {output_file}')
    print(f'  大小: {size_mb:.2f}MB')
    print(f'  时长: {CONFIG["duration"]}s')

if __name__ == '__main__':
    main()
