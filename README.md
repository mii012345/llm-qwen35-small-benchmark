# Qwen3.5 Small シリーズ ベンチマーク

Qwen3.5 Smallシリーズ（0.8B / 2B / 4B / 9B）を18種のタスクで比較した実験。

## 主な発見

- 9Bが品質・速度ともに最強（軽量タスク0.3秒）
- 4BがVRAM半分で9Bに迫る品質（コスパ最強）
- 思考モードでバグ検出が劇的に改善
- 思考モードで正解→不正解に退化するケースあり

## 実行方法

```bash
ollama pull qwen3.5:0.8b
ollama pull qwen3.5:2b
ollama pull qwen3.5:4b
ollama pull qwen3.5:9b
python3 bench.py
```

## 記事

https://zenn.dev/seeda_yuto/articles/qwen35-small-benchmark
