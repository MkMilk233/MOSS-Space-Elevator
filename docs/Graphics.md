# 《失序》片名与版式

<img src="../design/Seal.svg" width="192" alt="失序的方印">

片名从“失”和“序”的中竖、斜撇和横画开始画。两字的横画都在主干附近断开，笔画末端采用同一个斜切方向。片中的方形红底用来标出一次明确的转换。正片走完，才第一次出现章页。

## 可编辑文件

| 图样 | 用法 |
| --- | --- |
| [片名字形](../design/Title.svg) | 两个字的原始轮廓，可整体换色 |
| [方印](../design/Seal.svg) | 结构图录与照片封面 |
| [无底片名](../design/Name.svg) | 给画面留出一块暗区，白色副题与红色主标一起使用 |
| [幕后拆解](../design/Chapter.svg) | 四个字分开编组，可更换章名 |
| [MOSS](../design/MOSS.svg) | 横排字标。倒转 180° 后可以读出 550W |
| [横版祝福](../design/Wish-Wide.svg) | 3840 × 1728，整句横排，制作署名并列放在下方 |
| [竖版祝福](../design/Wish-Portrait.svg) | 1440 × 2560，分三行横读，制作署名避开底部播放器控件 |

七张 SVG 的文字均已转为路径，导入矢量编辑器后无需安装字体。片尾底图由嵌入的线稿与蓝灰色底组成。`letterpress16.py` 是片名骨架。`dedication16.py` 以贝塞尔曲线画出片尾的 MOSS，再按画幅排列整句和署名。其他文字通过 `identity16.py` 取得轮廓。若要重新导出，在虚拟环境中额外安装 `fonttools`，再执行 `python identity16.py`。图录与动画本身不需要这个可选工具。

## 颜色

| 位置 | sRGB | 作用 |
| --- | --- | --- |
| 方印 | `#EE3616` | 封面小面积红色 |
| 章页 | `#EB3514` | 拆解标题底色 |
| MOSS | `#F43E1A` | 片尾连笔字标 |
| 祝福 | `#EEEAE1` | 暖白粗体 |
| 署名 | `#FFFFFF` | 两组署名同色，思源宋体半粗体 |
| 墨色 | `#11100F` | 图录正文与深底 |
| 纸色 | `#ECE9E1` | 封面副题与图录反白字 |

图录第 5 面给出导套剖面，第 8 面标明各通道与环心的距离。幕后只保留三处旁注，分别说明积冰脱落、交会速度和制动时碎屑的去向。片尾每一块板单独计算转轴、启动时间与曝光。源码见 `pacing16.py`、`flips16.py` 和 `flips16.frag`。

片尾字形参考[电影美术团队公开的机房剧照](https://www.gcores.com/articles/162106)。我们将数字 5 的下弧接入后一个字，改变 0 的斜线和 W 的结构，再把整行倒转。字形和署名的排布见 `dedication16.py`。改作时请按实际贡献者更新 `AUTHORS`，同时检查新文字的间距。

## 片尾美术

左侧沿画面向上延伸的是发射塔，右上角是天港的俯视图，下方是轿厢的侧视图。它们来自设定集使用的同一组模型。`blueprint18.py` 读取 `design/drawings` 的轮廓，分别调整位置、亮度和透明度。可在 SVG 中单独移动 `tower`、`stationtop`、`profile` 三层。`Projection` 保留投影线，`Vermilion` 是少量朱红刻度。

把 `dedication16.py` 中的 `AUTHORS` 改为两处新署名。下载 [思源宋体 CN SemiBold](https://github.com/adobe-fonts/source-han-serif) 并在工程根目录执行以下命令，把第二行的字体文件名换成本机路径。

```powershell
python -m pip install fonttools
python byline18.py "SourceHanSerifCN-SemiBold.otf"
python identity16.py
python bill16.py wide
```

改名时同时重建 SVG 轮廓和视频使用的透明遮罩。检查 `tribute/press/wide/wish.png`，确保新署名没有碰到主标题或伸出画幅。只想导出原来的片尾时，最后一行就够了。

## 视频封面与图册

封面从交会的第 210 帧重新开幅。摄影机位置保持不变，画幅向上下展开，同时缩短焦距。前景导索和轿厢遮住标题的一部分。主标题、上方小字和 MOSS 分别保存在 `design/keyart/type.png` 的红、绿、蓝通道，另有图册和 4∶3 画幅的文字层。`hold.png` 的蓝色代表前景，绿色代表轿厢。`keyart17.frag` 负责阴影、火光、烟尘和字面受光。

`book17.py` 中每个页面有独立函数。`design/plates` 存放正交图和特写，`design/lines` 存放轮廓和导套切面，`design/stills` 存放剧照。书签、引线、尺寸和文字仍可编辑。图中的尺寸来自本片模型。
