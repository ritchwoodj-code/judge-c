Historical: these are the v1 pilot commands, and the Gemini pilot now runs from evals/pilot/gemini-pilot.json through runners/eval_driver.mjs.

Nobody runs these commands until Joseph approves the pilot (plan section 8).

# Pilot and G3 panel commands, in run order

The operator runs every command from the `judge-c` repo root in Git Bash on Windows. Node runs the driver on Windows, and the driver calls WSL for the Gemini leg.

The pilot runs 3 tasks x 5 rollouts x 4 models. That makes 3 x 5 = 15 rollouts per model, and 15 x 4 = 60 in total. The public G3 panel runs haiku on 40 tasks x 3 rollouts = 120. The holdout panel runs haiku on 10 tasks x 3 rollouts = 30. The two panels add up to 120 + 30 = 150 rollouts.

## 1. Preflight

The first command proves that Docker can start a container under the unit's caps.

```bash
docker run --rm --label judge-c-unit=U24 --cpus=2 --memory=2g hello-world
```

The second command checks that the Gemini key exists. It prints the variable name only, never the value.

```bash
if [ -n "${GEMINI_API_KEY:-}" ]; then echo "GEMINI_API_KEY is set"; else echo "GEMINI_API_KEY is missing"; fi
```

## 2. Resolve and pin the Gemini model id

This step calls the AI Studio model list, not a model. The key travels in a header, so it never shows up in a URL or a log.

```bash
curl -sS -H "Authorization: Bearer $GEMINI_API_KEY" https://generativelanguage.googleapis.com/v1beta/openai/models \
  | node -e "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{for(const m of JSON.parse(s).data)if(/flash/.test(m.id))console.log(m.id.replace(/^models\//,''))})"
```

The operator confirms that `gemini-3.8-flash` appears in that list. The prices in `evals/pricing.json` belong to `gemini-3.8-flash`. If the list lacks it, the operator stops and re-prices the `gemini` entry before going on.

The next command pins the id into both `evals/models.json` and `evals/pilot/pilot.json`.

```bash
node -e "const fs=require('fs');const id=process.argv[1];for(const f of ['evals/models.json','evals/pilot/pilot.json']){const j=JSON.parse(fs.readFileSync(f,'utf8'));for(const m of j.models)if(m.key==='gemini')m.model_id=id;fs.writeFileSync(f,JSON.stringify(j,null,2)+'\n');console.log(f+': gemini model_id = '+id)}" gemini-3.8-flash
```

## 3. List each plan

The `--list` flag prints the plan and exits without running anything. The last line of each list must show 60 pending and then 120 pending.

```bash
node runners/eval_driver.mjs --plan evals/pilot/pilot.json --list
node runners/eval_driver.mjs --plan evals/pilot/g3-panel.json --list
```

The holdout panel list command lives in Joseph's private pilot options file. Its last line must show 30 pending.

## 4. Run the pilot

The driver runs the 60 pilot rollouts one at a time and resumes after any stop.

```bash
node runners/eval_driver.mjs --plan evals/pilot/pilot.json --unit U24-pilot --concurrency 1
```

## 5. Read the pilot costs

The driver writes `evals/runs/costs.csv` at the end of each plan. The operator copies the pilot's copy aside, because the G3 panel run rewrites the same file.

```bash
cat evals/runs/costs.csv
cp evals/runs/costs.csv evals/runs/pilot/costs-pilot.csv
```

## 6. Get Joseph's option choice

Joseph reads the pilot's tokens and minutes per rollout from that file. He then picks the $0 serial path or a paid parallel path. Nothing below this step runs before his choice.

## 7. Run the public G3 panel

The driver runs the 120 haiku rollouts on the 40 public tasks.

```bash
node runners/eval_driver.mjs --plan evals/pilot/g3-panel.json --unit U24-g3-panel --concurrency 1
```

## 8. Run the holdout G3 panel

The holdout panel run command lives in Joseph's private pilot options file. Its traces stay in the private holdout folder, outside the public tree.
