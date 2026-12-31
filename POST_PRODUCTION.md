# 后期工作台｜剪映与 FFmpeg

使用[本地工具](tools/README.md)比较音轨首中尾，再按[实片验收](VIDEO_QA.md)分辨固定延迟、局部漂移和缺失动作。对齐声音后必须重新看片。

[音画同步](LIP_SYNC.md) · [发布](PUBLISH.md)

先确认本地程序、文件和实际权限。对话里粘贴的 Windows 路径不会自动传入远端环境。核实文件名、首尾画面和音轨，复制草稿，保留原素材。缺少 CLI 时记录未执行步骤，不猜命令或覆盖项目。

**剪映手工路径**　复制工程 → A 画面与原音分轨 → B 导入做目标音轨 → 标记每句首尾和重音 → 逐句平移、保调变速 → 静音定位轨 → 复核 → 锁定剪辑 → 加人名和字幕 → 导出并重播。

**FFmpeg 命令模板**　将占位文件换成实际路径。先检查流编号。示例只演示单句，不能直接当作完整配音。

```sh
ffprobe -v error -show_streams -show_format -of json picture.mp4
ffprobe -v error -show_streams -show_format -of json voice.mp4
ffmpeg -n -i voice.mp4 -map 0:a:0 -ar 48000 -c:a pcm_s24le source.wav
ffmpeg -i source.wav -af silencedetect=n=-38dB:d=0.17 -f null -
ffmpeg -n -i source.wav -af "atrim=start=1:end=2.2,asetpts=PTS-STARTPTS,atempo=1.2" line01.wav
ffmpeg -n -i picture.mp4 -i aligned.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k review.mp4
```

最后一行只用于已有完整 aligned.wav 且画面可直接封装的副本。先补齐段间停顿，复核轨道起点和片尾。转封装或转码后检查来源及 AI 标识，不能假定元数据已保留。未经验证不直接发布。

**字幕**　听最终混音重新定时。UTF-8 SRT，序号递增，毫秒逗号，段间空行。局部时间加片段在成片的实际起点一次；已用全片时间则不再平移。有变速先重算。人物名另设跟踪文字轨，手动检查遮挡和姓名归属。无字幕母版保留必要标识。

**自动化待办**　批量探测 → 对白候选配对 → 人工定锚 → 逐句速度表 → 合成 → 复核字幕越界、重叠和误差 → 输出报告。当前提供操作模板，未部署自动化。