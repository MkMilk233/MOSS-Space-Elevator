# 从钢索传来的声音

前 4 秒，摄影机隔着发射井拍摄。喷流和压力波盖过了抱箍、小冰片的撞击声，井架只留下低沉的共振。转入轨道段，听点跟着 03 号舱，保留沿索和机架传导的振动。邻轨剐擦、火点和远处的站体破裂不会等音量贴在耳边。制动用很短的接触声提示夹瓦开始受力，再让低频衰减到锁止。

## 准备录音

[录音清单](../sound/recordings.json) 有 24 项。每条包含来源页面、上传者、许可链接、制作时所用预览文件位置、所需本地名与 SHA-256。仓库不包含原始录音。按清单把有权使用的文件放进同一文件夹。下载原始无损 WAV 并直接改后缀不会得到相同的编码数据。网站更新预览文件后，原有校验值也可能不再匹配。

```powershell
& $py recordings16.py --source ./local-recordings --check
& $py recordings16.py --source ./local-recordings
```

第一个命令复制并验证原料，第二个把录音送进剪辑、空间处理、制动和总线。检查失败时会报告缺项或哈希不符。若采用不同录音，请先核实许可，再为自己的音源更新两份清单、入点、增益和长度。完整渲染图像不依赖音频。

## 十轨

| 轨道 | 内容 | 监听重点 |
| ---: | --- | --- |
| 01 | 发动机 | 起推的宽频能量和短时复燃 |
| 02 | 发射架 | 支臂的低频共振，离架后减弱 |
| 03 | 导索与环梁 | 过环速度和遮挡的节律 |
| 04 | 交会与擦轨 | 两舱交会与刹车前的碰撞 |
| 05 | 站体破裂 | 与镜头距离相符的传振 |
| 06 | 结构受力 | 舱体低沉的负载变化 |
| 07 | 反射 | 井壁和机架内的早期反射 |
| 08 | 固体传振 | 舱架低频持续声 |
| 09 | 主缆回响 | 较迟的索体振动 |
| 10 | 制动与止挡 | 夹瓦受力与最后锁止 |

`mix27` 输出 48 kHz、24 位双声道 PCM。每轨 1,296,000 个采样点。程序以整数方式相加，必须逐样本重现 `fx.wav`。试听第十轨时让它和第六、第八轨一起播放，更容易听清止挡后重量落在哪一层。

## 给投稿剪辑铺声

```powershell
& $py layback16.py
& $py premiere16.py chase --codec hevc --sound tribute/mix/fx.wav
```

`layback16.py` 会用同一批触碰与金属实录给翻板拟音，输出 `fx.wav` 和独立的 `board.wav`。整条片 1,506 帧，对应 3,012,000 个采样点。没有音乐时，两个 27 秒段落之间保留章节页的金属声。

如另有得到许可的音轨，可在本地混入。以下示例从音轨开头开始，要求至少有 62.75 秒可用音频。按素材时长调整入点。乐曲只做一次连续截取、固定电平和两端淡变，避开机械声的滤波、压限、混响与信号失真。

```powershell
$env:LIFT_MUSIC_START = '0'
$env:LIFT_MUSIC_FADE = '0.182'
$env:XVI_SCORE_DB = '-14.42'
& $py layback16.py ./local-recordings/music.wav
& $py premiere16.py chase --codec hevc --sound tribute/mix/film.wav
```

配乐与声音的署名随作品简介一起发布。两种声音选项都保留同一组画面。如果峰值校验没有通过，先调低配乐电平。媒体、上传账号和发布场景需要的许可请单独确认。

## 无线电

两条可选录音分别为 [alean 的紧急呼叫](https://freesound.org/people/alean/sounds/520327/) 和 [JovianSounds 的电台噪声](https://freesound.org/people/JovianSounds/sounds/524204/)。来源页标注 CC0。下面的脚本从两条素材中截出通话与静噪声，去掉原呼号，按窄带接收机的特征均衡。请将与时间点相符的两个音频文件存为 `520327.mp3` 和 `524204.mp3`。

```powershell
& $py radio17.py ./local-recordings ./out/radio.wav
$env:LIFT_RADIO = './out/radio.wav'
& $py layback16.py
& $py premiere16.py mobile --sound tribute/mix/main-fx.wav
```

无线电只进入正片。手机竖屏或横屏短片使用 27 秒的 `main-fx.wav`。若混入自己获得许可的音乐，对应短版文件为 `main-film.wav`。两个文件和长版的采样率都是 48 kHz。
