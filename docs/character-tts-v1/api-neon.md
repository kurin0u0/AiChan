# 角色配音管线 v1：接口说明 API（Neon）

- 节点：`character-tts-v1`
- 完整 Schema 规范：[docs/03-specs/api/tts-pipeline-api-neon.md](../03-specs/api/tts-pipeline-api-neon.md)

## 1. CLI 命令一览（`aichan-tts` / `python -m aichan_tts`）

| 命令 | 用途 | 关键参数 |
| --- | --- | --- |
| `aichan-tts list-characters` | 查看角色注册表、状态、署名与参考声线信息 | `--json` |
| `aichan-tts validate-scripts` | 校验角色表、读音词典与全部台词包 Schema | `--pack <path>`（可选，默认查 `scripts/` 全部） |
| `aichan-tts init-local-refs` | 初始化本地 `.gitignore` 隔离的 `refs_local/` 目录与配置模板 | `--refs-dir refs_local` |
| `aichan-tts validate-refs` | 校验本地 BYOR 日语参考音频的合规性与声学指标 | `--manifest refs_local/refs_manifest.yaml` |
| `aichan-tts synth-line` | 通用单句配音合成（经过读音归一化与母带处理） | `--character`, `--lang` (`zh`/`ja`/`en`), `--text`, `--emotion`, `--provider`, `--out-dir`, `--formats`, `--vocal-warmth`, `--model`, `--mlx-mode` (`auto`/`voice-design`/`voice-clone`), `--endpoint`, `--allow-remote`, `--refs-manifest` |
| `aichan-tts build-pack` | 批量构建三语语音包并输出 `manifest.json`（可选整轨朗读拼接） | `--pack`, `--out-dir`, `--provider`, `--characters`, `--langs`, `--events`, `--formats`, `--stitch`, `--vocal-warmth`, `--model`, `--mlx-mode` (`auto`/`voice-design`/`voice-clone`), `--force`, `--endpoint`, `--allow-remote`, `--refs-manifest` |

## 2. Python 公共入口（`aichan_tts`）

```python
from aichan_tts.pipeline import build_voice_pack, synthesize_single_line
from aichan_tts.registry import CharacterRegistry
```

- `CharacterRegistry.load_default()`：加载并校验 `characters/*.yaml` 与署名规则；
- `synthesize_single_line(...) -> SynthesisItemResult`：单句端到端合成；
- `build_voice_pack(...) -> PackBuildSummary`：批量合成 + 幂等缓存 + 原子写出 `manifest.json`。

## 3. 输出目录布局（`dist/<pack_id>/`）

```text
dist/agent_events/
├── manifest.json
├── claude/
│   ├── zh/
│   │   ├── claude_greeting_zh.wav
│   │   └── ...
│   ├── ja/
│   └── en/
└── gemini/
    ├── zh/
    ├── ja/
    └── en/
```
