# 人工智能基础与视觉评测

从一个像素出发，练习用可复核的证据评估 AI 图像和视频。36 周，12 单元，72 讲。跟着掌握程度走，不按日期自动跳课。

**[继续学习 · 个人进度与错题](journal/人工智能学习进度.md)**　 · 　[课程地图](.agents/skills/learn-ai-vision/references/course.md)　 · 　[36 周大纲](course/人工智能基础与视觉评测_36周大纲.pdf)　 · 　[视觉评测随身讲义](course/AI视觉评测随身讲义.pdf)

## 每次怎么学

| 想做的事 | 直接说 |
| --- | --- |
| 继续新课 | 开始学习人工智能 |
| 查证据 | 调出第 03 讲的题和我的原始回答 |
| 练习 | 只考我做错的题，先不显示答案 |
| 对比进步 | 对比同一道题的第一次作答和最近一次复测 |
| 结束 | 今天学到这里 |

[离线练习](course/AI视觉评测60分钟.html) 可以下载后在浏览器中打开。网页中的个人操作不会自动进入学习记录。要记入课程，请在对话里提交答案。

## 复用与隐私

- 教学方法、72 道参考题、评分要点和记录脚本都在 [.agents/skills/learn-ai-vision](.agents/skills/learn-ai-vision/)。复用课程时只复制这个目录和需要的课件。
- 个人档案在 journal 目录。请保持此仓库私有，历史版本也可能含有答题记录。对外分享请使用新的空仓库，只放可分享的课程资源。
- 对话中的助手根据授权读取并更新档案。只在成功写入后才能视为已同步。无需把账号密钥写进文件。

## 本地查阅

用 Python 3.9 或以上在项目根目录执行。记录采用 UTF-8，每次出题、作答、复盘和改判都保留独立条目。

```sh
python3 .agents/skills/learn-ai-vision/scripts/journal.py status journal/人工智能学习进度.md
python3 .agents/skills/learn-ai-vision/scripts/journal.py mistakes journal/人工智能学习进度.md
python3 .agents/skills/learn-ai-vision/scripts/journal.py history journal/人工智能学习进度.md --qid Q03-01
```
