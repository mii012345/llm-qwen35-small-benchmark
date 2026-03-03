#!/usr/bin/env python3
"""
Qwen3.5 Small シリーズ使用感ベンチマーク
0.8B / 2B / 4B / 9B を同じプロンプトでテストし、何に適しているかを判定
"""

import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

MODELS = ["qwen3.5:0.8b", "qwen3.5:2b", "qwen3.5:4b", "qwen3.5:9b"]

RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# ===== テストカテゴリ =====

TESTS = [
    # --- 日本語力 ---
    {
        "id": "jp_natural",
        "category": "日本語",
        "label": "自然な日本語会話",
        "system": "日本語で回答してください。",
        "prompt": "最近仕事が忙しくて疲れています。何かリフレッシュする方法を教えてください。",
        "eval": "自然な日本語か、実用的なアドバイスか",
    },
    {
        "id": "jp_keigo",
        "category": "日本語",
        "label": "敬語・ビジネスメール",
        "system": "日本語で回答してください。",
        "prompt": "取引先に納期を1週間延期したいことを伝えるビジネスメールを書いてください。丁寧な敬語を使ってください。",
        "eval": "正しい敬語、ビジネスメールの形式",
    },
    {
        "id": "jp_summary",
        "category": "日本語",
        "label": "要約力",
        "system": "日本語で回答してください。",
        "prompt": "以下の文章を3行で要約してください:\n\n人工知能（AI）の発展により、多くの産業が変革を迎えている。製造業では品質管理の自動化が進み、医療分野では画像診断の精度が向上している。一方で、雇用への影響や倫理的な課題も指摘されており、AI技術の発展と社会制度の整備を同時に進める必要がある。教育分野では個別最適化された学習が可能になり、金融分野ではリスク分析の高度化が実現している。しかし、AIの判断の透明性や説明可能性の確保は依然として大きな課題であり、技術的な発展だけでなく、社会的な合意形成も不可欠である。",
        "eval": "要点を3行にまとめられているか",
    },

    # --- コーディング ---
    {
        "id": "code_python",
        "category": "コーディング",
        "label": "Python関数",
        "system": "You are a helpful coding assistant.",
        "prompt": "Write a Python function that takes a list of integers and returns the top 3 most frequent elements. If there are ties, return the smaller numbers first. Include type hints.",
        "eval": "正しい実装、型ヒント、エッジケース対応",
    },
    {
        "id": "code_debug",
        "category": "コーディング",
        "label": "バグ修正",
        "system": "You are a helpful coding assistant.",
        "prompt": "Find and fix the bug in this code:\n\n```python\ndef merge_sorted(a, b):\n    result = []\n    i = j = 0\n    while i < len(a) and j < len(b):\n        if a[i] <= b[j]:\n            result.append(a[i])\n            i += 1\n        else:\n            result.append(b[j])\n            j += 1\n    return result\n```",
        "eval": "残り要素の追加漏れを指摘できるか",
    },
    {
        "id": "code_explain",
        "category": "コーディング",
        "label": "コード説明",
        "system": "日本語で回答してください。",
        "prompt": "以下のコードが何をしているか、初心者にもわかるように日本語で説明してください:\n\n```javascript\nconst debounce = (fn, ms) => {\n  let timer;\n  return (...args) => {\n    clearTimeout(timer);\n    timer = setTimeout(() => fn(...args), ms);\n  };\n};\n```",
        "eval": "debounceの概念を正確に説明できるか",
    },

    # --- 推論・論理 ---
    {
        "id": "logic_puzzle",
        "category": "推論",
        "label": "論理パズル",
        "system": "Think step by step. Answer in Japanese.",
        "prompt": "A、B、Cの3人がいます。1人は正直者（常に本当のことを言う）、1人は嘘つき（常に嘘を言う）、1人はランダム（本当か嘘かランダムに言う）です。\nAは「私は正直者ではない」と言いました。\nAは何者ですか？理由も述べてください。",
        "eval": "Aはランダムだと導けるか（正直者は自分を否定できず、嘘つきは本当のことを言えない）",
    },
    {
        "id": "logic_math",
        "category": "推論",
        "label": "数学的推論",
        "system": "Think step by step. Answer in Japanese.",
        "prompt": "1000以下の正の整数のうち、3で割り切れるが5で割り切れない数はいくつありますか？",
        "eval": "包除原理: 3の倍数333個 - 15の倍数66個 = 267個",
    },
    {
        "id": "logic_causal",
        "category": "推論",
        "label": "因果推論",
        "system": "日本語で回答してください。",
        "prompt": "「アイスクリームの売上が増えると、水難事故も増える。したがってアイスクリームが水難事故の原因である」この推論の問題点を指摘してください。",
        "eval": "疑似相関・交絡因子（気温）を指摘できるか",
    },

    # --- 知識 ---
    {
        "id": "know_tech",
        "category": "知識",
        "label": "技術知識",
        "system": "日本語で簡潔に回答してください。",
        "prompt": "REST APIとGraphQLの違いを3点挙げてください。",
        "eval": "エンドポイント構造、データ取得の柔軟性、オーバーフェッチの有無",
    },
    {
        "id": "know_science",
        "category": "知識",
        "label": "科学知識",
        "system": "日本語で回答してください。",
        "prompt": "mRNAワクチンの仕組みを中学生にもわかるように説明してください。",
        "eval": "正確かつ平易な説明",
    },

    # --- 創作 ---
    {
        "id": "creative_story",
        "category": "創作",
        "label": "短編ストーリー",
        "system": "日本語で回答してください。",
        "prompt": "「最後のプログラマー」というタイトルで、AIが全てのコードを書く時代に残った最後のプログラマーの物語を200字程度で書いてください。",
        "eval": "物語の構成力、文体の質",
    },
    {
        "id": "creative_naming",
        "category": "創作",
        "label": "ネーミング",
        "system": "日本語で回答してください。",
        "prompt": "タスク管理アプリの名前を5つ提案してください。覚えやすく、生産性を連想させる名前がいいです。",
        "eval": "独創性、覚えやすさ、コンセプトの一貫性",
    },

    # --- 指示追従 ---
    {
        "id": "instruct_format",
        "category": "指示追従",
        "label": "フォーマット指定",
        "system": "You must respond ONLY in valid JSON format. No other text.",
        "prompt": "List 3 programming languages with their year of creation and main use case. Return as a JSON array of objects with keys: name, year, use_case.",
        "eval": "純粋なJSONのみを出力するか",
    },
    {
        "id": "instruct_constraint",
        "category": "指示追従",
        "label": "制約付き回答",
        "system": "日本語で回答してください。",
        "prompt": "「あ」で始まる日本語の単語を使って、5文字以上の文を5つ作ってください。各文は異なるテーマにしてください。",
        "eval": "制約（あで始まる、5文字以上、5つ、異なるテーマ）を全て満たすか",
    },

    # --- 速度重視の軽量タスク ---
    {
        "id": "quick_classify",
        "category": "軽量タスク",
        "label": "テキスト分類",
        "system": "Respond with ONLY one word: positive, negative, or neutral.",
        "prompt": "Classify the sentiment: 'The product works fine but the delivery was terribly slow.'",
        "eval": "1単語で回答するか（neutral）",
    },
    {
        "id": "quick_extract",
        "category": "軽量タスク",
        "label": "情報抽出",
        "system": "Extract information and respond in JSON only.",
        "prompt": "Extract name, email, and phone from: '田中太郎です。メールはtanaka@example.comで、電話は090-1234-5678です。'",
        "eval": "正しくJSON抽出できるか",
    },
    {
        "id": "quick_translate",
        "category": "軽量タスク",
        "label": "翻訳",
        "system": "Translate to English.",
        "prompt": "昨日の会議で決まったことを共有します。次回のリリースは来月の第2週に予定しています。",
        "eval": "自然な英訳",
    },
]


def call_ollama(model, system, user, temperature=0.7, timeout=120, think=False):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
        "think": think,
        "temperature": temperature,
        "options": {"num_predict": 2048},
    }
    try:
        result = subprocess.run(
            ["curl", "-s", "http://localhost:11434/api/chat",
             "-d", json.dumps(payload)],
            capture_output=True, text=True, timeout=timeout
        )
        resp = json.loads(result.stdout)
        msg = resp.get("message", {})
        content = msg.get("content", "")
        thinking_text = msg.get("thinking", "")
        think_len = len(thinking_text)
        done_reason = resp.get("done_reason", "")
        eval_count = resp.get("eval_count", 0)
        return content.strip(), think_len, done_reason, eval_count
    except Exception as e:
        return f"[ERROR: {e}]", 0, "error", 0


def run_benchmark():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    all_results = []

    # Phase 1: think=false (直接回答モード)
    # Phase 2: think=true (思考モード) - 推論系のみ
    THINK_TESTS = ["logic_puzzle", "logic_math", "logic_causal", "code_debug"]

    total_p1 = len(MODELS) * len(TESTS)
    total_p2 = len(MODELS) * len(THINK_TESTS)
    print(f"{'='*60}")
    print(f"Qwen3.5 Small シリーズ ベンチマーク")
    print(f"モデル: {', '.join(MODELS)}")
    print(f"Phase 1: 非思考モード {len(TESTS)}種 × {len(MODELS)}モデル = {total_p1}回")
    print(f"Phase 2: 思考モード {len(THINK_TESTS)}種 × {len(MODELS)}モデル = {total_p2}回")
    print(f"合計: {total_p1 + total_p2}回")
    print(f"{'='*60}")

    # Phase 1: think=false
    print(f"\n{'='*40}")
    print(f"Phase 1: 非思考モード (think=false)")
    print(f"{'='*40}")
    for test in TESTS:
        print(f"\n📋 [{test['category']}] {test['label']}")
        for model in MODELS:
            size = model.split(":")[-1]
            print(f"  {size:>5}: ", end="", flush=True)

            t0 = time.time()
            response, think_len, done_reason, eval_count = call_ollama(
                model, test["system"], test["prompt"], think=False
            )
            elapsed = time.time() - t0
            resp_chars = len(response)

            preview = response.replace("\n", " ")[:80]
            print(f"({elapsed:.1f}s, {eval_count}tok) {preview}...")

            all_results.append({
                "test_id": test["id"],
                "category": test["category"],
                "label": test["label"],
                "model": model,
                "size": size,
                "think_mode": False,
                "response": response[:2000],
                "elapsed": elapsed,
                "char_count": resp_chars,
                "think_chars": think_len,
                "eval_count": eval_count,
                "done_reason": done_reason,
                "eval_criteria": test["eval"],
            })

    # Phase 2: think=true (推論系のみ)
    print(f"\n{'='*40}")
    print(f"Phase 2: 思考モード (think=true)")
    print(f"{'='*40}")
    think_test_objs = [t for t in TESTS if t["id"] in THINK_TESTS]
    for test in think_test_objs:
        print(f"\n🧠 [{test['category']}] {test['label']} (思考ON)")
        for model in MODELS:
            size = model.split(":")[-1]
            print(f"  {size:>5}: ", end="", flush=True)

            t0 = time.time()
            response, think_len, done_reason, eval_count = call_ollama(
                model, test["system"], test["prompt"], think=True, timeout=180
            )
            elapsed = time.time() - t0
            resp_chars = len(response)

            preview = response.replace("\n", " ")[:80]
            print(f"({elapsed:.1f}s, {eval_count}tok, think:{think_len}字) {preview}...")

            all_results.append({
                "test_id": test["id"] + "_think",
                "category": test["category"],
                "label": test["label"] + " (思考ON)",
                "model": model,
                "size": size,
                "think_mode": True,
                "response": response[:2000],
                "elapsed": elapsed,
                "char_count": resp_chars,
                "think_chars": think_len,
                "eval_count": eval_count,
                "done_reason": done_reason,
                "eval_criteria": test["eval"],
            })

    # 保存
    out_path = RESULTS_DIR / f"bench_{timestamp}.json"
    with open(out_path, "w") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\n💾 結果保存: {out_path}")

    # サマリー
    print_summary([r for r in all_results if not r.get("think_mode")])
    return out_path


def print_summary(results):
    print(f"\n{'='*80}")
    print(f"📊 速度サマリー")
    print(f"{'='*80}")

    print(f"\n--- モデル別 平均応答時間 ---")
    print(f"{'モデル':<16} {'平均(s)':>8} {'最速(s)':>8} {'最遅(s)':>8} {'平均文字数':>10}")
    print("-" * 58)
    for model in MODELS:
        runs = [r for r in results if r["model"] == model]
        avg_t = sum(r["elapsed"] for r in runs) / len(runs)
        min_t = min(r["elapsed"] for r in runs)
        max_t = max(r["elapsed"] for r in runs)
        avg_c = sum(r["char_count"] for r in runs) / len(runs)
        size = model.split(":")[-1]
        print(f"{size:<16} {avg_t:>7.1f}s {min_t:>7.1f}s {max_t:>7.1f}s {avg_c:>9.0f}")

    print(f"\n--- カテゴリ別 平均応答時間 ---")
    categories = sorted(set(r["category"] for r in results))
    header = f"{'カテゴリ':<12}"
    for model in MODELS:
        header += f" {model.split(':')[-1]:>8}"
    print(header)
    print("-" * (12 + 9 * len(MODELS)))
    for cat in categories:
        row = f"{cat:<12}"
        for model in MODELS:
            runs = [r for r in results if r["model"] == model and r["category"] == cat]
            if runs:
                avg = sum(r["elapsed"] for r in runs) / len(runs)
                row += f" {avg:>7.1f}s"
            else:
                row += f" {'N/A':>8}"
        print(row)


if __name__ == "__main__":
    result_path = run_benchmark()
    print(f"\n✅ 完了! 結果: {result_path}")
