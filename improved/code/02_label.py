"""02_label.py: ask each model to label each occupation, several runs per model (the paper: 8, PDF p. 9).

Inputs: out/ocd_descriptions.tsv (from 01_ocd.py), a prompt file (prompt_zh.txt by default).
Output: a long file of labels: fine, model, run, label, answer. Default: out/labels.tsv, or out/labels_<model>.tsv when
--models holds one name (the openai backend takes one model per run). An existing file is never written over unless
--overwrite is given: labels cost money. Give all the files to 03_scores.py --labels.

Backends:
  stub    reads labels from a file given with --stub-file (columns fine, model, run, label). Used by the test.
  openai  any OpenAI-compatible chat endpoint (--base-url, --model-name, key read from the environment variable
          named by --key-env). It REFUSES to run unless --allow-paid-calls is given. Never run in this build:
          the calls cost money and need the project lead's ruling.
Switches: --models (names used in the output), --runs (8), --temperature (not printed in the paper; default 1.0),
--limit (first n occupations only), --exclude-large (default 1,7,8, PDF p. 10).
"""
import argparse, csv, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LABEL_RE = re.compile(r"E\s*([0-3])")


def parse_label(answer):
    m = LABEL_RE.search(answer or "")
    return f"E{m.group(1)}" if m else ""


def load_prompt(path):
    if open(path, encoding="utf-8").read().startswith("PASTE HERE"):
        sys.exit(f"{path}: paste the prompt first (see the note at the top of that file)")
    lines = [l for l in open(path, encoding="utf-8").read().split("\n") if not l.startswith("#")]
    return "\n".join(lines).strip()


def openai_call(base_url, model_name, key, prompt, temperature):
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps({"model": model_name, "temperature": temperature,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--descriptions", default=os.path.join(ROOT, "out", "ocd_descriptions.tsv"))
    ap.add_argument("--prompt", default=os.path.join(HERE, "prompt_zh.txt"))
    ap.add_argument("--backend", choices=["stub", "openai"], default="stub")
    ap.add_argument("--stub-file")
    ap.add_argument("--models", default="GLM,InternLM,GPT-4")
    ap.add_argument("--model-name", help="openai backend: the endpoint's model id, one model per run of this script")
    ap.add_argument("--base-url")
    ap.add_argument("--key-env", default="OPENAI_API_KEY")
    ap.add_argument("--runs", type=int, default=8)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--exclude-large", default="1,7,8")
    ap.add_argument("--allow-paid-calls", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()

    occ = list(csv.DictReader((l for l in open(a.descriptions, encoding="utf-8") if not l.startswith("MADE UP")), delimiter="\t"))
    excl = set(x for x in a.exclude_large.split(",") if x)
    occ = [o for o in occ if o["fine"][0] not in excl]
    if a.limit:
        occ = occ[: a.limit]
    template = ""
    models = a.models.split(",")
    if not a.out:
        a.out = os.path.join(ROOT, "out", "labels.tsv" if len(models) > 1 else f"labels_{models[0]}.tsv")
    if os.path.exists(a.out) and not a.overwrite:
        sys.exit(f"refused: {a.out} exists; give another --out, or --overwrite")

    if a.backend == "openai":
        if not a.allow_paid_calls:
            sys.exit("refused: the openai backend makes paid model calls; it needs the project lead's ruling and --allow-paid-calls")
        if len(models) != 1 or not a.model_name or not a.base_url:
            sys.exit("openai backend: give one name in --models, and --model-name and --base-url")
        key = os.environ.get(a.key_env)
        if not key:
            sys.exit(f"environment variable {a.key_env} is not set")
        template = load_prompt(a.prompt)
    else:
        if not a.stub_file:
            sys.exit("stub backend needs --stub-file")
        stub = {(r["fine"], r["model"], int(r["run"])): r["label"]
                for r in csv.DictReader((l for l in open(a.stub_file, encoding="utf-8") if not l.startswith("MADE UP")), delimiter="\t")}

    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["fine", "model", "run", "label", "answer"])
        for o in occ:
            prompt = template.replace("{title}", o["title"]).replace("{description}", o["description"])
            for m in models:
                for r in range(1, a.runs + 1):
                    if a.backend == "stub":
                        ans = stub.get((o["fine"], m, r), "")
                    else:
                        ans = openai_call(a.base_url, a.model_name, key, prompt, a.temperature)
                        time.sleep(0.2)
                    w.writerow([o["fine"], m, r, parse_label(ans), ans.replace("\t", " ").replace("\n", " ")])
    print(f"wrote {a.out}: {len(occ)} occupations x {len(models)} models x {a.runs} runs")


if __name__ == "__main__":
    main()
