# 太空电梯　MOSS Space Elevator

**B 站 · 喵车王CartLord**　　合作联系 [61564830@qq.com](mailto:61564830@qq.com)

[**下载完整工程 ZIP**](https://github.com/MkMilk233/MOSS-Space-Elevator/releases/download/v1.0.0/MOSS-Space-Elevator-v1.0.0.zip)　·　[**14 页设定集 PDF**](https://github.com/MkMilk233/MOSS-Space-Elevator/releases/download/v1.0.0/MOSS-Space-Elevator-Artbook.pdf)　·　[发行说明与文件校验](https://github.com/MkMilk233/MOSS-Space-Elevator/releases/tag/v1.0.0)

![两舱交会](design/Cover.jpg)

[字标与版式](docs/Graphics.md)　·　[摄影与合成](docs/Filming.md)　·　[十轨音效](docs/Sound.md)　·　[授权与署名](NOTICE.md)

03 号舱正沿导索上行。第 8 秒，失控的 07 号舱从隔壁通道坠落。

正片长 27 秒，横竖两版各有两段从喷管旁向下看的监控画面。横版继续播放同一段动作的合成拆解，镜头从白模逐步过渡到成片。

这是受《流浪地球》启发的独立影迷短片工程。四套 Blender 场景保留几何、动画、材质和相机。地球、烟尘、喷流、远处残骸、运动光学和最后的印片在合成阶段完成。没有剪入原电影、预告或片方设定集。公开版移除了片方标识和商业配乐。模型比例和事故情节属于本片创作。

## 怎样打开工程

**只想看模型或出图**　下载上方的完整工程 ZIP，解压后打开 `scenes` 目录。四套 Blender 场景、地球贴图、字体、设计图与代码都在包里。

**使用 Git 或 Code → Download ZIP**　仓库保留所有脚本、着色器和图稿预览。模型和高分辨率素材在同一版本的发行包里。进入仓库根目录，用 Python 3.12 执行以下两行。第一行从 GitHub Releases 下载发行包，核对 SHA-256 后只补齐缺少的数据文件，保留本机改动。第二行核对工程清单。

```shell
python get_assets.py
python verify16.py
```

如果网络受限，或已有完整工程压缩包，可用 `python get_assets.py "MOSS-Space-Elevator-v1.0.0.zip"` 从本地补齐素材，无需重复下载。下载的模型和素材不纳入 Git 跟踪。修改模型前请另存新文件，便于保留自己的版本。

## 先打开场景

直接用 Blender 打开 `scenes/chase16.blend` 就能看模型。编辑前另存一份。只看结构与尺寸时，打开 [14 页设定集](https://github.com/MkMilk233/MOSS-Space-Elevator/releases/download/v1.0.0/MOSS-Space-Elevator-Artbook.pdf) 即可。图册的轴测图、剖面和剧照均取自去除涂装标识的公开场景。

| 场景 | 用途 | 画幅 |
| --- | --- | --- |
| `main16.blend` | 稳定的主镜，便于读清空间关系 | 3840 × 1728 |
| `chase16.blend` | 失序版，交会时急转，越顶后回望天港 | 3840 × 1728 |
| `mobile16.blend` | 竖幅独立焦距、滚转和下视机位 | 1440 × 2560 |
| `haven16.blend` | 接应支线，末段转向抢修编队 | 3840 × 1728 |

![左列为离架、交会与越顶后的回望，右侧为竖幅上行](design/Camera.png)

左列从上至下为失序版第 31、210、647 帧。右侧为竖幅摄影机第 287 帧。四幅均取自公开工程的连续主镜，未加入监控画面。可以只渲染其中一帧，与图中对应位置核对。

## 在本机检查

制作环境为 Windows、Blender 5.1.1、Python 3.12 和 FFmpeg 8.1.1。把 `ffmpeg` 和 `ffprobe` 放在 PATH 中。下列 PowerShell 示例在工程根目录运行，`$bl` 指向本机 Blender。外部脚本在独立虚拟环境内运行，Blender 使用其内置解释器。

```powershell
$bl = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 5.1/blender.exe'
python -m venv .venv
$py = '.venv/Scripts/python.exe'
& $py -m pip install -r requirements.txt
& $py verify16.py --blender "$bl" --tools --motion
& $py render16.py chase 209-211 --phase inspect --engine cpu --blender "$bl"
```

`python verify16.py` 仅用标准库核验交付清单。已修改源码时可用 `--skip-hash --motion` 单独检查运动数据。`inspect` 会实际打开场景、计算指定相机和轿厢姿态，不写出底片。

## 渲染第一个镜头

第一次建议拍两舱擦身的第 210 帧。这个时间点避开发射井，也在站体泄漏网格启用以前，可以直接成像。

```powershell
& $py render16.py chase 210 --breakdown --preview --blender "$bl"
```

查看 `work/chase/frames/A043.tif` 和 `work/chase/breakdown/model/0210.tif`，可以并排比较同机位成片和几何白模。

执行 `& $py verify16.py --compare work`，会在工作盘中查找上图的四个时刻。只比较已经渲染出的帧。程序将 16 位主镜缩至图中尺寸，列出 0 至 255 范围内的平均绝对差和第 99 百分位差。更换显卡或采样方法会产生小幅差异。使用自定义工作盘时，把 `work` 换成实际的 `--root` 目录。

要看离架，则需重建发射场的两组网格。流体和最终合成都需要桌面 OpenGL 4.3。默认 Cycles 使用 OptiX，可以指定 `--engine cpu` 或 `--engine hip --hip-name Radeon`。CPU 选项只切换 Cycles。

```powershell
& $py rebuildflow16.py --proof --blender "$bl"
& $py rebuildflow16.py deluge jet --blender "$bl"
& $py render16.py chase 31 --breakdown --preview --blender "$bl"
```

低分辨率试算存到 `work/flow-test`，与正片缓存隔离。正式的发射场网格放在 `sim3` 与 `jet`。轨道段还需要 `station`。如果只需结构图，跳过流体，执行下节图录命令即可。

```powershell
& $py rebuildflow16.py station --blender "$bl"
& $py rebuildflow16.py --check
& $py render16.py chase 209-211 --breakdown --preview --blender "$bl"
& $py render16.py mobile 286-288 --breakdown --preview --blender "$bl"
```

## 整片与幕后

每个机位为 24 fps，共 648 帧。程序按输出帧自动补拍相邻快门样本。先用小范围确认输出，再渲染全段。仅横版一条 16 位 RGB 序列约 25.8 GB，全套白模、分层、底片和音画母版需要更多空间。可用 `--root` 指向独立工作盘。

```powershell
& $py render16.py chase all --breakdown --blender "$bl"
& $py premiere16.py chase --check
& $py premiere16.py chase --codec hevc
```

最后一条命令直接读取 16 位帧，在 `out` 生成一条 62.75 秒影片。正片结束后淡出，接入章节页和等长的合成拆解。结尾从燃烧的空间站翻到横排祝福。默认静音。声音与标题设置见[声音说明](docs/Sound.md)。竖屏只输出正片。监控有独立轨道，横竖两版都保留完整主镜。渲染与剪辑请使用同一个 `--root`。

```powershell
& $py premiere16.py chase --main-only --continuous
& $py render16.py mobile all --blender "$bl"
& $py premiere16.py mobile --codec h264
```

## 重印设定集与封面

```powershell
& $py book17.py
& $py keyart17.py
```

这两个命令可以直接使用随附的设计素材。图册写入 `out/Structures.pdf`。封面输出 16 位 TIFF 和 1920 像素宽的 JPEG。运行 `keyart17.py --crop 43` 或 `--crop book` 可以切换构图。封面需要 OpenGL 4.3。

修改三维模型后，可用 `artpress16.py --blender "$bl" --width 3904 --samples 244 --threads 3` 重新拍摄插图。仅更新分解图时，在命令末尾加 `explode --force`，然后执行 `book17.py`。排版优先读取 `atlas/print` 中重渲的同名插图。线稿、测量值、切面与引线跟随当前设计，改动结构后请核对位置。

`timeline17.py` 是 Blender 剪辑工程的装配脚本，使用本地交付的母版及音轨。公开包不含这些媒体，直接从渲染帧成片请用 `premiere16.py`。

## 片尾

![天港、发射塔与上行轿厢](design/Dedication.jpg)

片尾翻板背面印着天港、发射塔和轿厢的三张线稿。底图和字标可在[横版源文件](design/Wish-Wide.svg)里分开编辑。署名采用思源宋体半粗体，改名和重绘的方法见[片尾美术](docs/Graphics.md#片尾美术)。竖屏正片止于越顶镜头，工程另附一份可选的竖版题字。

## 授权

程序、着色器、模型、设计图、字体与地表贴图适用不同条款。请先读 [LICENSE](LICENSE) 和 [NOTICE.md](NOTICE.md)。本项目不代表原作权利人，也不授予使用原作商标、影视片段或配乐的许可。
