# SVG 动画转 MP4

## 文件说明

- `合成动画-1200.svg` - SVG 动画主文件（含 SMIL 动画 + video）
- `video.mp4` - SVG 内嵌视频资源
- `convert-simple.js` - 转换脚本（极简方案）
- `package.json` - Node.js 依赖配置

## 环境要求

1. **Node.js** (v16+)
   - https://nodejs.org/

2. **FFmpeg**
   - macOS: `brew install ffmpeg`
   - Windows: https://ffmpeg.org/download.html
   - Ubuntu: `sudo apt install ffmpeg`

## 使用方法

### 1. 安装依赖

```bash
npm install
```

### 2. 运行转换

```bash
npm run convert
```

或

```bash
node convert-simple.js
```

### 3. 输出

生成 `合成动画-1200.mp4`（22秒，30fps，1200px宽）

## 原理

1. 用 Puppeteer 打开 SVG
2. SVG 自然播放（SMIL 动画 + Video）
3. 每 1/30 秒截图一帧
4. FFmpeg 合成 MP4

## 直接预览

在浏览器中打开 `合成动画-1200.svg` 即可查看动画效果。
