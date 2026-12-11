# Concert Impact Repair｜现场录音局部撞击衰减

一个数字信号处理科普项目：用短时傅里叶变换（STFT）、局部谱增益和平滑时间包络，减轻**人工定位**的碰撞或触碰干扰。

这不是人声分离模型，也不是一键去掉所有杂声的工具。它会影响与干扰同时发生、频率重叠的歌声和乐器；目标是减轻干扰，不是无损恢复。

## 文件

| 文件 | 用途 |
|---|---|
| `repair.py` | 可独立运行的处理入口 |
| `example.json` | 视频案例中的撞击处理参数，需自备录音 |
| `demo.json` | 合成演示的配置 |
| `make_demo.py` | 生成不包含演唱会素材的合成输入 |
| `check_demo.py` | 检查零强度还原、处理有效性、时长与原文件保护 |
| `requirements.txt` | NumPy、SciPy依赖 |
| `.gitignore` | 避免用Git提交环境、个人音频和输出 |
| `README.md` | 本说明 |

## Windows快速开始

建议使用Python 3.11或更新版本。在本项目文件夹的地址栏输入 `powershell`，回车，依次执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe make_demo.py
.\.venv\Scripts\python.exe repair.py --config demo.json --out outputs/demo_repaired.wav
```

不必激活虚拟环境。若系统识别的是 `py` 而不是 `python`，第一行改为 `py -3 -m venv .venv`。

试听 `data/demo.wav` 和 `outputs/demo_repaired.wav`，保持播放器音量不变。生成的是合成音调加冲击，不是演唱会或人声，不能用来证明真实人声保真。

运行检查：

```powershell
.\.venv\Scripts\python.exe check_demo.py
```

再次运行时请换一个输出名；程序不会覆盖已有输出或原始输入。

## 处理自己的录音

1. 将录音导出为单声道或双声道WAV；不支持直接读M4A/MP3。程序支持常见整数PCM及浮点WAV，导出为16位PCM。
2. 在项目中创建 `data` 文件夹，把录音命名为 `original.wav` 放入。
3. 复制 `example.json` 为 `my_clip.json`，用记事本或代码编辑器修改参数。
4. **重新定位**本段录音的干扰时间，不能照搬演唱会案例的2.77—3.40秒。
5. 先用较低强度运行并试听：

```powershell
.\.venv\Scripts\python.exe repair.py --config my_clip.json --strength 0.5 --out outputs/my_clip_half.wav
```

输入路径相对于配置文件所在文件夹。输出文件同时生成一份JSON运行报告。

## 参数怎么填

所有时间单位为秒，频率为Hz。

| 参数 | 含义 |
|---|---|
| `input` | 输入WAV路径 |
| `window_points` | STFT窗长，案例为2048点 |
| `hop_points` | 窗口步长，案例为256点 |
| `strength` | 原始与处理结果的混合比例，0不处理、1完整处理；不是去噪成功率 |
| `reference_intervals` | 干扰前后、内容尽量相似的短片段，可填多个区间 |
| `envelope` | `[开始, 达到完整强度, 开始退出, 结束]` |
| `low_envelope` | 额外低频衰减的四个时间点 |
| `low_cutoff_hz` | 低频衰减权重的过渡频率，不是硬切除截止点 |
| `low_attenuation_db` | 额外低频衰减深度；设为0可关闭这项衰减 |

时间点须满足 `0 ≤ 开始 < 达到完整强度 ≤ 开始退出 < 结束 ≤ 录音时长`。参照片段应避开目标冲击，也要包含足够的分析帧。

在48kHz下，2048点约42.67毫秒，256点约5.33毫秒。其他采样率下，对应时长会变化。步长不等于实际时间分辨率。

可在 `events` 中配置多个事件；重叠事件会叠加衰减。

## 实际处理原理

1. Hann窗分帧并计算STFT。
2. 对双声道幅度取均方根，再对参照时帧逐频率取中位数。
3. 计算 `clip(0.85 × 参照幅度 / 当前幅度, 0.08, 1)`，并做时频平滑。
4. 用平滑时间包络将谱增益限制在选定区域。
5. 叠加局部低频衰减。其频率权重为 `1 / (1 + (f / cutoff)^6)`，并非全段低频删除。
6. 左右声道共用同一张掩码，乘到复数时频系数上。
7. 逆STFT重构，重叠相加并按窗权重归一化。

参照是**混合录音**，不是干净原唱或纯噪声。共享正实数掩码保留加权系数中同一时频单元的左右幅度比与相位差；不保证重构后所有空间听感指标完全不变。

## 与视频成品的关系

`example.json`保留视频中选定的“咚”处理参数，不含后来对“哗啦”的处理。主处理区域为2.77—3.40秒，前后参照为2.52—2.76秒和3.48—3.78秒。

本工具整理自实验代码，输入经PCM量化，计算精度和输出舍入方式与早期实验存在差异，因此不承诺与视频中已选定的WAV逐采样相同。它复现的是处理方法与参数。程序不自动提高音量、不加混响、不重新生成人声。

本仓库不包含演唱会录音、处理成品、视频或本机绝对路径。合成演示可在本地生成。只有实际处理并对照过的录音才能作为效果证据，不能宣称适用于所有场景。

## 分享与署名

代码与说明由AI辅助整理，效果选择需要人工试听。课程项目的作者、课程名称、视频链接可由发布者在这里补充。

本发布包没有代选开源许可证。仓库公开与授予开源许可是不同事项；如要明确允许他人再发布和修改，请发布者自行选定并加入LICENSE文件。

## 参考

- [SciPy STFT说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.stft.html)
- [SciPy ISTFT说明](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.istft.html)

