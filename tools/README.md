# 本地工具

在 Skill 目录中用 Python 3.10+ 运行。可先执行 `python tools/check.py cases/snow.json`。所有文件路径由操作者指定。不会提交、上传、覆盖源媒体或自动发布。

## 交稿检查

复制 [样例](../cases/snow.json) 到工作目录，按作者原意填写。inputs 是生成器收到的素材代号；required 是必须在稿中逐字出现的短语或素材代号；forbidden 是本次已排除的用语；events 为准备、到位、结束秒数。可选 bindings 按“时刻字符串＋秒＋同句动作短语”逐字核对，改写措辞时同步更新。检查实际交付稿时传入第二个参数，例如 `python tools/check.py plan.json prompt.txt`，以外部 UTF-8 稿替换样例内文。每条独立提示词单独检查。按 Unicode 码点统计，换行统一 LF。只查显式代号和给定短语，语义、平台分词规则及画面效果仍需人工核对。

## 媒体检查

需要系统 FFmpeg 或 Python 的 imageio-ffmpeg。对齐另需 NumPy。命令失败先读 FFmpeg 错误和目标路径。输出路径已存在时拒绝写入。

~~~sh
python tools/media.py probe source.mp4
python tools/media.py audio source.mp4 take.wav 0 15
python tools/media.py frames source.mp4 samples 0.5
python tools/media.py align take.wav export.mp4
~~~

probe 输出封装、流、分声道峰值和静音候选。audio 以解码音轨起点为零，参数为开始和结束秒，保存 PCM WAV。frames 输出缩略联系表，每页 25 帧，采样间距单位秒，编号从 1 起。按帧核对另查原始 PTS。align 用首、中、尾附近的同源音频窗口估算偏移，正数表示第二条声音较晚。搜索范围 ±2 秒；仅用于短片，同源单声道降采样，最长分析前 120 秒。环境声、混音、重复乐句、反相或变速均可干扰；低相关或歧义结果只可作为待复核线索。

## 卡点、字幕和剪辑

~~~sh
python -B tools/post.py accents take.wav
python -B tools/post.py srt lines.json take.srt
python -B tools/post.py render edit.json cut.mp4
~~~

accents 输出频谱变化候选时间和相对强度，使用 NumPy，须听音判断是字头、鼓声还是杂音。lines.json 为已核对的字幕数组，例如 `[[0,1.2,"准备"],[1.2,2.5,"收手"]]`，首尾为秒。它只转换提供的字幕，不执行语音识别。

edit.json 示例（路径相对执行命令的目录）：

~~~json
{"video":"source.mp4","audio":"take.wav","fps":30,
 "points":[[0,0],[1,1.2],[3,3]],
 "layers":[[0,"empty.png"],[1.2,"check1.png"]]}
~~~

每个点是 [原画面秒, 目标秒]，两列从零严格递增。示例把第 1 秒的画面移到 1.2 秒，末尾仍为 3 秒。先确认原画面覆盖最后源点、音轨覆盖目标总长，输入起点为零、画幅宽高为偶数。只调整画面，目标音频从零铺入，重新编码为 AAC。图层是从指定秒起始终叠加在左上角的透明 PNG，可用空数组。以新增绿色勾层覆盖在空卡上，避免重复半透明底色。文件输出后重新核对首尾、帧数、声音和动作。
